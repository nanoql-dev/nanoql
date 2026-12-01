# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The reproducibility gate: reruns generators into a temporary folder and compares each file they write with the
working tree's, byte for byte (docs/porting-playbook.md §8).

Usage: .venv\\Scripts\\python -I tools/vectors/reproduce.py [--jobs <n>] [--write <folder> | --keep-differing <folder>]
           [<generator> ...]

A generator is named by its path under tools/vectors/gen/ without ".py" (for example time/date), and a folder by its
path ending in "/" (cxx/ reruns every harness generator); with none, every generator runs. A generator under
conventions/ or cxx/conventions/ writes the file its OUTPUT constant names, a path from the repository root (a
presets file of the extensions), and every other generator tests/vectors/<name>.json. A harness generator needs
NANOQL_HARNESS (docs/porting-playbook.md §7.2). The comparison reads the files themselves, outside git, so it sees
untracked files and line endings. Prints files V/V and exits 1 on any difference. --jobs runs n generators at once,
the processor count by default; each runs in its own process and folders, so the files they write don't depend on it.

While a move to a new QuantLib release is open (the name table holds previousPin beside pin), a generator whose
committed file's "quantlib" is the previous pin's version is skipped and counted when a folder or a full run reaches
it, since the wheel at the pin can't reproduce it, and is a red when named by itself, as CI names a generator a change
touches: a changed generator writes its file at the pin. A file without the field, a conventions output, always runs.
A generator named both alone and through a folder runs once, as named alone.

--write writes each generator's file at its path from the repository root under the folder, instead of comparing it,
every chosen generator running, a move open or not: the fresh generation tools/upstream-diff.py vectors reads.

--keep-differing compares as usual and also writes each fresh file that differs from the committed one, or whose
committed file is missing, under the folder at its path from the repository root: what CI keeps of a file a runner
doesn't reproduce, to read against the committed one.
"""
import concurrent.futures
import filecmp
import os
import re
import subprocess
import sys
import tempfile

TOOLS_VECTORS = os.path.dirname(os.path.abspath(__file__))
GEN_ROOT = os.path.join(TOOLS_VECTORS, "gen")
REPO = os.path.dirname(os.path.dirname(TOOLS_VECTORS))
VECTORS = os.path.join(REPO, "tests", "vectors")
sys.path.insert(0, os.path.dirname(TOOLS_VECTORS))
import sources  # noqa: E402
VERSION = re.compile(rb'"quantlib"\s*:\s*"([^"]+)"')
# --write's folder: the fresh files go there instead of being compared.
WRITE = None
# --keep-differing's folder: a fresh file that differs from the committed one goes there too, and its path into KEPT.
KEEP = None
KEPT = []


def keep(fresh, rel, folder):
    """Writes a freshly generated file under the folder at its path from the repository root."""
    target = os.path.join(folder, *rel.split("/"))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(fresh, "rb") as f, open(target, "wb") as g:
        g.write(f.read())


def differing(fresh, rel):
    """Keeps a fresh file that differs from the committed one under --keep-differing's folder, when one is named."""
    if KEEP is not None:
        keep(fresh, rel, KEEP)
        KEPT.append(rel)


def window_rule(alone, version, pins):
    """What a run does with a generator while the name table holds the pins (sources.pins): "run", or, for a file at
    the previous pin's version during a move, "skip" when a folder or a full run reaches it and "red" when it is named
    alone. version is the committed file's "quantlib", None for a file without it."""
    _, previous = pins
    if previous is None or version is None or version != sources.pin_version(previous):
        return "run"
    return "red" if alone else "skip"


def committed_version(name):
    """The committed file's "quantlib" field, read from its first bytes, or None (no such field, or no file)."""
    path = os.path.join(VECTORS, *name.split("/")) + ".json"
    try:
        with open(path, "rb") as f:
            m = VERSION.search(f.read(512))
    except OSError:
        return None
    return m.group(1).decode("utf-8") if m else None


def all_generators(folder=""):
    root = os.path.join(GEN_ROOT, *folder.split("/"))
    return sorted(os.path.relpath(os.path.join(dp, fn), GEN_ROOT).replace(os.sep, "/")[:-3]
                  for dp, _, fns in os.walk(root) for fn in fns if fn.endswith(".py"))


def selected(args):
    """The generators the arguments name, each as (name, whether it was named alone rather than through a folder)."""
    names = []
    for a in args:
        a = a.replace("\\", "/")
        if a.endswith("/"):
            under = all_generators(a.rstrip("/"))
            names += [(n, False) for n in under] or [(a, True)]
        else:
            names.append((a.removesuffix(".py"), True))
    return names


def written(root):
    return sorted(os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/")
                  for dp, _, fns in os.walk(root) for fn in fns)


def output_of(name, script):
    """The file a generator writes, relative to its output root and to the repository: a conventions generator's own
    OUTPUT, a path from the repository root, and every other's tests/vectors/<name>.json."""
    if name.startswith(("conventions/", "cxx/conventions/")):
        with open(script, encoding="utf-8") as f:
            found = re.findall(r'^OUTPUT = "([^"]+)"$', f.read(), re.M)
        return found[0] if len(found) == 1 else None
    return "tests/vectors/" + name + ".json"


def reproduce(name):
    """The generator's failure, or None when it writes only its file, equal to the committed one byte for byte."""
    script = os.path.join(GEN_ROOT, *name.split("/")) + ".py"
    if name.endswith("/"):
        return f"{name}: no generator under tools/vectors/gen/{name}"
    if not os.path.isfile(script):
        return f"{name}: no generator at {script}"
    output = output_of(name, script)
    if output is None:
        return f"{name}: a conventions generator names its file in one OUTPUT constant"
    if output.startswith("tests/vectors/"):
        return reproduce_vector(name, script)
    with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as cache:
        run = subprocess.run([sys.executable, "-I", "-X", f"pycache_prefix={cache}", script, out],
                             capture_output=True, text=True)
        if run.returncode != 0:
            return f"{name}: the generator failed\n{run.stderr.strip()}"
        files = written(out)
        if files != [output]:
            return f"{name}: wrote {files}, expected only {output}"
        fresh = os.path.join(out, *output.split("/"))
        if WRITE is not None:
            keep(fresh, output, WRITE)
            return None
        committed = os.path.join(REPO, *output.split("/"))
        if not os.path.isfile(committed):
            differing(fresh, output)
            return f"{name}: {output} is missing"
        if not filecmp.cmp(committed, fresh, shallow=False):
            differing(fresh, output)
            return f"{name}: {output} differs from a fresh generation"
    return None


def reproduce_vector(name, script):
    """A vector generator's failure, or None when it writes only its vector file, equal to the committed one."""
    with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as cache:
        # A fresh bytecode cache: a .pyc whose source changed within the same second, at the same size, would
        # otherwise be read as current, and the run would not see the change.
        run = subprocess.run([sys.executable, "-I", "-X", f"pycache_prefix={cache}", script, out],
                             capture_output=True, text=True)
        if run.returncode != 0:
            return f"{name}: the generator failed\n{run.stderr.strip()}"
        files = written(out)
        if files != [name + ".json"]:
            return f"{name}: wrote {files}, expected only {name}.json"
        committed = os.path.join(VECTORS, *name.split("/")) + ".json"
        fresh = os.path.join(out, *name.split("/")) + ".json"
        if WRITE is not None:
            keep(fresh, f"tests/vectors/{name}.json", WRITE)
            return None
        if not os.path.isfile(committed):
            differing(fresh, f"tests/vectors/{name}.json")
            return f"{name}: tests/vectors/{name}.json is missing"
        if not filecmp.cmp(committed, fresh, shallow=False):
            differing(fresh, f"tests/vectors/{name}.json")
            return f"{name}: tests/vectors/{name}.json differs from a fresh generation"
    return None


def main(args):
    global WRITE, KEEP
    jobs = os.cpu_count() or 1
    if "--write" in args:
        k = args.index("--write")
        if k + 1 >= len(args) or args[k + 1].startswith("--"):
            print(__doc__)
            return 2
        WRITE, args = os.path.abspath(args[k + 1]), args[:k] + args[k + 2:]
    if "--keep-differing" in args:
        k = args.index("--keep-differing")
        if WRITE is not None or k + 1 >= len(args) or args[k + 1].startswith("--"):
            print(__doc__)
            return 2
        KEEP, args = os.path.abspath(args[k + 1]), args[:k] + args[k + 2:]
    if "--jobs" in args:
        k = args.index("--jobs")
        if k + 1 >= len(args) or not args[k + 1].isdigit() or int(args[k + 1]) < 1:
            print(__doc__)
            return 2
        jobs, args = int(args[k + 1]), args[:k] + args[k + 2:]
    pins = sources.pins(sources.load_table(REPO))
    chosen = {}
    for name, alone in selected(args) or [(n, False) for n in all_generators()]:
        chosen[name] = chosen.get(name, False) or alone
    names, skipped, reds = [], 0, []
    for name, alone in chosen.items():
        rule = "run" if WRITE is not None else window_rule(alone, committed_version(name), pins)
        if rule == "skip":
            skipped += 1
        elif rule == "red":
            reds.append(f"{name}: its file is at QuantLib {sources.pin_version(pins[1])}, the previous pin; a changed "
                        f"generator writes its file at {pins[0]}")
        else:
            names.append(name)
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        failures = reds + [f for f in pool.map(reproduce, names) if f is not None]
    for f in failures:
        print("DIFFERS " + f)
    total = len(names) + len(reds)
    same = total - len(failures)
    if WRITE is not None:
        print(f"files {same}/{total} written into {WRITE}")
        return 0 if same == total else 1
    print(f"files {same}/{total} byte-identical"
          + (f"; {skipped} at {pins[1]} skipped" if pins[1] is not None else ""))
    if KEPT:
        print(f"fresh files kept: {len(KEPT)}, under {KEEP}")
    return 0 if same == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
