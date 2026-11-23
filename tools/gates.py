# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The gates in order on the working tree, by docs/porting-playbook.md §8's commands: G1 the build, G2 the tests, G3
the vectors, G4 licensing, then CI's quick checks (the wheel parity check, nanoql-bind check and, on Windows,
nanoql-bind excel check), G5 reproducibility and G7 coverage. Each gate prints its exit and its minutes, and each
coverage run its own; a red one doesn't stop the rest, and the script exits 1 if any gate reds. Each step's whole output
goes to TestResults/gates-logs/<gate>-<step>.log, emptied first; the script prints its last lines, and the log's path
when it reds.

Usage: .venv\\Scripts\\python -I tools/gates.py --quantlib <QuantLib worktree at the pin> [--previous <QuantLib worktree
           at the previous pin>] [--boost <Boost 1.90.0 root>] [--qlnet <QLNet checkout>] [--cxx-root <folder>]
           [--gates G1,G2,G3,G4,checks,G5,G7] [--generators <name>...] [--g7-all] [--classes <tagged class>...]
           [--members <base commit> [--full-rest]] [--base <tree-ish>] [--incremental] [--shards <n>] [--dry-run]
       .venv\\Scripts\\python -I tools/gates.py --print-generators (<base> | --dispatch [<generator>...])
       .venv\\Scripts\\python -I tools/gates.py --stop
       .venv\\Scripts\\python -I tools/gates.py --self-test

The roots are check-upstream.py's: --quantlib always, --previous while a move to a new QuantLib release is open,
--boost and --qlnet as the Upstream lines need them. --cxx-root is tools/cxx/build.py's root, needed when a harness
generator reruns. --gates picks gates by name. G1 builds clean, the commit's gates; --incremental builds incrementally,
for a quick rebuild between fixes.

G2 runs the suite plain with --output Detailed and NANOQL_BITID_DIR naming an emptied folder of its own,
TestResults/gates-bitid. Its whole output is TestResults/gates-logs/G2-tests.log, its summary the last lines, and each
test class's time and tests, read from it, go to TestResults/gates-times.tsv, which the coverage runs' shards balance
on and which stays between runs, so --gates G7 reads the last G2's. G3 runs count.py (its table in G3-count.py.log)
and agree.py, then reads VectorAssert's tallies, one row per vector file: a file's instances agree or it is a red, and
"inline" (a test's parsed text) is left out. It prints the files whole and the outputs bit for bit for the wheel's
files, the harness's (cxx/) and QLNet's (qlnet/), and in all; each file's row goes to G3-bitid.tsv, and the files not
whole to G3-tallies.log.

The changes are the working tree's against --base (HEAD by default), untracked files included, as CI reads a pull
request's. G5 reruns the generators §8 names: each changed one; the generator of each file a generator writes that the
change adds, changes or deletes (tests/vectors/<name>.json, gen/<name>.py's, and a conventions generator's OUTPUT);
every one when a shared helper or a requirements file changes; every harness generator (cxx/) when the harness, its
client or a wheel generator changes; every QLNet generator (qlnet/) when QLNet's vector program changes; or the ones
--generators names. A generator the change deletes isn't rerun, and a file under tests/vectors/ or a deleted
generator's file that the tree holds and no generator writes, an orphan, reds G5. When a harness generator runs,
build.py and cxx.py --self-test run first.

G7 runs the tests under coverage, in covered runs. Run A takes the tagged classes (Oracle=QuantLib) of the test files
the change touches and of the test files naming a public type declared in a source file it changes, with the tagged
classes --classes names; run A' the Oracle=QLNet classes so chosen, or named, when the change reaches a QLNet port
(every one when none is). The trait sits on every test class of NanoQL.Tests.TestSuite and NanoQL.Tests.Vectors, and
Oracle=QLNet on every one of NanoQL.Tests.QLNet (Conventions/OracleTraitTests.cs), so --g7-all runs every class G2 ran
of the first two as run A and of the third as run A'. A run holds only classes G2 ran a test of, each chosen class
with the classes nested in it (Outer+Inner in G2's names); one left with no class, when a source file the coverage
check reads changed or --members is given, runs on no class: a covered run matching no test, whose exit 8
--ignore-exit-code 8 turns to 0, so the check reads each changed type at 0.

Each run splits its classes over single-threaded processes (--max-threads 1) by G2's times, longest first, each to the
least loaded: run A and run A' one per full minute of their G2 time, the rest every shard, the shards --shards (the
processor count less 4, 1 to 16) and more, smaller ones where a shard's command line would pass COMMAND_MAX characters
(Windows takes 32,767), --shards of them at a time. Each shard reports into <folder>-shards/<k>, and Microsoft's
dotnet-coverage, which dotnet tool restore installs from .config/dotnet-tools.json, merges the reports into
<folder>/coverage.cobertura.xml; a run of one shard reports into the folder itself. Run A reports into
TestResults/gates-coverage, run A' into TestResults/gates-coverage-qlnet. Then check-coverage.py, reading the change
against --base, with --qlnet when run A' ran.

--members <base> adds the members report since that commit, subset-first: the classes of the test files changed since
the base and of the test files naming a public type of a source file changed since it, in every test folder, less the
classes of run A and run A', run under coverage into TestResults/gates-coverage-rest. The report on run A, A' and the
subset reading 0 is the suite's 0, and ends it. A list of members stops it there, an upper bound for the suite's, G7
still green: close them and rerun, or rerun with --full-rest, which then runs the rest of the suite, every class G2
ran less those of run A and run A', with the count check: A, A' and the rest add up to G2's total, or G7 reds. A
report that can't be read runs the rest too. With Git's empty tree as the base, the whole library's report, the
subset is the whole rest, and the count check applies to it.

Every dotnet test carries --exit-on-process-exit with this script's process id, so a test host ends when the script
does, and the commands run with DOTNET_CLI_TELEMETRY_OPTOUT=1. While a run goes, it holds TestResults/gates.lock,
which a second run in the tree refuses; --stop ends the run holding it, with its processes, waits for the tree's
test hosts to end and names what it ended. With no run holding the lock it ends nothing, and names any test host
running in the tree, a run of someone else's. Ctrl+C ends the steps' processes before the script exits. --dry-run
prints the commands without running them, the coverage runs' shards split by the times the last G2 wrote, or by name,
with a note, when there are none (a real G7 run refuses then).

--print-generators prints the generators G5 chooses as the lines CI's reproducibility job appends to
$GITHUB_OUTPUT: run, cxx and qlnet (true or false: any generator, a harness one, a QLNet one) and args (the generators
and folders reproduce.py takes, empty for every generator); for a pull request, the change against <base> (HEAD^1, the
merge's first parent), exiting 1 and naming each orphan; for a workflow dispatch, the generators named, or every
generator when none is.
"""
import base64
import contextlib
import io
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "vectors"))
import reproduce  # noqa: E402
import sources  # noqa: E402

GATES = ("G1", "G2", "G3", "G4", "checks", "G5", "G7")
TESTS = "tests/NanoQL.Tests/"
GEN = "tools/vectors/gen/"
VECTOR_FILES = "tests/vectors/"
# A test class's oracle, by its folder (docs/porting-playbook.md §5: a test checks the placement), and by its
# namespace.
ORACLES = (("TestSuite/", "QuantLib"), ("Vectors/", "QuantLib"), ("QLNet/", "QLNet"))
TAGGED = {"QuantLib": ("NanoQL.Tests.TestSuite.", "NanoQL.Tests.Vectors."), "QLNet": ("NanoQL.Tests.QLNet.",)}
TEST = ["dotnet", "test", "--solution", "NanoQL.slnx", "-c", "Release", "--no-build"]
COVERAGE = ["--coverage", "--coverage-output-format", "cobertura", "--coverage-output", "coverage.cobertura.xml",
            "--coverage-settings", "tests/NanoQL.Tests/CodeCoverage.xml"]
# A shard's command line stays under this many characters: Windows takes 32,767, and dotnet test passes the filters on
# to the test application's command line.
COMMAND_MAX = 24000
# The shards of run A and run A': one per full minute of their classes' G2 time, since a covered process takes some
# 40 s to start when many start at once.
SHARD_LOAD = 60
# The class a covered run on no class names, which no test holds.
NO_CLASS = "NanoQL.Tests.RunAHoldsNoClass"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
TIMES = "TestResults/gates-times.tsv"
LOCK = "TestResults/gates.lock"
# The lock's file holds the process ids in its first LOCK_TEXT bytes; the lock itself is on the byte at LOCK_BYTE, so a
# reader of the ids never meets it.
LOCK_TEXT, LOCK_BYTE = 2048, 4096
TELEMETRY = {"DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
CLASS = re.compile(r"^(?:\[[^\]]*\]\s*)*(?:public|internal)?\s*(?:static\s+|sealed\s+|abstract\s+|partial\s+)*"
                   r"class\s+(\w+)", re.M)
# A test's line in G2's detailed output: its outcome, class, test and time.
TEST_LINE = re.compile(r"^(?:passed|failed|skipped) (NanoQL\.Tests\.[A-Za-z0-9_]+\.[A-Za-z0-9_+]+)\.\S.*"
                       r"\((?:(\d+)m )?(?:(\d+)s )?(\d+)ms\)\s*$")

# The processes this run started that still run, {id: process}, and the lock it holds.
LIVE = {}
HELD = None


# Processes: started, recorded in the lock, ended.

def environment(extra):
    """A command's environment: the caller's, the .NET tools' telemetry off, and the step's own variables."""
    return dict(os.environ, **TELEMETRY, **extra)


def start(command, cwd, env, out):
    """Starts a command, its output into out, recorded among the live processes of this run. On POSIX each gets a
    session of its own, so --stop and Ctrl+C end its whole group."""
    process = subprocess.Popen(command, cwd=cwd, env=environment(env), stdout=out, stderr=subprocess.STDOUT,
                               start_new_session=os.name != "nt")
    LIVE[process.pid] = process
    if HELD is not None:
        HELD.write(sorted(LIVE))
    return process


def finished(process):
    LIVE.pop(process.pid, None)
    if HELD is not None:
        HELD.write(sorted(LIVE))


def wait(process):
    """The process's exit status, waited for in short steps, so Ctrl+C reaches the script."""
    while True:
        try:
            code = process.wait(timeout=0.5)
            finished(process)
            return code
        except subprocess.TimeoutExpired:
            continue


def kill_tree(pid):
    """Ends a process and the processes it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
        return
    for kill in (lambda: os.killpg(pid, signal.SIGKILL), lambda: os.kill(pid, signal.SIGKILL)):
        try:
            kill()
        except (ProcessLookupError, PermissionError):
            pass


def alive(pid):
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        ok = kernel.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel.CloseHandle(handle)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def test_hosts(root):
    """The ids of the processes running this tree's test application: the coverage controller and the test host."""
    folder = os.path.normcase(os.path.join(os.path.abspath(root), "tests", "NanoQL.Tests", "bin"))
    if os.name == "nt":
        script = ("Get-CimInstance Win32_Process -Filter \"Name = 'NanoQL.Tests.exe'\" | "
                  "ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.ExecutablePath }")
        listed = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                                 base64.b64encode(script.encode("utf-16-le")).decode("ascii")],
                                capture_output=True, text=True)
        rows = [line.split("|", 1) for line in listed.stdout.splitlines() if "|" in line]
    else:
        listed = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True)
        rows = [line.strip().split(None, 1) for line in listed.stdout.splitlines() if len(line.split(None, 1)) == 2]
    return sorted(int(pid) for pid, path in rows if pid.strip().isdigit() and folder in os.path.normcase(path))


class Lock:
    """TestResults/gates.lock: the process id of the gates run holding it and its live processes' ids, and an advisory
    lock that the system releases when its holder exits."""

    def __init__(self, root):
        self.path = os.path.join(root, *LOCK.split("/"))
        self.file = None

    def acquire(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        f = os.fdopen(os.open(self.path, os.O_RDWR | os.O_CREAT), "r+b", buffering=0)
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(LOCK_BYTE)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return False
        self.file = f
        self.write([])
        return True

    def write(self, children):
        self.file.seek(0)
        self.file.write(" ".join(str(p) for p in [os.getpid()] + list(children)).encode("ascii").ljust(LOCK_TEXT))

    def pids(self):
        # Unbuffered, so the read asks for the ids' bytes alone: on Windows a read reaching the locked byte fails.
        try:
            with open(self.path, "rb", buffering=0) as f:
                return [int(p) for p in f.read(LOCK_TEXT).split() if p.isdigit()]
        except OSError:
            return []

    def release(self):
        if self.file is None:
            return
        if os.name == "nt":
            import msvcrt
            self.file.seek(LOCK_BYTE)
            msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
        self.file.close()
        self.file = None


def stop(root, patience=60):
    """Ends the run holding the tree's lock, with its live processes, then waits for the tree's test hosts to end,
    ending any left after half the patience: ([lines to print], whether nothing is left). With no run holding the lock
    it ends nothing: a test host then running in the tree is someone else's (a test run started by hand, an IDE's),
    listed and left alone."""
    lock = Lock(root)
    if lock.acquire():
        lock.release()
        hosts = test_hosts(root)
        return [f"gates: no run holds {LOCK}, so nothing is ended"] + (
            [f"gates: test hosts outside a gates run, left alone: {', '.join(map(str, hosts))}"] if hosts else []), True
    pids = lock.pids()
    lines = [f"gates: ending the run {pids[0] if pids else '?'}"
             + (f" and its processes {', '.join(map(str, pids[1:]))}" if pids[1:] else "")]
    # Each recorded process still running is ended, a child often with its parent's tree.
    ended = [pid for pid in pids if alive(pid)]
    for pid in ended:
        kill_tree(pid)
    started = time.monotonic()
    while True:
        free = lock.acquire()
        if free:
            lock.release()
        left, hosts = [p for p in pids if alive(p)], test_hosts(root)
        if (free and not left and not hosts) or time.monotonic() - started > patience:
            break
        if time.monotonic() - started > patience / 2:
            for pid in left + hosts:
                kill_tree(pid)
                ended += [] if pid in ended else [pid]
        time.sleep(1)
    lines.append(f"gates: ended {', '.join(map(str, ended)) or 'none'}; the lock {'free' if free else 'still held'}; "
                 f"processes of that run left {len(left)}, the tree's test hosts left {len(hosts)}")
    return lines, free and not left and not hosts


# What the change calls for: the generators of G5 and the classes of G7.

def changes(root, base):
    """The working tree's changed paths against base, untracked files included, with forward slashes; a renamed file by
    both its paths, so a renamed generator's old path reads as deleted."""
    diff = subprocess.run(["git", "-C", root, "diff", "--name-only", "--no-renames", base], capture_output=True,
                          text=True, check=True)
    untracked = subprocess.run(["git", "-C", root, "ls-files", "--others", "--exclude-standard"], capture_output=True,
                               text=True, check=True)
    return sorted({p for p in diff.stdout.splitlines() + untracked.stdout.splitlines() if p})


def writers(root):
    """The file each generator in the tree writes, {path from the repository root: generator}, by reproduce.py's
    rule."""
    out = {}
    gen = os.path.join(root, *GEN.rstrip("/").split("/"))
    for dp, _, fns in os.walk(gen):
        for fn in fns:
            if fn.endswith(".py"):
                script = os.path.join(dp, fn)
                name = os.path.relpath(script, gen).replace(os.sep, "/")[:-3]
                output = reproduce.output_of(name, script)
                if output is not None:
                    out.setdefault(output, name)
    return out


def deleted_output(root, base, path):
    """The file a generator the change deletes wrote, read at the base, or None."""
    shown = subprocess.run(["git", "-C", root, "show", f"{base}:{path}"], capture_output=True)
    if shown.returncode != 0:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "generator.py")
        with open(script, "wb") as f:
            f.write(shown.stdout)
        return reproduce.output_of(path[len(GEN):-3], script)


def generators(root, base, paths):
    """§8's rule: (every generator, [generators and folders to rerun], [orphans]). A file a generator writes that the
    change adds, changes or deletes reruns that generator; a generator the change deletes isn't rerun; and an orphan is
    a file the tree holds under tests/vectors/, or a deleted generator's, that no generator in the tree writes."""
    every, harness, names, orphans = False, False, set(), set()
    written = writers(root)
    for p in paths:
        if p.startswith(GEN) and p.endswith(".py"):
            name = p[len(GEN):-3]
            if os.path.isfile(os.path.join(root, p)):
                names.add(name)
            else:
                output = deleted_output(root, base, p)
                if output and output not in written and os.path.isfile(os.path.join(root, *output.split("/"))):
                    orphans.add(output)
            if not name.startswith(("cxx/", "qlnet/")):
                harness = True
        elif p.startswith(GEN):
            # A generator's data file reruns its folder, while the folder still holds a generator.
            folder = os.path.dirname(p[len(GEN):])
            under = os.path.join(root, *GEN.rstrip("/").split("/"), *folder.split("/"))
            if any(fn.endswith(".py") for _, _, fns in os.walk(under) for fn in fns):
                names.add(folder + "/")
        elif p.startswith("tools/vectors/qlnet/"):
            names.add("qlnet/")
        elif p == "tools/vectors/cxx.py" or p.startswith("tools/cxx/"):
            harness = True
        elif re.fullmatch(r"tools/vectors/[^/]+\.py|tools/vectors/[^/]*requirements\.txt", p):
            every = True
        if p in written:
            names.add(written[p])
        elif p.startswith(VECTOR_FILES) and os.path.isfile(os.path.join(root, *p.split("/"))):
            orphans.add(p)
    if harness:
        names.add("cxx/")
    return every, sorted(names), sorted(orphans)


def print_generators(root, base, dispatch, named):
    """The generators G5 chooses, as the lines CI's reproducibility job appends to $GITHUB_OUTPUT: ([lines], exit
    status, a line for the job's log)."""
    if dispatch:
        every, names, orphans = not named, sorted(set(named)), []
    else:
        every, names, orphans = generators(root, base, changes(root, base))
    if orphans:
        return [], 1, "\n".join(f"{p}: a generated file no generator in the tree writes" for p in orphans)
    run = every or bool(names)
    cxx = every or any(n.startswith("cxx/") for n in names)
    qlnet = every or any(n.startswith("qlnet/") for n in names)
    lines = [f"run={str(run).lower()}", f"cxx={str(cxx).lower()}", f"qlnet={str(qlnet).lower()}",
             "args=" + ("" if every else " ".join(names))]
    return lines, 0, (f"rerun: {'every generator' if every else ' '.join(names) or 'none'} (run {str(run).lower()}, "
                      f"harness {str(cxx).lower()}, QLNet {str(qlnet).lower()})")


def oracle_of(path):
    rel = path[len(TESTS):]
    return next((oracle for folder, oracle in ORACLES if rel.startswith(folder)), None)


def test_classes(root, paths, every_folder=False):
    """The test classes of the changed test files and of the test files naming a public type declared in a changed
    source file, {oracle: sorted full names}, the tagged folders' or, with every_folder, every folder's (None for one no
    oracle tags); and whether the change reaches a QLNet port."""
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
        if not (p.startswith(TESTS) and p.endswith(".cs")) or (oracle_of(p) is None and not every_folder):
            continue
        text = sources.read_text(os.path.join(root, p))
        if p not in paths and not (naming and naming.search(text)):
            continue
        namespace = sources.NAMESPACE.search(text)
        for name in CLASS.findall(text):
            chosen.setdefault(oracle_of(p), set()).add(f"{namespace.group(1)}.{name}" if namespace else name)
    qlnet = qlnet or any(p.startswith(TESTS + "QLNet/") for p in paths)
    return {k: sorted(v) for k, v in chosen.items()}, qlnet


def every_test_class(root):
    """Every test file's classes by name, for a dry run with no G2 times."""
    out = set()
    for p in sources.git_files(root):
        if p.startswith(TESTS) and p.endswith(".cs"):
            text = sources.read_text(os.path.join(root, p))
            namespace = sources.NAMESPACE.search(text)
            out |= {f"{namespace.group(1)}.{name}" if namespace else name for name in CLASS.findall(text)}
    return out


def checked_source(root, path):
    """Whether check-coverage.py reads a changed file's types: a .cs file under src/NanoQL/ with an Upstream line, or
    under src/NanoQL.Extensions/."""
    full = os.path.join(root, *path.split("/"))
    if not (path.endswith(".cs") and os.path.isfile(full)):
        return False
    return path.startswith("src/NanoQL.Extensions/") or (path.startswith("src/NanoQL/") and
                                                         bool(sources.Header(full).upstream))


def empty_tree(root, base):
    if base == EMPTY_TREE:
        return True
    resolved = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", f"{base}^{{tree}}"],
                              capture_output=True, text=True)
    return resolved.stdout.strip() == EMPTY_TREE


def wheel_module():
    """The path of the installed QuantLib-Python's QuantLib.py, which the wheel parity check reads."""
    run = subprocess.run([sys.executable, "-I", "-c", "import os, QuantLib; "
                          "print(os.path.join(os.path.dirname(QuantLib.__file__), 'QuantLib.py'))"],
                         capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else "<QuantLib.py of the venv's wheel>"


def folders_of(root):
    return {name: os.path.join(root, "TestResults", f"gates-{name}") for name in ("coverage", "coverage-qlnet",
                                                                                  "coverage-rest")}


def plan(args, root=REPO, pid=None):
    """The steps of every gate but G7, [(gate, label, command, environment additions)], the notes on what G5 and G7
    chose, and the choice for G7, a dict, or None when G7 has nothing to run."""
    pid = os.getpid() if pid is None else pid
    py = [sys.executable, "-I"]
    paths = changes(root, args["base"])
    steps, notes = [], []
    bitid = os.path.join(root, "TestResults", "gates-bitid")
    steps.append(("G1", "build", ["dotnet", "build", "NanoQL.slnx", "-c", "Release"]
                  + ([] if args["incremental"] else ["--no-incremental"]), {}))
    steps.append(("G2", "tests", TEST + ["--output", "Detailed", "--exit-on-process-exit", str(pid)],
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
    every, names, orphans = generators(root, args["base"], paths)
    if args["generators"]:
        every, names = False, args["generators"]
    if orphans:
        notes.append(f"G5: RED: {len(orphans)} generated files no generator in the tree writes")
        steps.append(("G5", "orphans", ["<the orphans>"] + orphans, {}))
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
    elif not orphans:
        notes.append("G5: n/a, no generator, generated file, helper, harness or requirements change")
    chosen, qlnet = test_classes(root, paths)
    a, aprime = set(chosen.get("QuantLib", [])), set(chosen.get("QLNet", []))
    for name in args["classes"]:
        if name.startswith(TAGGED["QLNet"]):
            aprime.add(name)
            qlnet = True
        else:
            a.add(name)
    checked = any(checked_source(root, p) for p in paths)
    if not (args["g7_all"] or a or qlnet or checked or args["members"]):
        notes.append("G7: n/a, no tagged test class, no source file the coverage check reads, and no --members")
        return steps, notes, None
    subset = None
    if args["members"]:
        if empty_tree(root, args["members"]):
            subset = "whole"
        else:
            since, _ = test_classes(root, changes(root, args["members"]), every_folder=True)
            subset = sorted({c for classes in since.values() for c in classes})
    g7 = {"g7_all": args["g7_all"], "a": sorted(a), "aprime": sorted(aprime) if qlnet else [],
          "qlnet": qlnet or args["g7_all"], "members": args["members"], "subset": subset, "base": args["base"]}
    notes.append("G7: run A on " + ("every tagged class" if args["g7_all"] else f"{len(a)} chosen tagged classes"
                                    if a else "no class")
                 + (", run A' on " + ("every QLNet class" if args["g7_all"] or not aprime else
                                      f"{len(aprime)} chosen QLNet classes") if g7["qlnet"] else "")
                 + (f"; the members report since {args['members']}, its subset "
                    + ("the whole rest" if subset == "whole" else f"of {len(subset)} chosen classes")
                    if args["members"] else ""))
    return steps, notes, g7


# The test times G2 writes, and the tallies G3 reads.

def times_of(text):
    """G2's detailed output read per class: ({class: seconds}, {class: tests}, the summary's total or None)."""
    seconds, tests = {}, {}
    for line in text.splitlines():
        m = TEST_LINE.match(line.rstrip())
        if m:
            minutes, secs, ms = (int(x) if x else 0 for x in m.group(2, 3, 4))
            seconds[m.group(1)] = seconds.get(m.group(1), 0.0) + minutes * 60 + secs + ms / 1000
            tests[m.group(1)] = tests.get(m.group(1), 0) + 1
    totals = re.findall(r"^\s*total:\s*(\d+)", text, re.M)
    return seconds, tests, int(totals[-1]) if totals else None


def write_times(root, seconds, tests, total):
    path = os.path.join(root, *TIMES.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"total\t{total if total is not None else sum(tests.values())}\n")
        for name in sorted(seconds):
            f.write(f"{name}\t{seconds[name]:.3f}\t{tests[name]}\n")


def read_times(root):
    """The last G2's ({class: seconds}, {class: tests}, its total), or None when there are none."""
    path = os.path.join(root, *TIMES.split("/"))
    if not os.path.isfile(path):
        return None
    seconds, tests, total = {}, {}, None
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            parts = line.split("\t")
            if parts[0] == "total":
                total = int(parts[1])
            elif len(parts) == 3:
                seconds[parts[0]], tests[parts[0]] = float(parts[1]), int(parts[2])
    return seconds, tests, total


def tallies(folder):
    """The vectors gate's bit-identical reading from VectorAssert's tally files: ([the lines to print, the wheel's
    files, the harness's, QLNet's and all], whether it's a red, {file: (bit-identical, real outputs)}, the files whose
    instances disagree)."""
    rows = {}
    if not os.path.isdir(folder):
        return [f"no tallies in {folder}: G2 didn't write them"], True, {}, []
    for name in os.listdir(folder):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            for line in f.read().splitlines():
                path, bit, real = line.split("\t")
                if path != "inline":
                    rows.setdefault(path, set()).add((int(bit), int(real)))
    clashes = sorted(p for p, v in rows.items() if len(v) > 1)
    single = {p: next(iter(v)) for p, v in rows.items() if len(v) == 1}

    def line(what, files):
        whole = sum(1 for bit, real in files.values() if bit == real)
        return (f"bit-identical, {what}: {whole}/{len(files)} files whole; {sum(b for b, _ in files.values())}/"
                f"{sum(r for _, r in files.values())} real outputs")
    lines = [line("the wheel's files", {p: v for p, v in single.items() if not p.startswith(("cxx/", "qlnet/"))}),
             line("the harness's (cxx/)", {p: v for p, v in single.items() if p.startswith("cxx/")}),
             line("QLNet's (qlnet/)", {p: v for p, v in single.items() if p.startswith("qlnet/")}),
             line("every file", single)]
    if clashes:
        lines.append(f"RED: {len(clashes)} files whose instances disagree, the first {clashes[0]}")
    return lines, bool(clashes), single, clashes


# The covered runs of G7.

def shards_of(classes, seconds, n):
    """The classes split over n shards by G2's times, longest first, each to the least loaded (a class with no time
    weighing 0.1 s, so with none the split goes by name): [(classes, G2's seconds)], empty shards dropped."""
    loads, out = [0.0] * n, [[] for _ in range(n)]
    for name in sorted(classes, key=lambda c: (-seconds.get(c, 0.1), c)):
        k = loads.index(min(loads))
        out[k].append(name)
        loads[k] += seconds.get(name, 0.1)
    return [(sorted(s), load) for s, load in zip(out, loads) if s]


def covered_run(name, folder, classes, seconds, shards, load, pid):
    """A covered run: {name, folder, classes, shards: [(classes, G2's seconds, results folder, command)], green: the
    exits that pass}. Its shards: one per full load seconds of the classes' G2 time when load is given, else every
    shard, more where a command would pass COMMAND_MAX. With no class, a covered run matching no test."""
    run = {"name": name, "folder": folder, "classes": sorted(classes)}
    if not classes:
        command = (TEST + ["--filter-class", NO_CLASS] + COVERAGE
                   + ["--results-directory", folder, "--ignore-exit-code", "8", "--exit-on-process-exit", str(pid)])
        return dict(run, shards=[([], 0.0, folder, command)], green=(0, 8))
    n = shards if load is None else min(shards, max(1, int(sum(seconds.get(c, 0.1) for c in classes) // load)))
    n = max(1, min(n, len(classes)))
    while True:
        parts = shards_of(classes, seconds, n)
        out = []
        for k, (names, weight) in enumerate(parts):
            results = folder if len(parts) == 1 else os.path.join(folder + "-shards", str(k))
            out.append((names, weight, results, TEST + [x for c in names for x in ("--filter-class", c)]
                        + ["--max-threads", "1"] + COVERAGE + ["--results-directory", results,
                                                               "--exit-on-process-exit", str(pid)]))
        if n >= len(classes) or all(len(subprocess.list2cmdline(c)) <= COMMAND_MAX for *_, c in out):
            return dict(run, shards=out, green=(0,))
        n += 1


def g7_plan(g7, times, root, shards, pid):
    """The covered runs of G7 from its choice and the times the last G2 wrote, or with none, the lists whole and split
    by name: (run A, run A' or None, the subset or None, the rest or None, [notes])."""
    seconds = times[0] if times else {}
    notes = []
    if times is None:
        notes.append(f"G7: no G2 times in {TIMES}, which G2 writes: the lists whole, split by name")
        universe = every_test_class(root)
    else:
        universe = set(seconds)

    def tagged(oracle):
        return sorted(c for c in universe if c.startswith(TAGGED[oracle]))

    def kept(classes, what):
        """The classes G2 ran a test of, each with the classes nested in it (Outer+Inner in G2's names), which the
        file's top-level declarations don't name."""
        out = [c for c in classes if c in universe] if times else list(classes)
        if times:
            out += [n for n in universe if "+" in n and n.split("+", 1)[0] in set(classes)]
        dropped = sorted(c for c in set(classes) - set(out) if not any(n.startswith(c + "+") for n in out))
        if dropped:
            notes.append(f"G7: {what}: {len(dropped)} classes G2 ran no test of left out: {', '.join(dropped)}")
        # Each class once: a nested class named beside its chosen outer class is in both lists.
        return sorted(set(out))
    a = tagged("QuantLib") if g7["g7_all"] else kept(g7["a"], "run A")
    if g7["g7_all"] or (g7["qlnet"] and not g7["aprime"]):
        aprime = tagged("QLNet")
    else:
        aprime = kept(g7["aprime"], "run A'")
    held = set(a) | set(aprime)
    rest = sorted(universe - held)
    folders = folders_of(root)
    run_a = covered_run("run A", folders["coverage"], a, seconds, shards, SHARD_LOAD, pid)
    run_aprime = covered_run("run A'", folders["coverage-qlnet"], aprime, seconds, shards, SHARD_LOAD, pid) \
        if aprime else None
    subset = the_rest = None
    if g7["members"]:
        chosen = rest if g7["subset"] == "whole" else [c for c in kept(g7["subset"], "the subset") if c not in held]
        subset = covered_run("the subset", folders["coverage-rest"], chosen, seconds, shards, None, pid)
        the_rest = covered_run("the rest", folders["coverage-rest"], rest, seconds, shards, None, pid)
    return run_a, run_aprime, subset, the_rest, notes


def shown(command):
    """A command as printed, a long class list cut to its first and last classes."""
    words, out, k = [f'"{c}"' if " " in c else c for c in command], [], 0
    while k < len(words):
        if words[k] == "--filter-class":
            j = k
            while j < len(words) and words[j] == "--filter-class":
                j += 2
            names = words[k + 1:j:2]
            out += (["--filter-class", names[0], "...", f"({len(names)} classes)", "--filter-class", names[-1]]
                    if len(names) > 6 else words[k:j])
            k = j
        else:
            out.append(words[k])
            k += 1
    return " ".join(out)


def count_check(runs, total):
    """A, A' and the rest against G2's total, [(name, tests)]: (the line, whether it's a red)."""
    added = sum(n for _, n in runs if n is not None)
    red = total is None or any(n is None for _, n in runs) or added != total
    return ("count check: " + " + ".join(f"{name} {n}" for name, n in runs) + f" = {added} of G2's {total}"
            + ("; RED: the runs don't add up to the suite, so the members report doesn't read it whole" if red
               else "")), red


def members_of(text):
    """The members report's count from check-coverage.py's output, or None when it can't be read."""
    m = re.search(r"^members no test reaches: (\d+)", text, re.M)
    return int(m.group(1)) if m else None


def stem(label):
    """A step's log name from its label, run A's and run A''s apart."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", label.replace("'", " prime")).strip("-")


def run_logged(gate, label, command, env, root, logs, green=(0,), whole=False):
    """Runs one step, its whole output into TestResults/gates-logs/<gate>-<step>.log: (whether it reds, the output).
    Prints its exit and last lines, or every line not a list's with whole, and the log's path when it reds."""
    log = os.path.join(logs, f"{gate}-{stem(label)}.log")
    with open(log, "w", encoding="utf-8") as f:
        f.write(shown(command) + "\n\n")
        f.flush()
        try:
            code = wait(start(command, root, env, f))
        except OSError as e:
            # A command that can't start (Windows' WinError 206 for one past its length among them) is the step's
            # red, and the rest go on.
            f.write(f"didn't start: {e}\n")
            print(f"{gate} {label}: didn't start: {e}")
            return True, ""
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read().split("\n\n", 1)[-1]
    lines = [ln for ln in text.splitlines() if ln.strip()]
    lines = [ln for ln in lines if not ln.startswith("    ")] if whole else lines[-3:]
    red = code not in green
    print(f"{gate} {label}: exit {code}" + "".join(f"\n    {ln.strip()}" for ln in lines)
          + (f"\n    the whole output: {log}" if red else ""))
    return red, text


def execute_run(run, root, logs, shards, tools):
    """Runs a covered run's shards, shards of them at a time, each output in its log, then merges their reports:
    (whether it reds, the tests it ran or None). tools: whether dotnet tool restore ran, a one-item list."""
    started = time.perf_counter()
    for path in (run["folder"], run["folder"] + "-shards"):
        shutil.rmtree(path, ignore_errors=True)
    label = stem(run["name"])
    queue, running, done = list(enumerate(run["shards"])), {}, {}
    while queue or running:
        while queue and len(running) < shards:
            k, (_, _, _, command) = queue.pop(0)
            log = os.path.join(logs, f"G7-{label}-{k}.log")
            f = open(log, "w", encoding="utf-8")
            f.write(shown(command) + "\n\n")
            f.flush()
            try:
                running[k] = (start(command, root, {}, f), f, log)
            except OSError as e:
                f.write(f"didn't start: {e}\n")
                f.close()
                done[k] = (None, log, time.perf_counter() - started)
        for k, (process, f, log) in list(running.items()):
            if process.poll() is not None:
                finished(process)
                f.close()
                done[k] = (process.returncode, log, time.perf_counter() - started)
                del running[k]
        time.sleep(0.5)
    red, missing, total, failed, reports, lines, listed = False, False, 0, 0, [], [], []
    for k, (names, weight, results, _) in enumerate(run["shards"]):
        code, log, ended = done[k]
        with open(log, encoding="utf-8", errors="replace") as f:
            text = f.read()
        tests = re.findall(r"^\s*total:\s*(\d+)", text, re.M)
        failures = re.findall(r"^\s*failed:\s*(\d+)", text, re.M)
        found = sorted(os.path.join(dp, fn) for dp, _, fns in os.walk(results) for fn in fns
                       if fn.endswith(".cobertura.xml"))
        shard_red = code not in run["green"] or len(found) != 1 or not tests
        red |= shard_red
        missing |= len(found) != 1
        total = None if total is None or not tests else total + int(tests[-1])
        failed += int(failures[-1]) if failures else 0
        reports += found
        lines.append(f"shard {k}: {len(names)} classes, G2's {weight:.0f} s, exit {code}, tests "
                     f"{tests[-1] if tests else '?'}, failed {failures[-1] if failures else '?'}, "
                     f"reports {len(found)}, done at {ended:.0f} s" + (f"; RED: {log}" if shard_red else ""))
        listed.append(lines[-1])
        listed += [f"    {name}" for name in names]
    # The reports merge whenever each shard left its own, a failed test's shard too, so the check reads the run.
    if len(run["shards"]) > 1 and not missing:
        if not tools[0]:
            restore_red, _ = run_logged("G7", "dotnet tool restore", ["dotnet", "tool", "restore"], {}, root, logs)
            tools[0] = not restore_red
            red |= restore_red
        if tools[0]:
            merged = os.path.join(run["folder"], "coverage.cobertura.xml")
            os.makedirs(run["folder"], exist_ok=True)
            command = ["dotnet", "tool", "run", "dotnet-coverage", "merge", "--nologo", "-f", "cobertura", "-o", merged]
            merge_red, _ = run_logged("G7", f"{run['name']} merge", command + reports, {}, root, logs)
            red |= merge_red or not os.path.isfile(merged)
    minutes = (time.perf_counter() - started) / 60
    with open(os.path.join(logs, f"G7-{label}.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(listed + [f"  total: {total}", f"  failed: {failed}",
                                   f"shards {len(run['shards'])}, {len(run['classes'])} classes, "
                                   f"{minutes * 60:.0f} s; reports {len(reports)}"]) + "\n")
    what = (f"{len(run['shards'])} shard{'s' if len(run['shards']) != 1 else ''}, {len(run['classes'])} classes"
            if run["classes"] else "no class, a covered run matching no test")
    print(f"G7 {run['name']}: {what}, tests {total}, failed {failed}: {'RED' if red else 'green'} in {minutes:.1f} min"
          + "".join(f"\n    {ln}" for ln in lines if "RED" in ln))
    return red, total


def check_command(g7, folders, aprime, rest):
    command = [sys.executable, "-I", "tools/check-coverage.py", folders["coverage"]]
    if aprime:
        command += ["--qlnet", folders["coverage-qlnet"]]
    if rest:
        command += ["--all", folders["coverage-rest"], "--since", g7["members"]]
    return command + ["--base", g7["base"]]


def run_g7(g7, args, root, logs, dry_run, pid=None):
    """The covered runs of G7, the members report and the check, each step's minutes printed: whether G7 reds."""
    pid = os.getpid() if pid is None else pid
    times = read_times(root)
    if times is None and not dry_run:
        print(f"G7: RED: no G2 times in {TIMES}, which G2 writes: run G2 first (--gates G2,G7)")
        return True
    run_a, run_aprime, subset, the_rest, notes = g7_plan(g7, times, root, args["shards"], pid)
    for note in notes:
        print(note)
    folders = folders_of(root)
    check = check_command(g7, folders, run_aprime is not None, False)
    check_all = check_command(g7, folders, run_aprime is not None, True)
    if dry_run:
        for run in (run_a, run_aprime, subset):
            if run is None:
                continue
            print(f"G7 {run['name']}: {len(run['shards'])} shard{'s' if len(run['shards']) != 1 else ''}, "
                  f"{len(run['classes'])} classes")
            for k, (names, weight, _, command) in enumerate(run["shards"]):
                print(f"G7 {run['name']} shard {k} ({len(names)} classes, G2's {weight:.0f} s): {shown(command)}")
            if len(run["shards"]) > 1:
                print(f"G7 {run['name']} merge: dotnet tool run dotnet-coverage merge --nologo -f cobertura -o "
                      f"{os.path.join(run['folder'], 'coverage.cobertura.xml')} <the shards' reports>")
        print(f"G7 check-coverage: {shown(check_all if g7['members'] else check)}")
        if g7["members"] and g7["subset"] != "whole":
            print(f"G7 then, when the subset's report lists members and --full-rest is given, or can't be read, the "
                  f"rest: {len(the_rest['shards'])} shards, {len(the_rest['classes'])} classes, the count check and "
                  "check-coverage again")
        return False
    red, tools, counts = False, [False], []
    for run in (run_a, run_aprime):
        if run is not None:
            run_red, tests = execute_run(run, root, logs, args["shards"], tools)
            red |= run_red
            counts.append((run["name"], tests))
    if not g7["members"]:
        started = time.perf_counter()
        check_red, _ = run_logged("G7", "check-coverage", check, {}, root, logs, whole=True)
        print(f"G7 check-coverage: {(time.perf_counter() - started) / 60:.1f} min")
        return red or check_red
    subset_red, tests = execute_run(subset, root, logs, args["shards"], tools)
    red |= subset_red
    if g7["subset"] == "whole":
        line, count_red = count_check(counts + [("the rest", tests)], times[2])
        print(f"G7 {line}")
        started = time.perf_counter()
        check_red, _ = run_logged("G7", "check-coverage", check_all, {}, root, logs, whole=True)
        print(f"G7 check-coverage: {(time.perf_counter() - started) / 60:.1f} min")
        return red or count_red or check_red
    started = time.perf_counter()
    check_red, text = run_logged("G7", "check-coverage, the subset", check_all, {}, root, logs, whole=True)
    print(f"G7 check-coverage, the subset: {(time.perf_counter() - started) / 60:.1f} min")
    members = members_of(text)
    if members == 0:
        print("G7 the subset's members report reads 0, so the suite's is 0; the rest isn't run")
        return red or check_red
    if members is not None and not args["full_rest"]:
        print(f"G7 the subset's report lists {members} members, an upper bound for the suite's: close them and rerun, "
              "or rerun with --full-rest to confirm them on the whole suite; the rest isn't run")
        return red or check_red
    print("G7 the rest follows: " + ("--full-rest" if members is not None else "the subset's report can't be read"))
    rest_red, tests = execute_run(the_rest, root, logs, args["shards"], tools)
    line, count_red = count_check(counts + [("the rest", tests)], times[2])
    print(f"G7 {line}")
    started = time.perf_counter()
    check_red, _ = run_logged("G7", "check-coverage", check_all, {}, root, logs, whole=True)
    print(f"G7 check-coverage: {(time.perf_counter() - started) / 60:.1f} min")
    return red or rest_red or count_red or check_red


def run_steps(steps, g7, args, root):
    """Runs the steps gate by gate, then the runs of G7; returns the gates that red."""
    reds, only, dry_run = set(), args["gates"], args["dry_run"]
    logs = os.path.join(root, "TestResults", "gates-logs")
    if not dry_run:
        shutil.rmtree(logs, ignore_errors=True)
        os.makedirs(logs)
    for gate in GATES:
        mine = [s for s in steps if s[0] == gate]
        if (only and gate not in only) or (gate == "G7" and g7 is None) or (gate != "G7" and not mine):
            continue
        started = time.perf_counter()
        if gate == "G7":
            if run_g7(g7, args, root, logs, dry_run):
                reds.add(gate)
        for _, label, command, env in mine:
            if dry_run:
                print(f"{gate} {label}: " + (f"{' '.join(f'{k}={v}' for k, v in env.items())} " if env else "")
                      + shown(command))
                continue
            if command[0] == "<read the tallies>":
                lines, red, rows, clashes = tallies(command[1])
                for line in lines:
                    print(f"{gate} {line}")
                with open(os.path.join(logs, "G3-bitid.tsv"), "w", encoding="utf-8", newline="\n") as f:
                    f.writelines(f"{p}\t{b}\t{r}\n" for p, (b, r) in sorted(rows.items()))
                with open(os.path.join(logs, "G3-tallies.log"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(lines + [f"  not whole: {p} {b}/{r}" for p, (b, r) in sorted(rows.items())
                                               if b != r] + [f"  clash: {p}" for p in clashes]) + "\n")
                reds |= {gate} if red else set()
                continue
            if command[0] == "<the orphans>":
                for p in command[1:]:
                    print(f"{gate} RED: {p}: a generated file no generator in the tree writes")
                reds.add(gate)
                continue
            if label == "tests" and os.path.isdir(env["NANOQL_BITID_DIR"]):
                shutil.rmtree(env["NANOQL_BITID_DIR"])
            red, text = run_logged(gate, label, command, env, root, logs)
            if label == "tests":
                seconds, tests, total = times_of(text)
                write_times(root, seconds, tests, total)
            if red:
                reds.add(gate)
        if not dry_run:
            print(f"{gate}: {'RED' if gate in reds else 'green'} in {(time.perf_counter() - started) / 60:.1f} min")
    return reds


def default_shards():
    return max(1, min(16, (os.cpu_count() or 5) - 4))


def parse(argv):
    args = {"quantlib": None, "previous": None, "boost": None, "qlnet": None, "cxx_root": None, "gates": None,
            "generators": [], "classes": [], "g7_all": False, "members": None, "full_rest": False, "base": "HEAD",
            "incremental": False, "shards": default_shards(), "dry_run": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--quantlib", "--previous", "--boost", "--qlnet", "--cxx-root", "--gates", "--members", "--base",
                 "--shards"):
            if i + 1 >= len(argv):
                return None
            args[a[2:].replace("-", "_")] = argv[i + 1]
            i += 2
        elif a in ("--generators", "--classes"):
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                args[a[2:]].append(argv[i])
                i += 1
        elif a in ("--g7-all", "--full-rest", "--incremental", "--dry-run"):
            args[a[2:].replace("-", "_")] = True
            i += 1
        else:
            return None
    if args["gates"] is not None:
        args["gates"] = args["gates"].split(",")
        if any(g not in GATES for g in args["gates"]):
            return None
    if isinstance(args["shards"], str):
        if not args["shards"].isdigit() or int(args["shards"]) < 1:
            return None
        args["shards"] = int(args["shards"])
    # A named class goes to its oracle's run: a tagged class only.
    if any(not c.startswith(TAGGED["QuantLib"] + TAGGED["QLNet"]) for c in args["classes"]):
        return None
    if args["full_rest"] and not args["members"]:
        return None
    return args


def main(argv):
    global HELD
    # Line by line, so a log the output is redirected to shows each step as it ends.
    sys.stdout.reconfigure(errors="backslashreplace", line_buffering=True)
    if argv == ["--self-test"]:
        return self_test()
    if argv == ["--stop"]:
        lines, ok = stop(REPO)
        print("\n".join(lines))
        return 0 if ok else 1
    if argv[:1] == ["--print-generators"]:
        rest = argv[1:]
        if rest[:1] == ["--dispatch"]:
            lines, status, message = print_generators(REPO, None, True, rest[1:])
        elif len(rest) == 1 and not rest[0].startswith("--"):
            lines, status, message = print_generators(REPO, rest[0], False, [])
        else:
            print(__doc__)
            return 2
        # $GITHUB_OUTPUT's lines end in LF on every system; the line for the log goes to stderr.
        sys.stdout.reconfigure(newline="\n")
        for line in lines:
            print(line)
        print(message, file=sys.stderr)
        return status
    args = parse(argv)
    if args is None or (args["quantlib"] is None and not args["dry_run"]):
        print(__doc__)
        return 2
    if not args["dry_run"]:
        lock = Lock(REPO)
        if not lock.acquire():
            pids = lock.pids()
            print(f"gates: the run {pids[0] if pids else '?'} holds {LOCK}; --stop ends it")
            return 2
        HELD = lock
    try:
        steps, notes, g7 = plan(args)
        for note in notes:
            print(note)
        reds = run_steps(steps, g7, args, REPO)
    except KeyboardInterrupt:
        ended = sorted(LIVE)
        for pid in ended:
            kill_tree(pid)
        print(f"gates: stopped by Ctrl+C; {len(ended)} running processes ended")
        return 130
    finally:
        if HELD is not None:
            HELD.release()
            HELD = None
    if not args["dry_run"]:
        print("gates: " + (f"RED: {', '.join(g for g in GATES if g in reds)}" if reds else "green"))
    return 1 if reds else 0


SELF_LOG = """passed NanoQL.Tests.TestSuite.ATests.One (1m 10s 0ms)
passed NanoQL.Tests.TestSuite.BTests.One (40s 0ms)
  from the test application
passed NanoQL.Tests.TestSuite.BTests.Two(x: 1) (30s 0ms)
passed NanoQL.Tests.Vectors.CVectorTests.One (1m 20s 0ms)
passed NanoQL.Tests.Vectors.HVectorTests.One (1s 0ms)
passed NanoQL.Tests.QLNet.DTests.One (1s 0ms)
passed NanoQL.Tests.Conventions.ETests.One (50s 0ms)
failed NanoQL.Tests.Conventions.FTests.One (20s 0ms)
skipped NanoQL.Tests.Divergences.GTests.One (10ms)

Test run summary: Failed!
  total: 9
  failed: 1
"""
# The planted run --stop ends: it takes the lock and starts a child, as a gates run does, and waits.
SELF_RUN = """import importlib.util, subprocess, sys, time
spec = importlib.util.spec_from_file_location("gates", sys.argv[1])
gates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gates)
gates.HELD = gates.Lock(sys.argv[2])
assert gates.HELD.acquire()
child = gates.start([sys.executable, "-c", "import time; time.sleep(300)"], sys.argv[2], {}, subprocess.DEVNULL)
with open(sys.argv[3], "w") as f:
    f.write(str(child.pid))
time.sleep(300)
"""
# A planted dotnet test for the members report's flows: each class's tests from planted-tests.tsv in the folder it runs
# in, one fewer for the class planted-drop.txt names, and a report unless a class planted-noreport.txt names runs.
SELF_FLOW_TEST = """import os, sys
args = sys.argv[1:]
tests = dict(line.split("\\t") for line in open("planted-tests.tsv", encoding="utf-8").read().splitlines())
names = [args[i + 1] for i, a in enumerate(args) if a == "--filter-class"]
read = lambda name: open(name, encoding="utf-8").read().strip() if os.path.isfile(name) else ""
results = args[args.index("--results-directory") + 1]
os.makedirs(results, exist_ok=True)
if read("planted-noreport.txt") not in names:
    with open(os.path.join(results, "coverage.cobertura.xml"), "w", encoding="utf-8") as f:
        f.write("<coverage/>")
n = sum(int(tests.get(c, 0)) for c in names) - (1 if read("planted-drop.txt") in names else 0)
print("Test run summary:")
print(f"  total: {n}")
print("  failed: 0")
sys.exit(8 if n == 0 and "--ignore-exit-code" not in args else 0)
"""
# A planted check-coverage.py: it records its arguments and prints the members count planted-members.txt holds, or no
# count when the file is empty.
SELF_FLOW_CHECK = """import sys
with open("planted-checks.txt", "a", encoding="utf-8") as f:
    f.write(" ".join(sys.argv[1:]) + "\\n")
members = open("planted-members.txt", encoding="utf-8").read().strip()
print("every ported file: types 1/1")
if members:
    print(f"members no test reaches: {members}")
"""
SELF_REPORT = """<?xml version="1.0" encoding="utf-8"?>
<coverage line-rate="0.5" branch-rate="1" complexity="1" version="1.9" timestamp="0" lines-covered="1" lines-valid="2"
 branches-covered="0" branches-valid="0">
  <sources><source>{root}</source></sources>
  <packages>
    <package line-rate="0.5" branch-rate="1" complexity="1" name="NanoQL">
      <classes>
        <class line-rate="0.5" branch-rate="1" complexity="1" name="NanoQL.Foo" filename="Foo.cs">
          <methods>
            <method line-rate="0.5" branch-rate="1" complexity="1" name="Bar" signature="()">
              <lines><line number="3" hits="{three}" branch="False" />
                <line number="4" hits="{four}" branch="False" /></lines>
            </method>
          </methods>
          <lines><line number="3" hits="{three}" branch="False" />
            <line number="4" hits="{four}" branch="False" /></lines>
        </class>
      </classes>
    </package>
  </packages>
</coverage>
"""


def self_test():
    """The choice of the generators to rerun and the test classes to cover, by --dry-run over a planted change each,
    in a temporary repository whose base is its index's tree: each plant gives its expected commands; the generators
    G5 chooses for a generated file, by the dry run and by --print-generators, a dispatch's lines too; the covered
    runs of G7, their shards and the members report's subset from planted G2 times; then the steps' run, the count
    check, the tallies' reading, the lock and --stop, and the merge of two reports where the tool is restored."""
    files = {
        "tools/vectors/vectors.py": "# shared helper\n",
        "tools/vectors/requirements.txt": "QuantLib==1.44\n",
        "tools/vectors/cxx.py": "# the harness's client\n",
        "tools/vectors/qlnet/Program.cs": "// QLNet's vector program\n",
        "tools/vectors/gen/time/date.py": "# a wheel generator\n",
        "tools/vectors/gen/cxx/time/date.py": "# a harness generator\n",
        "tools/cxx/src/time/date.cpp": "// the harness\n",
        "src/NanoQL/Time/Foo.cs": "// Upstream: ql/time/foo.hpp @ v1.44\n\nnamespace NanoQL;\n\npublic sealed class "
                                  "Foo\n{\n}\n",
        "src/NanoQL.Extensions/Bar.cs": "// Upstream: src/QLNet/Bar.cs @ QLNet-v1.13.2\n\n"
                                        "namespace NanoQL.Extensions;\n\npublic sealed class Bar\n{\n}\n",
        "tests/NanoQL.Tests/TestSuite/FooTests.cs": "namespace NanoQL.Tests.TestSuite;\n\npublic class FooTests\n{\n"
                                                    "    private readonly Foo foo = new();\n}\n",
        "tests/NanoQL.Tests/Vectors/DateVectorTests.cs": "namespace NanoQL.Tests.Vectors;\n\npublic class "
                                                         "DateVectorTests\n{\n}\n",
        # A test file's helper, no test of its own, naming Foo.
        "tests/NanoQL.Tests/Vectors/FooInputs.cs": "namespace NanoQL.Tests.Vectors;\n\npublic static class FooInputs\n"
                                                   "{\n    // Foo\n}\n",
        "tests/NanoQL.Tests/Conventions/FooConventionTests.cs": "namespace NanoQL.Tests.Conventions;\n\npublic class "
                                                                "FooConventionTests\n{\n    // Foo\n}\n",
        "tests/NanoQL.Tests/Conventions/OtherTests.cs": "namespace NanoQL.Tests.Conventions;\n\npublic class "
                                                        "OtherTests\n{\n}\n",
        "tests/NanoQL.Tests/QLNet/BarTests.cs": "namespace NanoQL.Tests.QLNet;\n\npublic class BarTests\n{\n"
                                                "    // Bar\n}\n",
        "docs/guide.md": "# A guide\n",
        "tests/vectors/time/date.json": '{"cases": []}\n',
        "tests/vectors/cxx/time/date.json": '{"cases": []}\n',
        "tools/vectors/gen/qlnet/foo.py": "# a QLNet generator\n",
        "tools/vectors/gen/qlnet/foo.toml": "# its data\n",
        "tests/vectors/qlnet/foo.json": '{"cases": []}\n',
        "tools/vectors/gen/conventions/calendars.py":
            'OUTPUT = "src/NanoQL.Extensions/Conventions/Presets/calendars.xml"\n',
        "src/NanoQL.Extensions/Conventions/Presets/calendars.xml": "<calendars/>\n",
    }
    # The planted G2 times: every test class but the helper, FooInputs.
    planted_times = {"NanoQL.Tests.TestSuite.FooTests": (70.0, 2), "NanoQL.Tests.TestSuite.FooTests+Inner": (3.0, 1),
                     "NanoQL.Tests.Vectors.DateVectorTests": (30.0, 3),
                     "NanoQL.Tests.QLNet.BarTests": (1.0, 1), "NanoQL.Tests.QLNet.BazTests": (1.0, 1),
                     "NanoQL.Tests.Conventions.FooConventionTests": (5.0, 1),
                     "NanoQL.Tests.Conventions.OtherTests": (2.0, 1)}

    def planted(tmp, what, changed, stage=False, times=False):
        """A temporary repository of the files, its base its index's tree, then the changed files written, or
        deleted where None, and staged when stage is set; with times, the planted G2 times: (its root, the base)."""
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
        for rel, text in changed.items():
            if text is None:
                os.remove(os.path.join(root, rel))
                continue
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            with open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        if stage:
            subprocess.run(["git", "-C", root, "add", "-A"], check=True)
        if times:
            write_times(root, {c: s for c, (s, _) in planted_times.items()},
                        {c: n for c, (_, n) in planted_times.items()}, sum(n for _, n in planted_times.values()))
        return root, base

    def dry(root, base, *options):
        """The dry run's plan: (the commands of G5 and G7 as text, the runs of G7 or None, the arguments)."""
        args = parse(["--quantlib", "<QuantLib>", "--cxx-root", "<cxx>", "--base", base, "--shards", "4",
                      "--dry-run", *options])
        steps, _, g7 = plan(args, root, pid=4242)
        runs = g7_plan(g7, read_times(root), root, args["shards"], 4242) if g7 else None
        commands = [command for gate, _, command, _ in steps if gate == "G5"]
        if runs:
            commands += [c for run in runs[:3] if run for *_, c in run["shards"]]
            commands.append(check_command(g7, folders_of(root), runs[1] is not None, bool(g7["members"])))
        text = "\n".join(" ".join(os.path.basename(c) if c.endswith(".py") else c for c in command)
                         for command in commands) + "\n"
        return text, runs, args

    results = []

    def expect(what, ok, detail=""):
        results.append(bool(ok))
        print(f"  {'ok' if ok else 'FAILED'}: {what}" + ("" if ok else f" ({str(detail)[:400]})"))

    foo_changed = {"src/NanoQL/Time/Foo.cs": files["src/NanoQL/Time/Foo.cs"] + "// changed\n"}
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
        ("a changed source type", foo_changed, ["--filter-class NanoQL.Tests.TestSuite.FooTests", "--base"],
         ["FooConventionTests", "DateVectorTests", "--qlnet", "BarTests"]),
        ("a QLNet port", {"src/NanoQL.Extensions/Bar.cs": files["src/NanoQL.Extensions/Bar.cs"] + "// changed\n"},
         ["--filter-class NanoQL.Tests.QLNet.BarTests", "--qlnet", f"--filter-class {NO_CLASS}"], ["FooTests"]),
    ]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for what, changed, wanted, unwanted in plants:
            root, base = planted(tmp, what, changed)
            text, _, _ = dry(root, base)
            missing = [w for w in wanted if w not in text]
            extra = [u for u in unwanted if u in text]
            expect(what, not missing and not extra, f"missing {missing}, extra {extra}; the commands: {text.strip()!r}")
    # The generators G5 chooses for a generated file, by the gates' dry run and by --print-generators: (what, the files
    # changed or deleted (None), reproduce.py's arguments (None for no run), whether the harness is built, the orphans,
    # the --print-generators lines, none when it exits 1 naming the orphans).
    vector, cxx_vector = "tests/vectors/time/date.json", "tests/vectors/cxx/time/date.json"
    g5 = [
        ("a vector file alone", {vector: '{"cases": [1]}\n'}, "time/date", False, [],
         ["run=true", "cxx=false", "qlnet=false", "args=time/date"]),
        ("a harness vector file", {cxx_vector: '{"cases": [1]}\n'}, "cxx/time/date", True, [],
         ["run=true", "cxx=true", "qlnet=false", "args=cxx/time/date"]),
        ("a QLNet vector file", {"tests/vectors/qlnet/foo.json": '{"cases": [1]}\n'}, "qlnet/foo", False, [],
         ["run=true", "cxx=false", "qlnet=true", "args=qlnet/foo"]),
        ("a presets file", {"src/NanoQL.Extensions/Conventions/Presets/calendars.xml": "<calendars a=''/>\n"},
         "conventions/calendars", False, [], ["run=true", "cxx=false", "qlnet=false", "args=conventions/calendars"]),
        ("a vector file deleted, its generator kept", {vector: None}, "time/date", False, [],
         ["run=true", "cxx=false", "qlnet=false", "args=time/date"]),
        ("a harness generator deleted with its file", {"tools/vectors/gen/cxx/time/date.py": None, cxx_vector: None},
         None, False, [], ["run=false", "cxx=false", "qlnet=false", "args="]),
        # A wheel generator's deletion reruns the harness's generators, as any change to a wheel generator does.
        ("a wheel generator deleted with its file", {"tools/vectors/gen/time/date.py": None, vector: None}, "cxx/",
         True, [], ["run=true", "cxx=true", "qlnet=false", "args=cxx/"]),
        ("a harness generator deleted, its file left", {"tools/vectors/gen/cxx/time/date.py": None}, None, False,
         [cxx_vector], None),
        ("a conventions generator deleted, its presets left", {"tools/vectors/gen/conventions/calendars.py": None},
         "cxx/", True, ["src/NanoQL.Extensions/Conventions/Presets/calendars.xml"], None),
        # A data file reruns its folder only while the folder holds a generator.
        ("a QLNet generator deleted with its file and its data", {"tools/vectors/gen/qlnet/foo.py": None,
                                                                "tests/vectors/qlnet/foo.json": None,
                                                                "tools/vectors/gen/qlnet/foo.toml": None},
         None, False, [], ["run=false", "cxx=false", "qlnet=false", "args="]),
        # A rename staged, which git would list by its new path alone: the old path reads as deleted.
        ("a generator renamed, its old file left", {"tools/vectors/gen/time/date.py": None,
                                                   "tools/vectors/gen/time/day.py": "# a wheel generator\n",
                                                   "tests/vectors/time/day.json": '{"cases": []}\n'},
         "cxx/ time/day", True, [vector], None, True),
    ]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for what, changed, wanted_args, build, wanted_orphans, wanted_lines, *stage in g5:
            root, base = planted(tmp, what, changed, *stage)
            steps, _, _ = plan(parse(["--quantlib", "<QuantLib>", "--cxx-root", "<cxx>", "--base", base,
                                      "--dry-run"]), root)
            commands = {label: command for gate, label, command, _ in steps if gate == "G5"}
            got_args = (" ".join(commands["reproduce.py"][commands["reproduce.py"].index("tools/vectors/reproduce.py")
                                                          + 1:]) if "reproduce.py" in commands else None)
            got_orphans = commands.get("orphans", [None])[1:]
            lines, status, message = print_generators(root, base, False, [])
            printed = (lines == wanted_lines and status == 0 if wanted_lines is not None else
                       status == 1 and not lines and all(p in message for p in wanted_orphans))
            expect(f"G5, {what}", got_args == wanted_args and ("build.py" in commands) == build
                   and got_orphans == wanted_orphans and printed,
                   f"reproduce.py {got_args!r}, the steps {sorted(commands)}, orphans {got_orphans}; printed {lines} "
                   f"{status} {message!r}")
        for what, named, wanted_lines in (("no input", [], ["run=true", "cxx=true", "qlnet=true", "args="]),
                                          ("two generators", ["time/date", "cxx/time/date"],
                                           ["run=true", "cxx=true", "qlnet=false", "args=cxx/time/date time/date"])):
            lines, status, _ = print_generators(root, None, True, named)
            expect(f"G5, a dispatch with {what}", lines == wanted_lines and status == 0, lines)
    # The shards of G7 from a planted log of G2: its times per class, run A one shard per full minute of its classes'
    # time, the rest every shard.
    seconds, tests, total = times_of(SELF_LOG)
    expect("G7, G2's times per class from its detailed output",
           (seconds, tests, total) == ({"NanoQL.Tests.TestSuite.ATests": 70.0, "NanoQL.Tests.TestSuite.BTests": 70.0,
                                        "NanoQL.Tests.Vectors.CVectorTests": 80.0,
                                        "NanoQL.Tests.Vectors.HVectorTests": 1.0, "NanoQL.Tests.QLNet.DTests": 1.0,
                                        "NanoQL.Tests.Conventions.ETests": 50.0,
                                        "NanoQL.Tests.Conventions.FTests": 20.0,
                                        "NanoQL.Tests.Divergences.GTests": 0.01},
                                       {"NanoQL.Tests.TestSuite.ATests": 1, "NanoQL.Tests.TestSuite.BTests": 2,
                                        "NanoQL.Tests.Vectors.CVectorTests": 1, "NanoQL.Tests.Vectors.HVectorTests": 1,
                                        "NanoQL.Tests.QLNet.DTests": 1,
                                        "NanoQL.Tests.Conventions.ETests": 1, "NanoQL.Tests.Conventions.FTests": 1,
                                        "NanoQL.Tests.Divergences.GTests": 1}, 9), (seconds, tests, total))
    run = covered_run("run A", "A", ["NanoQL.Tests.TestSuite.ATests", "NanoQL.Tests.TestSuite.BTests",
                                     "NanoQL.Tests.Vectors.CVectorTests", "NanoQL.Tests.Vectors.HVectorTests"],
                      seconds, 4, SHARD_LOAD, 1)
    expect("G7, run A's shards: one per full minute of its classes' G2 time, longest first to the least loaded",
           [s[0] for s in run["shards"]] == [["NanoQL.Tests.Vectors.CVectorTests"],
                                             ["NanoQL.Tests.TestSuite.ATests", "NanoQL.Tests.Vectors.HVectorTests"],
                                             ["NanoQL.Tests.TestSuite.BTests"]], [s[:2] for s in run["shards"]])
    run = covered_run("the rest", "R", ["NanoQL.Tests.Conventions.ETests", "NanoQL.Tests.Conventions.FTests",
                                        "NanoQL.Tests.Divergences.GTests"], seconds, 4, None, 1)
    expect("G7, the rest's shards: every shard, as many as its classes",
           [s[0] for s in run["shards"]] == [["NanoQL.Tests.Conventions.ETests"], ["NanoQL.Tests.Conventions.FTests"],
                                             ["NanoQL.Tests.Divergences.GTests"]]
           and [s[2] for s in run["shards"]] == [os.path.join("R-shards", str(k)) for k in range(3)],
           [s[:3] for s in run["shards"]])
    # A long class list: with the bound lowered, more, smaller shards, each command under it.
    global COMMAND_MAX
    bound = COMMAND_MAX
    names = [f"NanoQL.Tests.Vectors.C{k:02}VectorTests" for k in range(30)]
    COMMAND_MAX = len(subprocess.list2cmdline(covered_run("x", "F", names[:1], {}, 1, None, 1)["shards"][0][3])) + 200
    try:
        run = covered_run("the rest", "F", names, {}, 2, None, 1)
    finally:
        COMMAND_MAX, lowered = bound, COMMAND_MAX
    lengths = [len(subprocess.list2cmdline(s[3])) for s in run["shards"]]
    expect("G7, a long class list over more shards, each command under the bound",
           len(run["shards"]) > 2 and max(lengths) <= lowered
           and sorted(c for s in run["shards"] for c in s[0]) == names,
           (len(run["shards"]), lengths, lowered))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # The subset: the test files changed since the base and those naming a changed type, every folder's, less
        # run A's; the helper G2 ran no test of left out of every list.
        root, base = planted(tmp, "subset", dict(foo_changed, **{
            "tests/NanoQL.Tests/Conventions/OtherTests.cs": files["tests/NanoQL.Tests/Conventions/OtherTests.cs"]
            + "// changed\n"}), times=True)
        _, runs, _ = dry(root, base, "--members", base)
        expect("G7, the subset: a changed Conventions/ test and a test naming a changed type, run A's classes out, "
               "a class nested in a chosen one with it",
               runs[0]["classes"] == ["NanoQL.Tests.TestSuite.FooTests", "NanoQL.Tests.TestSuite.FooTests+Inner"]
               and runs[2]["classes"] == ["NanoQL.Tests.Conventions.FooConventionTests",
                                          "NanoQL.Tests.Conventions.OtherTests"],
               (runs[0]["classes"], runs[2]["classes"]))
        expect("G7, a class G2 ran no test of left out of every list",
               not any("FooInputs" in c for run in runs[:4] if run for c in run["classes"]),
               [run["classes"] for run in runs[:4] if run])
        # A nested class named by --classes beside its outer class, which the change chooses: run once.
        _, runs, _ = dry(root, base, "--classes", "NanoQL.Tests.TestSuite.FooTests+Inner")
        expect("G7, a nested class named beside its chosen outer class listed once",
               runs[0]["classes"] == ["NanoQL.Tests.TestSuite.FooTests", "NanoQL.Tests.TestSuite.FooTests+Inner"],
               runs[0]["classes"])
        # The whole library's report: every tagged class in run A, every QLNet class in run A' with --qlnet, the
        # subset the whole rest.
        # A QLNet class chosen too, which --g7-all widens to every QLNet class.
        text, runs, _ = dry(root, base, "--g7-all", "--members", EMPTY_TREE, "--classes",
                            "NanoQL.Tests.QLNet.BarTests")
        expect("G7, --g7-all with the empty tree: run A every tagged class, run A' every QLNet one, the subset the "
               "rest",
               runs[0]["classes"] == ["NanoQL.Tests.TestSuite.FooTests", "NanoQL.Tests.TestSuite.FooTests+Inner",
                                      "NanoQL.Tests.Vectors.DateVectorTests"]
               and runs[1]["classes"] == ["NanoQL.Tests.QLNet.BarTests", "NanoQL.Tests.QLNet.BazTests"]
               and runs[2]["classes"] == runs[3]["classes"] == ["NanoQL.Tests.Conventions.FooConventionTests",
                                                                "NanoQL.Tests.Conventions.OtherTests"]
               and "--qlnet" in text and f"--since {EMPTY_TREE}" in text,
               ([r["classes"] for r in runs[:4] if r], text))
        # A named QLNet class goes to run A', with --qlnet.
        text, runs, _ = dry(root, base, "--classes", "NanoQL.Tests.QLNet.BarTests")
        expect("G7, a --classes class under QLNet/ in run A'",
               runs[1] is not None and runs[1]["classes"] == ["NanoQL.Tests.QLNet.BarTests"] and "--qlnet" in text
               and "BarTests" not in " ".join(runs[0]["classes"]), text)
        # No class: a changed type no tagged test names, and --members on a docs change.
        root, base = planted(tmp, "no class", {"src/NanoQL.Extensions/Baz.cs": "namespace NanoQL.Extensions;\n\n"
                                               "public sealed class Baz\n{\n}\n"}, times=True)
        _, runs, _ = dry(root, base)
        command = runs[0]["shards"][0][3] if runs else []
        expect("G7, a changed type no test names: run A on no class, exit 8 passing",
               runs is not None and not runs[0]["classes"] and runs[0]["green"] == (0, 8)
               and command[command.index("--filter-class") + 1] == NO_CLASS and "--ignore-exit-code" in command,
               runs and runs[0])
        root, base = planted(tmp, "docs", {"docs/guide.md": "# A guide, changed\n"}, times=True)
        _, runs, _ = dry(root, base, "--members", base)
        expect("G7, --members on a docs change: run A and the subset on no class",
               runs is not None and not runs[0]["classes"] and not runs[2]["classes"]
               and runs[2]["green"] == (0, 8), runs and [r["classes"] for r in runs[:4] if r])
        _, runs, _ = dry(root, base)
        expect("G7, a docs change alone: n/a", runs is None, runs)
        # Every dotnet test carries the stop option, with the script's id.
        root, base = planted(tmp, "every test", foo_changed, times=True)
        args = parse(["--quantlib", "<QuantLib>", "--base", base, "--members", EMPTY_TREE, "--g7-all", "--dry-run"])
        steps, _, g7 = plan(args, root, pid=4242)
        runs = g7_plan(g7, read_times(root), root, 4, 4242)
        tests = [c for _, _, c, _ in steps if c[:2] == ["dotnet", "test"]] + [
            s[3] for run in runs[:4] if run for s in run["shards"]]
        expect("G7, --exit-on-process-exit and the script's id on every dotnet test",
               len(tests) > 4 and all(c[c.index("--exit-on-process-exit") + 1] == "4242" for c in tests
                                      if "--exit-on-process-exit" in c) and
               all("--exit-on-process-exit" in c for c in tests), [shown(c) for c in tests])
        # With no G2 times: the dry run's lists whole, split by name, with its note; a real run refuses.
        root, base = planted(tmp, "no times", foo_changed)
        args = parse(["--quantlib", "<QuantLib>", "--base", base, "--g7-all", "--dry-run"])
        _, _, g7 = plan(args, root)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            run_g7(g7, args, root, tmp, True, pid=4242)
        text = printed.getvalue()
        expect("G7, no G2 times: the dry run's lists whole, split by name, with its note",
               "no G2 times in TestResults/gates-times.tsv" in text and "FooInputs" in text, text)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            red = run_g7(g7, dict(args, dry_run=False), root, tmp, False, pid=4242)
        expect("G7, no G2 times: a real run refuses, naming the file G2 writes",
               red and "no G2 times in TestResults/gates-times.tsv, which G2 writes: run G2 first" in printed.getvalue()
               and "G7 run A:" not in printed.getvalue(),
               printed.getvalue())
    # A step that can't start reds its gate and the next runs; each step's whole output is in its log, and a red
    # step's tail gives the log's path.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            reds = run_steps([("G1", "build", [os.path.join(tmp, "no-such-program")], {}),
                              ("G3", "count.py", [sys.executable, "-c", "print('ran')"], {}),
                              ("G4", "reuse lint", [sys.executable, "-c", "print('first red'); raise SystemExit(3)"],
                               {})], None, dict(parse([]), dry_run=False), tmp)
        logged = {}
        for name in ("G3-count.py.log", "G4-reuse-lint.log"):
            log = os.path.join(tmp, "TestResults", "gates-logs", name)
            with open(log, encoding="utf-8") if os.path.isfile(log) else io.StringIO() as f:
                logged[name] = f.read()
        text = printed.getvalue()
        expect("a step that can't start reds its gate, the next runs, each output logged, a red one's log named",
               reds == {"G1", "G4"} and "G1 build: didn't start" in text and "ran" in logged["G3-count.py.log"]
               and "first red" in logged["G4-reuse-lint.log"] and text.count("the whole output: ") == 1,
               f"reds {sorted(reds)}; printed {text!r}")
        # By the step's exit: 8 passes the no-class run alone, and 1 reds both.
        logs = os.path.join(tmp, "TestResults", "gates-logs")
        outcomes = {}
        with contextlib.redirect_stdout(io.StringIO()):
            for code in (8, 1):
                for green in ((0, 8), (0,)):
                    outcomes[(code, green)] = run_logged("G7", "planted", [sys.executable, "-c",
                                                                           f"raise SystemExit({code})"], {}, tmp, logs,
                                                         green)[0]
        expect("G7, by the step's exit: 8 green as the no-class run and red as any other, 1 red as both",
               outcomes == {(8, (0, 8)): False, (8, (0,)): True, (1, (0, 8)): True, (1, (0,)): True}, outcomes)
        # The telemetry variable, set for every command whatever the caller's environment holds.
        kept = os.environ.pop("DOTNET_CLI_TELEMETRY_OPTOUT", None)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                _, text = run_logged("G7", "telemetry", [sys.executable, "-c", "import os; print('optout=' + "
                                                         "os.environ.get('DOTNET_CLI_TELEMETRY_OPTOUT', ''))"], {}, tmp,
                                     logs)
        finally:
            if kept is not None:
                os.environ["DOTNET_CLI_TELEMETRY_OPTOUT"] = kept
        expect("DOTNET_CLI_TELEMETRY_OPTOUT=1 for every command", "optout=1" in text, text)
    # The count check: A, A' and the rest against G2's total.
    expect("G7, the count check, totals adding up",
           count_check([("run A", 3), ("run A'", 1), ("the rest", 4)], 8) == (
               "count check: run A 3 + run A' 1 + the rest 4 = 8 of G2's 8", False))
    line, red = count_check([("run A", 3), ("run A'", 1), ("the rest", 3)], 8)
    expect("G7, the count check, totals short: a red", red and "RED" in line, line)
    expect("G7, the members report's count read, or not", (members_of("x\nmembers no test reaches: 3\n    a\n"),
                                                          members_of("check-coverage: 1 errors")) == (3, None))
    # The vectors gate's reading of the tallies: a file's two instances agreeing, "inline" left out, the wheel's, the
    # harness's and QLNet's files apart and in all; then two instances that disagree.
    with tempfile.TemporaryDirectory() as tmp:
        for n, row in enumerate(["a\t2\t3", "a\t2\t3", "b\t5\t5", "cxx/c\t4\t4", "qlnet/d\t1\t2", "inline\t1\t9"]):
            with open(os.path.join(tmp, f"{n}.tsv"), "w", encoding="utf-8") as f:
                f.write(row + "\n")
        lines, red, rows, _ = tallies(tmp)
        expect("the tallies: the wheel's files, the harness's, QLNet's and all, one row per file",
               lines == ["bit-identical, the wheel's files: 1/2 files whole; 7/8 real outputs",
                         "bit-identical, the harness's (cxx/): 1/1 files whole; 4/4 real outputs",
                         "bit-identical, QLNet's (qlnet/): 0/1 files whole; 1/2 real outputs",
                         "bit-identical, every file: 2/4 files whole; 12/14 real outputs"] and not red
               and rows["a"] == (2, 3), lines)
        with open(os.path.join(tmp, "9.tsv"), "w", encoding="utf-8") as f:
            f.write("b\t4\t5\n")
        lines, red, _, clashes = tallies(tmp)
        expect("the tallies, a file's instances disagreeing is a red", red and clashes == ["b"], lines)
    # The members report's flows past the subset, on run_g7 itself with the planted test command and check, one shard
    # a run (so no merge): (what, the choice for G7, --full-rest, the members count the check prints, a class one
    # test short, a class leaving no report, whether G7 reds, whether the rest runs, the checks run).
    flow_times = {"NanoQL.Tests.TestSuite.ATests": (90.0, 3), "NanoQL.Tests.TestSuite.BTests": (70.0, 2),
                  "NanoQL.Tests.QLNet.QTests": (1.0, 1), "NanoQL.Tests.Conventions.CTests": (5.0, 4),
                  "NanoQL.Tests.Conventions.DTests": (4.0, 5), "NanoQL.Tests.Divergences.ETests": (3.0, 6),
                  "NanoQL.Tests.Divergences.FTests": (2.0, 7)}
    since = {"g7_all": False, "a": ["NanoQL.Tests.TestSuite.ATests"], "aprime": [], "qlnet": False,
             "members": "<base>", "subset": ["NanoQL.Tests.Conventions.CTests", "NanoQL.Tests.Divergences.ETests"],
             "base": "HEAD"}
    whole = {"g7_all": True, "a": [], "aprime": [], "qlnet": True, "members": EMPTY_TREE, "subset": "whole",
             "base": "HEAD"}
    short, unreported = "NanoQL.Tests.Divergences.FTests", "NanoQL.Tests.Divergences.ETests"
    flows = [("a report of 0", since, False, "0", None, None, False, False, 1),
             ("a list, no --full-rest", since, False, "3", None, None, False, False, 1),
             ("a list, --full-rest", since, True, "3", None, None, False, True, 2),
             ("a report that can't be read", since, False, "", None, None, False, True, 2),
             ("the whole library's subset", whole, False, "0", None, None, False, False, 1),
             ("the whole library's subset a test short", whole, False, "0", short, None, True, False, 1),
             ("--full-rest, the rest a test short", since, True, "3", short, None, True, True, 2),
             ("a subset shard leaving no report", since, False, "0", None, unreported, True, False, 1)]
    real_test, real_check = TEST, check_command
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name, text in (("test.py", SELF_FLOW_TEST), ("check.py", SELF_FLOW_CHECK)):
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                f.write(text)
        globals()["TEST"] = [sys.executable, os.path.join(tmp, "test.py")]
        globals()["check_command"] = lambda *a: [sys.executable, os.path.join(tmp, "check.py")] + real_check(*a)[3:]
        try:
            for k, (what, g7, full_rest, members, drop, noreport, wanted_red, wanted_rest, wanted_checks) in \
                    enumerate(flows):
                root = os.path.join(tmp, str(k))
                logs = os.path.join(root, "TestResults", "gates-logs")
                os.makedirs(logs)
                write_times(root, {c: s for c, (s, _) in flow_times.items()},
                            {c: n for c, (_, n) in flow_times.items()}, sum(n for _, n in flow_times.values()))
                for name, text in (("planted-tests.tsv", "".join(f"{c}\t{n}\n" for c, (_, n) in flow_times.items())),
                                   ("planted-members.txt", members), ("planted-drop.txt", drop or ""),
                                   ("planted-noreport.txt", noreport or "")):
                    with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                        f.write(text)
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    red = run_g7(g7, dict(parse([]), dry_run=False, shards=1, full_rest=full_rest), root, logs, False)
                checks = len(open(os.path.join(root, "planted-checks.txt"), encoding="utf-8").read().splitlines())
                rest = os.path.isfile(os.path.join(logs, "G7-the-rest.log"))
                listed = "lists 3 members, an upper bound" in printed.getvalue()
                zero = "the subset's members report reads 0, so the suite's is 0" in printed.getvalue()
                expect(f"G7, the members report: {what}",
                       (red, rest, checks) == (wanted_red, wanted_rest, wanted_checks)
                       and listed == (members == "3" and not full_rest) and zero == (members == "0" and g7 is since),
                       (red, rest, checks, printed.getvalue()))
        finally:
            globals()["TEST"], globals()["check_command"] = real_test, real_check
    # The lock and --stop: a planted run holds the lock and has started a child; a second run is refused, and --stop
    # ends both, and a test host left after half its patience (test_hosts planted to name a process of its own).
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ready = os.path.join(tmp, "ready")
        held = subprocess.Popen([sys.executable, "-I", "-c", SELF_RUN, os.path.abspath(__file__), tmp, ready])
        child = None
        for _ in range(120):
            if os.path.isfile(ready) and open(ready).read().strip():
                child = int(open(ready).read())
                break
            time.sleep(0.25)
        second = Lock(tmp)
        refused = not second.acquire()
        second.release()
        real_hosts = test_hosts
        host = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        globals()["test_hosts"] = lambda r: [host.pid] if r == tmp and host.poll() is None else []
        try:
            lines, ok = stop(tmp, patience=6)
        finally:
            globals()["test_hosts"] = real_hosts
        try:
            held.wait(timeout=30)
        except subprocess.TimeoutExpired:
            held.kill()
        expect("the lock: a second run refused, and --stop ending the run, its child and a test host, naming them",
               child is not None and refused and ok and held.poll() is not None and not alive(child)
               and host.poll() is not None and f"{child}" in lines[-1] and f"{host.pid}" in lines[-1],
               (child, host.pid, refused, ok, lines))
        # With no run holding the lock, a test host is someone else's: named and left running.
        host = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        globals()["test_hosts"] = lambda r: [host.pid] if r == tmp and host.poll() is None else []
        try:
            lines, ok = stop(tmp, patience=5)
        finally:
            globals()["test_hosts"] = real_hosts
        running = host.poll() is None
        host.kill()
        host.wait()
        expect("--stop with no run holding the lock: nothing ended, a test host outside a gates run named and left",
               ok and lines[0].startswith("gates: no run holds") and running and f"{host.pid}" in lines[-1], lines)
    # The merge of two shards' reports by dotnet-coverage: a line either hits is hit; skipped where the tool isn't
    # restored (dotnet tool restore), as on CI's licensing job.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name, three, four in (("a", 1, 0), ("b", 0, 2)):
            with open(os.path.join(tmp, f"{name}.cobertura.xml"), "w", encoding="utf-8") as f:
                f.write(SELF_REPORT.format(root=tmp, three=three, four=four))
        merged = os.path.join(tmp, "merged.cobertura.xml")
        try:
            merge = subprocess.run(["dotnet", "tool", "run", "dotnet-coverage", "merge", "--nologo", "-f", "cobertura",
                                    "-o", merged, os.path.join(tmp, "a.cobertura.xml"),
                                    os.path.join(tmp, "b.cobertura.xml")], cwd=REPO, env=environment({}),
                                   capture_output=True, text=True)
        except OSError as e:
            merge = subprocess.CompletedProcess([], 1, "", f"no dotnet: {e}; dotnet tool restore")
        if merge.returncode != 0 and "restore" in (merge.stdout + merge.stderr).lower():
            print("  skipped: the merge of two reports, dotnet-coverage not restored (dotnet tool restore)")
        else:
            hits = dict(re.findall(r'<line number="(\d+)" hits="(\d+)"', open(merged, encoding="utf-8").read())) \
                if os.path.isfile(merged) else {}
            expect("the merge of two reports by dotnet-coverage, a line either hits hit",
                   merge.returncode == 0 and int(hits.get("3", 0)) > 0 and int(hits.get("4", 0)) > 0,
                   (merge.returncode, merge.stdout[-300:], merge.stderr[-300:], hits))
    print(f"self-test: {sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
