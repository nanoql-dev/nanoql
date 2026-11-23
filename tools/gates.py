# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The gates in order on the working tree, by docs/porting-playbook.md §8's commands: G1 the build, G2 the tests, G3
the vectors, G4 licensing, then CI's quick checks (the wheel parity check, nanoql-bind check and, on Windows,
nanoql-bind excel check), G5 reproducibility and G7 coverage. Each gate prints its exit and its minutes; a red one
doesn't stop the rest, and the script exits 1 if any gate reds. Each step's whole output goes to
TestResults/gates-logs/<gate>-<step>.log, emptied first; the script prints its last lines, and the log's path when it
reds.

Usage: .venv\\Scripts\\python -I tools/gates.py --quantlib <QuantLib worktree at the pin> [--previous <QuantLib worktree
           at the previous pin>] [--boost <Boost 1.90.0 root>] [--qlnet <QLNet checkout>] [--cxx-root <folder>]
           [--gates G1,G2,G3,G4,checks,G5,G7] [--generators <name>...] [--g7-all] [--members <base commit>]
           [--base <tree-ish>] [--dry-run]
       .venv\\Scripts\\python -I tools/gates.py --self-test

The roots are check-upstream.py's: --quantlib always, --previous while a move to a new QuantLib release is open,
--boost and --qlnet as the Upstream lines need them. --cxx-root is tools/cxx/build.py's root, needed when a harness
generator reruns. --gates picks gates by name.

G2 runs the suite plain with NANOQL_BITID_DIR naming an emptied folder of its own, TestResults/gates-bitid, and G3 reads
VectorAssert's tallies there, one row per vector file: a file's instances agree or it is a red, and "inline" (a test's
parsed text) is left out. G3 prints the files whole and the outputs bit for bit, beside count.py's total and agree.py.

The changes are the working tree's against --base (HEAD by default), untracked files included, as CI reads a pull
request's. G5 reruns the generators §8 names: each changed one; every one when a shared helper or a requirements file
changes; every harness generator (cxx/) when the harness, its client or a wheel generator changes; every QLNet
generator (qlnet/) when QLNet's vector program changes; or the ones --generators names. When a harness generator runs,
build.py and cxx.py --self-test run first. G7 runs, under coverage, the tagged classes (Oracle=QuantLib) of the test
files the change touches and of the test files naming a public type declared in a source file it changes, or the whole
tagged suite with --g7-all or when the classes' filters would pass FILTERS_MAX's characters (Windows' command line
takes 32,767); and, when the change reaches a QLNet port, the Oracle=QLNet classes so chosen (all of them when none
is); then check-coverage.py. --members <base> adds the rest of the suite under coverage and the members
report since that commit. --dry-run prints the commands without running them.
"""
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import sources  # noqa: E402

GATES = ("G1", "G2", "G3", "G4", "checks", "G5", "G7")
TESTS = "tests/NanoQL.Tests/"
GEN = "tools/vectors/gen/"
# A test class's oracle, by its folder (docs/porting-playbook.md §5: a test checks the placement).
ORACLES = (("TestSuite/", "QuantLib"), ("Vectors/", "QuantLib"), ("QLNet/", "QLNet"))
COVERAGE = ["--coverage", "--coverage-output-format", "cobertura", "--coverage-output", "coverage.cobertura.xml",
            "--coverage-settings", "tests/NanoQL.Tests/CodeCoverage.xml"]
# The coverage gate's class filters past this many characters run the whole tagged suite instead: Windows takes a
# command line of 32,767 characters, and dotnet test passes the filters on to the test host's.
FILTERS_MAX = 24000
CLASS = re.compile(r"^(?:\[[^\]]*\]\s*)*(?:public|internal)?\s*(?:static\s+|sealed\s+|abstract\s+|partial\s+)*"
                   r"class\s+(\w+)", re.M)


def changes(root, base):
    """The working tree's changed paths against base, untracked files included, with forward slashes."""
    diff = subprocess.run(["git", "-C", root, "diff", "--name-only", base], capture_output=True, text=True, check=True)
    untracked = subprocess.run(["git", "-C", root, "ls-files", "--others", "--exclude-standard"], capture_output=True,
                               text=True, check=True)
    return sorted({p for p in diff.stdout.splitlines() + untracked.stdout.splitlines() if p})


def generators(paths):
    """§8's rule: (every generator, [generators and folders to rerun])."""
    every, harness, names = False, False, set()
    for p in paths:
        if p.startswith(GEN) and p.endswith(".py"):
            name = p[len(GEN):-3]
            names.add(name)
            if not name.startswith(("cxx/", "qlnet/")):
                harness = True
        elif p.startswith(GEN):
            names.add(os.path.dirname(p[len(GEN):]) + "/")
        elif p.startswith("tools/vectors/qlnet/"):
            names.add("qlnet/")
        elif p == "tools/vectors/cxx.py" or p.startswith("tools/cxx/"):
            harness = True
        elif re.fullmatch(r"tools/vectors/[^/]+\.py|tools/vectors/[^/]*requirements\.txt", p):
            every = True
    if harness:
        names.add("cxx/")
    return every, sorted(names)


def oracle_of(path):
    rel = path[len(TESTS):]
    return next((oracle for folder, oracle in ORACLES if rel.startswith(folder)), None)


def test_classes(root, paths):
    """The test classes G7 runs, {oracle: sorted full names}: those of the changed test files and of the test files
    naming a public type declared in a changed source file; and whether the change reaches a QLNet port."""
    types, qlnet = set(), False
    for p in paths:
        if p.startswith(("src/NanoQL/", "src/NanoQL.Extensions/")) and p.endswith(".cs") and \
                os.path.isfile(os.path.join(root, p)):
            header = sources.Header(os.path.join(root, p))
            types |= {name for access, _, name in sources.top_level_types(header.text) if access == "public"}
            qlnet = qlnet or any(u.startswith("src/QLNet/") for u in header.upstream)
    naming = re.compile(r"\b(?:" + "|".join(sorted(map(re.escape, types))) + r")\b") if types else None
    chosen = {}
    for p in sources.git_files(root):
        if not (p.startswith(TESTS) and p.endswith(".cs")) or oracle_of(p) is None:
            continue
        text = sources.read_text(os.path.join(root, p))
        if p not in paths and not (naming and naming.search(text)):
            continue
        namespace = sources.NAMESPACE.search(text)
        for name in CLASS.findall(text):
            chosen.setdefault(oracle_of(p), set()).add(f"{namespace.group(1)}.{name}" if namespace else name)
    qlnet = qlnet or any(p.startswith(TESTS + "QLNet/") for p in paths)
    return {k: sorted(v) for k, v in chosen.items()}, qlnet


def wheel_module():
    """The path of the installed QuantLib-Python's QuantLib.py, which the wheel parity check reads."""
    run = subprocess.run([sys.executable, "-I", "-c", "import os, QuantLib; "
                          "print(os.path.join(os.path.dirname(QuantLib.__file__), 'QuantLib.py'))"],
                         capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else "<QuantLib.py of the venv's wheel>"


def plan(args, root=REPO):
    """The gates' steps, [(gate, label, command, environment additions)], and what G5 and G7 chose."""
    py = [sys.executable, "-I"]
    paths = changes(root, args["base"])
    steps, notes = [], []
    bitid = os.path.join(root, "TestResults", "gates-bitid")
    steps.append(("G1", "build", ["dotnet", "build", "NanoQL.slnx", "-c", "Release", "--no-incremental"], {}))
    steps.append(("G2", "tests", ["dotnet", "test", "--solution", "NanoQL.slnx", "-c", "Release", "--no-build"],
                  {"NANOQL_BITID_DIR": bitid}))
    steps.append(("G3", "count.py", py + ["tools/vectors/count.py"], {}))
    steps.append(("G3", "agree.py", py + ["tools/vectors/agree.py"], {}))
    steps.append(("G3", "tallies", ["<read the tallies>", bitid], {}))
    steps.append(("G4", "reuse lint", py + ["-m", "reuse", "lint"], {}))
    upstream = py + ["tools/check-upstream.py", args["quantlib"] or "<QuantLib worktree at the pin>"]
    for option in ("boost", "qlnet", "previous"):
        if args[option]:
            upstream += [f"--{option}", args[option]]
    steps.append(("G4", "check-upstream", upstream, {}))
    steps.append(("checks", "wheel parity", py + ["tools/bindings/wheelparity.py", wheel_module(),
                                                  "bindings/surface.json", "bindings/wheel-routes.json",
                                                  "--fail-on-gap"], {}))
    bind = ["dotnet", "run", "--project", "src/NanoQL.Bind", "-c", "Release", "--"]
    steps.append(("checks", "nanoql-bind check", bind + ["check"], {}))
    if os.name == "nt":
        steps.append(("checks", "nanoql-bind excel check", bind + ["excel", "check"], {}))
    every, names = (False, args["generators"]) if args["generators"] else generators(paths)
    if every or names:
        harness = every or any(n.startswith("cxx/") for n in names)
        notes.append("G5: " + ("every generator" if every else " ".join(names)))
        env = {}
        if harness:
            cxx_root = args["cxx_root"] or "<build.py's root>"
            steps.append(("G5", "build.py", py + ["tools/cxx/build.py", cxx_root, "--quantlib",
                                                  args["quantlib"] or "<QuantLib worktree at the pin>"], {}))
            env = {"NANOQL_HARNESS": os.path.join(cxx_root, "harness-build", "cxx-harness.exe")}
            steps.append(("G5", "cxx.py --self-test", py + ["tools/vectors/cxx.py", "--self-test"], env))
        steps.append(("G5", "reproduce.py", py + ["tools/vectors/reproduce.py"] + ([] if every else names), env))
    else:
        notes.append("G5: n/a, no generator, helper, harness or requirements change")
    chosen, qlnet = test_classes(root, paths)
    quantlib_classes = chosen.get("QuantLib", [])
    qlnet_classes = chosen.get("QLNet", []) if qlnet else []
    results = {name: os.path.join(root, "TestResults", f"gates-{name}") for name in ("coverage", "coverage-qlnet",
                                                                                   "coverage-rest")}
    test = ["dotnet", "test", "--solution", "NanoQL.slnx", "-c", "Release", "--no-build"]
    if args["g7_all"] or quantlib_classes or qlnet:
        length = len(" ".join(x for c in quantlib_classes + qlnet_classes for x in ("--filter-class", c)))
        whole = args["g7_all"] or length > FILTERS_MAX
        if whole:
            quantlib_classes, qlnet_classes = [], []
        filters = [x for c in quantlib_classes for x in ("--filter-class", c)]
        notes.append("G7: " + ("every tagged class" if args["g7_all"] else
                               f"every tagged class, the chosen classes' filters passing {FILTERS_MAX:,} characters"
                               if whole else f"{len(quantlib_classes)} tagged classes")
                     + (f", and the QLNet run's {len(qlnet_classes) or 'every'} classes" if qlnet else ""))
        # A change that reaches QLNet's ports alone has no run A: the QLNet run's report is read for both.
        if whole or quantlib_classes:
            steps.append(("G7", "run A", test + ["--filter-trait", "Oracle=QuantLib"] + filters + COVERAGE
                          + ["--results-directory", results["coverage"]], {}))
        check = py + ["tools/check-coverage.py",
                      results["coverage"] if whole or quantlib_classes else results["coverage-qlnet"]]
        if qlnet:
            steps.append(("G7", "run A'", test + ["--filter-trait", "Oracle=QLNet"]
                          + [x for c in qlnet_classes for x in ("--filter-class", c)] + COVERAGE
                          + ["--results-directory", results["coverage-qlnet"]], {}))
            check += ["--qlnet", results["coverage-qlnet"]]
        if args["members"]:
            if whole:
                rest = ["--filter-not-trait", "Oracle=QuantLib"] + (["--filter-not-trait", "Oracle=QLNet"] if qlnet
                                                                    else [])
            else:
                rest = [x for c in quantlib_classes + qlnet_classes for x in ("--filter-not-class", c)]
            steps.append(("G7", "the rest", test + rest + COVERAGE + ["--results-directory", results["coverage-rest"]],
                          {}))
            check += ["--all", results["coverage-rest"], "--since", args["members"]]
        steps.append(("G7", "check-coverage", check, {}))
    else:
        notes.append("G7: n/a, no tagged test class and no public type the change reaches")
    return steps, notes, results


def tallies(folder):
    """The vectors gate's bit-identical reading from VectorAssert's tally files: (a line to print, whether it's a
    red)."""
    rows = {}
    if not os.path.isdir(folder):
        return f"no tallies in {folder}: G2 didn't write them", True
    for name in os.listdir(folder):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            for line in f.read().splitlines():
                path, bit, real = line.split("\t")
                if path != "inline":
                    rows.setdefault(path, set()).add((int(bit), int(real)))
    clashes = sorted(p for p, v in rows.items() if len(v) > 1)
    single = {p: next(iter(v)) for p, v in rows.items() if len(v) == 1}
    whole = sum(1 for bit, real in single.values() if bit == real)
    bit = sum(b for b, _ in single.values())
    real = sum(r for _, r in single.values())
    line = f"bit-identical: {whole}/{len(single)} files whole; {bit}/{real} real outputs"
    if clashes:
        line += f"; RED: {len(clashes)} files whose instances disagree, the first {clashes[0]}"
    return line, bool(clashes)


def run_steps(steps, results, root, only, dry_run):
    """Runs the steps gate by gate, each step's whole output written to TestResults/gates-logs/<gate>-<step>.log and
    its last lines printed, with the log's path when it reds; returns the gates that red."""
    reds, minutes = set(), {}
    logs = os.path.join(root, "TestResults", "gates-logs")
    if not dry_run:
        shutil.rmtree(logs, ignore_errors=True)
        os.makedirs(logs)
    for gate in GATES:
        mine = [s for s in steps if s[0] == gate]
        if not mine or (only and gate not in only):
            continue
        start = time.perf_counter()
        for _, label, command, env in mine:
            shown = " ".join(f'"{c}"' if " " in c else c for c in command)
            if dry_run:
                print(f"{gate} {label}: " + (f"{' '.join(f'{k}={v}' for k, v in env.items())} " if env else "")
                      + shown)
                continue
            if command[0] == "<read the tallies>":
                line, red = tallies(command[1])
                print(f"{gate} {line}")
                reds |= {gate} if red else set()
                continue
            if label == "tests" and os.path.isdir(env["NANOQL_BITID_DIR"]):
                shutil.rmtree(env["NANOQL_BITID_DIR"])
            if label.startswith(("run A", "the rest")):
                shutil.rmtree(command[-1], ignore_errors=True)
            log = os.path.join(logs, f"{gate}-{re.sub(r'[^A-Za-z0-9.]+', '-', label).strip('-')}.log")
            try:
                out = subprocess.run(command, cwd=root, env=dict(os.environ, **env), capture_output=True, text=True,
                                     encoding="utf-8", errors="replace")
            except OSError as e:
                # A command that can't start (Windows' WinError 206 for one past its length among them) is the
                # step's red, and the rest go on.
                print(f"{gate} {label}: didn't start: {e}")
                reds.add(gate)
                continue
            with open(log, "w", encoding="utf-8") as f:
                f.write(shown + "\n\n" + out.stdout + out.stderr)
            tail = [ln for ln in (out.stdout + out.stderr).splitlines() if ln.strip()][-3:]
            print(f"{gate} {label}: exit {out.returncode}" + "".join(f"\n    {ln.strip()}" for ln in tail)
                  + (f"\n    the whole output: {log}" if out.returncode != 0 else ""))
            if out.returncode != 0:
                reds.add(gate)
        minutes[gate] = (time.perf_counter() - start) / 60
        if not dry_run:
            print(f"{gate}: {'RED' if gate in reds else 'green'} in {minutes[gate]:.1f} min")
    return reds


def parse(argv):
    args = {"quantlib": None, "previous": None, "boost": None, "qlnet": None, "cxx_root": None, "gates": None,
            "generators": [], "g7_all": False, "members": None, "base": "HEAD", "dry_run": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--quantlib", "--previous", "--boost", "--qlnet", "--cxx-root", "--gates", "--members", "--base"):
            if i + 1 >= len(argv):
                return None
            args[a[2:].replace("-", "_")] = argv[i + 1]
            i += 2
        elif a == "--generators":
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                args["generators"].append(argv[i])
                i += 1
        elif a in ("--g7-all", "--dry-run"):
            args[a[2:].replace("-", "_")] = True
            i += 1
        else:
            return None
    if args["gates"] is not None:
        args["gates"] = args["gates"].split(",")
        if any(g not in GATES for g in args["gates"]):
            return None
    return args


def main(argv):
    # Line by line, so a log the output is redirected to shows each step as it ends.
    sys.stdout.reconfigure(errors="backslashreplace", line_buffering=True)
    if argv == ["--self-test"]:
        return self_test()
    args = parse(argv)
    if args is None or (args["quantlib"] is None and not args["dry_run"]):
        print(__doc__)
        return 2
    steps, notes, results = plan(args)
    for note in notes:
        print(note)
    reds = run_steps(steps, results, REPO, args["gates"], args["dry_run"])
    if not args["dry_run"]:
        print("gates: " + (f"RED: {', '.join(g for g in GATES if g in reds)}" if reds else "green"))
    return 1 if reds else 0


def self_test():
    """The choice of the generators to rerun and the test classes to cover, by --dry-run over a planted change each,
    in a temporary repository whose base is its index's tree: each plant gives its expected commands; then the
    tallies' reading."""
    files = {
        "tools/vectors/vectors.py": "# shared helper\n",
        "tools/vectors/requirements.txt": "QuantLib==1.44\n",
        "tools/vectors/cxx.py": "# the harness's client\n",
        "tools/vectors/qlnet/Program.cs": "// QLNet's vector program\n",
        "tools/vectors/gen/time/date.py": "# a wheel generator\n",
        "tools/vectors/gen/cxx/time/date.py": "# a harness generator\n",
        "tools/cxx/src/time/date.cpp": "// the harness\n",
        "src/NanoQL/Time/Foo.cs": "namespace NanoQL;\n\npublic sealed class Foo\n{\n}\n",
        "src/NanoQL.Extensions/Bar.cs": "// Upstream: src/QLNet/Bar.cs @ QLNet-v1.13.2\n\n"
                                        "namespace NanoQL.Extensions;\n\npublic sealed class Bar\n{\n}\n",
        "tests/NanoQL.Tests/TestSuite/FooTests.cs": "namespace NanoQL.Tests.TestSuite;\n\npublic class FooTests\n{\n"
                                                    "    private readonly Foo foo = new();\n}\n",
        "tests/NanoQL.Tests/Vectors/DateVectorTests.cs": "namespace NanoQL.Tests.Vectors;\n\npublic class "
                                                         "DateVectorTests\n{\n}\n",
        "tests/NanoQL.Tests/Conventions/FooConventionTests.cs": "namespace NanoQL.Tests.Conventions;\n\npublic class "
                                                                "FooConventionTests\n{\n    // Foo\n}\n",
        "tests/NanoQL.Tests/QLNet/BarTests.cs": "namespace NanoQL.Tests.QLNet;\n\npublic class BarTests\n{\n"
                                                "    // Bar\n}\n",
    }
    plants = [  # (what, the files changed or added, expected parts of the G5 and G7 commands, absent parts)
        ("a wheel generator", {"tools/vectors/gen/time/date.py": "# changed\n"},
         ["reproduce.py cxx/ time/date", "build.py"], ["--coverage"]),
        ("a shared helper", {"tools/vectors/vectors.py": "# changed\n"}, ["reproduce.py\n", "build.py"],
         ["--coverage"]),
        ("a harness source", {"tools/cxx/src/time/date.cpp": "// changed\n"},
         ["reproduce.py cxx/\n", "cxx.py --self-test"], ["time/date"]),
        ("a requirements file", {"tools/vectors/requirements.txt": "QuantLib==1.45\n"}, ["reproduce.py\n"], []),
        ("an untracked generator", {"tools/vectors/gen/time/period.py": "# new\n"},
         ["reproduce.py cxx/ time/period"], ["time/date"]),
        ("QLNet's vector program", {"tools/vectors/qlnet/Program.cs": "// changed\n"}, ["reproduce.py qlnet/"],
         ["build.py"]),
        ("a changed test file", {"tests/NanoQL.Tests/Vectors/DateVectorTests.cs": "namespace NanoQL.Tests.Vectors;\n\n"
                                 "public class DateVectorTests\n{\n    // changed\n}\n"},
         ["--filter-class NanoQL.Tests.Vectors.DateVectorTests"], ["reproduce.py", "FooTests"]),
        ("a changed source type", {"src/NanoQL/Time/Foo.cs": "namespace NanoQL;\n\npublic sealed class Foo\n{\n"
                                   "    // changed\n}\n"},
         ["--filter-class NanoQL.Tests.TestSuite.FooTests"], ["FooConventionTests", "DateVectorTests", "Oracle=QLNet"]),
        ("a QLNet port", {"src/NanoQL.Extensions/Bar.cs": files["src/NanoQL.Extensions/Bar.cs"] + "// changed\n"},
         ["--filter-trait Oracle=QLNet --filter-class NanoQL.Tests.QLNet.BarTests", "--qlnet"], ["FooTests"]),
        # With the filters' bound lowered below one class's filter: the whole tagged suite, unfiltered.
        ("a changed source type, its filters past the bound", {"src/NanoQL/Time/Foo.cs": "namespace NanoQL;\n\npublic "
                                                               "sealed class Foo\n{\n    // changed\n}\n"},
         ["--no-build --coverage"], ["--filter-class"], 10),
    ]
    global FILTERS_MAX
    results, bound = [], FILTERS_MAX
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for what, planted, wanted, unwanted, *limit in plants:
            FILTERS_MAX = limit[0] if limit else bound
            root = os.path.join(tmp, re.sub(r"\W+", "-", what))
            for rel, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                with open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
            subprocess.run(["git", "init", "-q", root], check=True)
            subprocess.run(["git", "-C", root, "config", "core.autocrlf", "false"], check=True)
            subprocess.run(["git", "-C", root, "add", "-A"], check=True)
            base = subprocess.run(["git", "-C", root, "write-tree"], capture_output=True, text=True,
                                  check=True).stdout.strip()
            for rel, text in planted.items():
                with open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
            args = parse(["--quantlib", "<QuantLib>", "--cxx-root", "<cxx>", "--base", base, "--dry-run"])
            steps, _, _ = plan(args, root)
            text = "\n".join(" ".join(os.path.basename(c) if c.endswith(".py") else c for c in command)
                             for gate, _, command, _ in steps if gate in ("G5", "G7")) + "\n"
            text = text.replace("--filter-trait Oracle=QuantLib ", "")
            missing = [w for w in wanted if w not in text]
            extra = [u for u in unwanted if u in text]
            ok = not missing and not extra
            results.append(ok)
            print(f"  {'ok' if ok else 'FAILED'}: {what}" + ("" if ok else f" (missing {missing}, extra {extra}; "
                                                                           f"the commands: {text.strip()!r})"))
    FILTERS_MAX = bound
    # A step that can't start reds its gate and the next runs; each step's whole output is in its log, and a red
    # step's tail gives the log's path.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            reds = run_steps([("G1", "build", [os.path.join(tmp, "no-such-program")], {}),
                              ("G3", "count.py", [sys.executable, "-c", "print('ran')"], {}),
                              ("G4", "reuse lint", [sys.executable, "-c", "print('first red'); raise SystemExit(3)"],
                               {})], {}, tmp, None, False)
        logged = {}
        for name in ("G3-count.py.log", "G4-reuse-lint.log"):
            log = os.path.join(tmp, "TestResults", "gates-logs", name)
            with open(log, encoding="utf-8") if os.path.isfile(log) else io.StringIO() as f:
                logged[name] = f.read()
        text = printed.getvalue()
        ok = (reds == {"G1", "G4"} and "G1 build: didn't start" in text and "ran" in logged["G3-count.py.log"]
              and "first red" in logged["G4-reuse-lint.log"] and "the whole output: " in text
              and text.count("the whole output: ") == 1)
        results.append(ok)
        print(f"  {'ok' if ok else 'FAILED'}: a step that can't start reds its gate, the next runs, each output "
              "logged, a red one's log named" + ("" if ok else f" (reds {sorted(reds)}; printed {text!r})"))
    # The vectors gate's reading of the tallies: a file's two instances agreeing, "inline" left out; then two that
    # disagree.
    with tempfile.TemporaryDirectory() as tmp:
        for n, row in enumerate(["a.json\t2\t3", "a.json\t2\t3", "b.json\t5\t5", "inline\t1\t9"]):
            with open(os.path.join(tmp, f"{n}.tsv"), "w", encoding="utf-8") as f:
                f.write(row + "\n")
        line, red = tallies(tmp)
        ok = line == "bit-identical: 1/2 files whole; 7/8 real outputs" and not red
        results.append(ok)
        print(f"  {'ok' if ok else 'FAILED'}: the tallies, one row per file" + ("" if ok else f" ({line})"))
        with open(os.path.join(tmp, "4.tsv"), "w", encoding="utf-8") as f:
            f.write("b.json\t4\t5\n")
        line, red = tallies(tmp)
        results.append(red)
        print(f"  {'ok' if red else 'FAILED'}: the tallies, a file's instances disagreeing is a red" +
              ("" if red else f" ({line})"))
    print(f"self-test: {sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
