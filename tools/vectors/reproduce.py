# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The reproducibility gate: reruns generators into a temporary folder and compares each file they write with the
working tree's, byte for byte (docs/porting-playbook.md §8).

Usage: .venv\\Scripts\\python -I tools/vectors/reproduce.py [--jobs <n>] [--write <folder> | --keep-differing <folder>]
           [--known-differences <list>] [<generator> ...]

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

--known-differences reads a machine's list of the vector files it doesn't reproduce byte for byte, each with its
reason, as CI's runner's (tests/known-differences/reproducibility/<runner>.txt), and doesn't go with --write. A listed
file that differs passes, with a notice, when it agrees with the committed one but in its numbers' last places: the
same structure and text, and each number within the vectors' tolerance at scale 1, |a - b| <= 1e-10 * max(|a|, |b|, 1)
(docs/porting-playbook.md §7.3); any other difference is a red. A listed file that reproduces is a warning, for the
list to drop. Each of the list's lines, after its "#" comment lines, is a committed vector file's path from the
repository root, a colon and its reason.
"""
import concurrent.futures
import filecmp
import json
import math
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
# --known-differences' list, {path from the repository root: reason}; the listed files that differed within the
# tolerance, each with its largest difference, and those that reproduced.
KNOWN = {}
WITHIN = []
REPRODUCED = []
# The vectors' relative tolerance (docs/porting-playbook.md §7.3), here at scale 1.
TOLERANCE = 1e-10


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


def annotate(kind, message):
    """A GitHub Actions annotation, which a local run prints as text."""
    return f"::{kind}::" + message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def known_differences(path):
    """--known-differences' list, {path from the repository root: reason}, and None; or None and the line it refuses:
    one that isn't a committed vector file's path, a colon and a reason, or that names a file twice."""
    listed = {}
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        return None, f"{path}: {e.strerror}"
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        rel, colon, reason = line.partition(": ")
        if (not colon or not reason.strip() or not rel.startswith("tests/vectors/") or not rel.endswith(".json")
                or not os.path.isfile(os.path.join(REPO, *rel.split("/"))) or rel in listed):
            return None, f"{path}, line {n}: {line}"
        listed[rel] = reason.strip()
    return listed, None


def agreement(a, b, at=""):
    """Where two JSON values first disagree beyond their numbers' last places, as a path such as
    .cases[3].expected.NPV[2] ("" for the whole), or None where they agree; and then the largest
    |a - b| / max(|a|, |b|, 1) of their numbers. Keys, lengths, types and every other value must be equal."""
    if type(a) is not type(b):
        return at, 0.0
    if isinstance(a, dict):
        if list(a) != list(b):
            return at, 0.0
        pairs = [(f"{at}.{k}", a[k], b[k]) for k in a]
    elif isinstance(a, list):
        if len(a) != len(b):
            return at, 0.0
        pairs = [(f"{at}[{i}]", x, y) for i, (x, y) in enumerate(zip(a, b))]
    elif isinstance(a, float):
        if a == b or (math.isnan(a) and math.isnan(b)):
            return None, 0.0
        scale = max(abs(a), abs(b), 1.0)
        if math.isfinite(a) and math.isfinite(b) and abs(a - b) <= TOLERANCE * scale:
            return None, abs(a - b) / scale
        return at, 0.0
    else:
        return (None if a == b else at), 0.0
    largest = 0.0
    for p, x, y in pairs:
        where, d = agreement(x, y, p)
        if where is not None:
            return where, 0.0
        largest = max(largest, d)
    return None, largest


def within(name, rel, committed, fresh):
    """A listed file that differs: None, the file going into WITHIN with its largest difference, when it agrees with
    the committed one but in its numbers' last places, and its failure otherwise."""
    try:
        with open(committed, encoding="utf-8") as f, open(fresh, encoding="utf-8") as g:
            a, b = json.load(f), json.load(g)
    except ValueError as e:
        return f"{name}: {rel} differs from a fresh generation, which doesn't read as JSON ({e})"
    where, largest = agreement(a, b)
    if where is not None:
        return f"{name}: {rel} differs from a fresh generation beyond its known difference, at {where or 'the top'}"
    WITHIN.append((rel, largest))
    return None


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
        rel = f"tests/vectors/{name}.json"
        committed = os.path.join(VECTORS, *name.split("/")) + ".json"
        fresh = os.path.join(out, *name.split("/")) + ".json"
        if WRITE is not None:
            keep(fresh, rel, WRITE)
            return None
        if not os.path.isfile(committed):
            differing(fresh, rel)
            return f"{name}: {rel} is missing"
        if not filecmp.cmp(committed, fresh, shallow=False):
            differing(fresh, rel)
            if rel in KNOWN:
                return within(name, rel, committed, fresh)
            return f"{name}: {rel} differs from a fresh generation"
        if rel in KNOWN:
            REPRODUCED.append(rel)
    return None


def main(args):
    global WRITE, KEEP, KNOWN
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
    if "--known-differences" in args:
        k = args.index("--known-differences")
        if WRITE is not None or k + 1 >= len(args) or args[k + 1].startswith("--"):
            print(__doc__)
            return 2
        listed, refused = known_differences(args[k + 1])
        if refused is not None:
            print(f"not a list of known differences: {refused}")
            return 2
        KNOWN, args = listed, args[:k] + args[k + 2:]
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
    for rel, largest in sorted(WITHIN):
        print(annotate("notice", f"a known difference, within the tolerance (at most {largest:.1e} of "
                                 f"max(|a|, |b|, 1)): {rel}: {KNOWN[rel]}"))
    for rel in sorted(REPRODUCED):
        print(annotate("warning", f"a known difference reproduced, for the list to drop: {rel}"))
    total = len(names) + len(reds)
    same = total - len(failures) - len(WITHIN)
    if WRITE is not None:
        print(f"files {same}/{total} written into {WRITE}")
        return 0 if same == total else 1
    print(f"files {same}/{total} byte-identical"
          + (f"; {skipped} at {pins[1]} skipped" if pins[1] is not None else "")
          + (f"; {len(WITHIN)} within the tolerance, as listed" if WITHIN else ""))
    if KEPT:
        print(f"fresh files kept: {len(KEPT)}, under {KEEP}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
