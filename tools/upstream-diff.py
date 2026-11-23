# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
# The code below quotes licence tags as data; REUSE reads only the two lines above.
# REUSE-IgnoreStart
"""Moving nanoql to a new QuantLib release: QuantLib's changes between two trees mapped onto nanoql's files, the files
whose QuantLib files didn't change moved to the new pin, the old pin's mentions listed, a new port's header written,
and regenerated vector files compared with the committed ones.

Usage: .venv\\Scripts\\python -I tools/upstream-diff.py map <old tree> <new tree> [--out <folder>]
           [--log <QuantLib clone> <old ref> <new ref>]
       .venv\\Scripts\\python -I tools/upstream-diff.py move <old tree> <new tree>
           (--open | --units <unit>... | --close)
       .venv\\Scripts\\python -I tools/upstream-diff.py census <old pin>
       .venv\\Scripts\\python -I tools/upstream-diff.py header <new tree> <QuantLib file>...
       .venv\\Scripts\\python -I tools/upstream-diff.py vectors <fresh folder> [--take same-values | --take <path>...]
       .venv\\Scripts\\python -I tools/upstream-diff.py --self-test

A tree is QuantLib at a release, a worktree or an export: the old tree at the pin, the new tree at the release the move
goes to (or a later commit, whose ql/version.hpp gives its version). Each nanoql file whose Upstream line names QuantLib
files falls in the first class that holds: gone (a file it names is removed), deprecated (its unit turns deprecated by
rule), code (a file it names changes its code), comments (a file it names changes a comment other than a copyright
line), header (its copyright lines change), or tag (only its pin moves).

map prints the counts: the QuantLib files added, removed and changed under ql/, test-suite/ and Examples/, each changed
.hpp or .cpp as code, comments, copyright lines or layout (indentation and blank lines), a file whose bytes differ in
line endings alone (CR LF against LF) counting as unchanged; nanoql's files by class; the units and
directories added and removed; the test cases added and removed per test file, with the nanoql test class; each
"// Moved:" line in a changed test file, re-pointable (its line's text unique in the case's body at the new tree) or
lost; the deprecation markers (QL_DEPRECATED, \\deprecated, "disappear in a future release") a ported file gains; and
the name table's entries the new tree doesn't hold. With --log, the first-parent commits between the refs, sorted by
subject, and the divergence classes citing a QuantLib pull request merged between them ("#NNNN" in a class's text,
"(#NNNN)" or "Merge pull request #NNNN" in a commit's subject). --out writes each list as a TSV file into the folder.

move --open opens the move: the name table's previousPin becomes the pin, and its pin the new tree's version (v and
QL_VERSION); every tag-class file moves to the new pin, and every header-class file too, its copyright lines rewritten
from the new tree; the Moved lines of a file it moves are re-pointed, and a file with a lost one stays at the old pin;
and THIRD_PARTY_NOTICES.md's first fenced block becomes the new tree's LICENSE.TXT. move --units moves the files of the
named units (ql/ or test-suite/ units, a test-suite unit's test classes with it) once their port is done: their pin,
their copyright lines and their Moved lines, refusing a unit with a lost Moved line; a file naming several units moves
once each is named or unchanged. move --close refuses while a file or a vector file names the previous pin, or a moving:
exclusion is left in bindings/wheel-routes.json; then it removes previousPin. It writes nothing else: the pin's other
homes, the configuration census lists, are the porter's.

census lists every mention of the old pin's version left in tracked files: the configuration homes first, then the
files whose Upstream line names the old pin and the vector files generated at it, then the rest by kind (docs, the
divergence tests, the generators, the library's comments, the others), each as file, line and text.

header prints a new port's header block from the new tree: the copyright lines in order, the SPDX lines, the Upstream
line at the tree's pin, the ported line, and the third-party blocks tools/third-party-notices.txt lists for the files.

vectors compares each committed vector file with its fresh generation under the folder, at its path from the
repository root (tools/vectors/reproduce.py --write writes them so): the same bytes; the version only, every output
bit for bit; within the tolerance (|a - b| <= tolerance x max(|a|, |b|, scale), 1e-10 unless the output gives its own);
beyond it; kinds changed (a value and a throw, or a type); or cases or inputs changed; with the first outputs that
differ. --take same-values copies the version-only files into the tree, and --take <path> the paths given (files or
folders, from the repository root).
"""
import datetime
import importlib.util
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import sources  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_upstream", os.path.join(TOOLS, "check-upstream.py"))
check_upstream = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_upstream)
porting_map = check_upstream.porting_map

TOPS = ("ql", "test-suite", "Examples")
CLASSES = ("gone", "deprecated", "code", "comments", "header", "tag")
# The deprecation markers: QL_DEPRECATED on a declaration (not QL_DEPRECATED_DISABLE_WARNING and _ENABLE_WARNING, which
# wrap a use of one), Doxygen's \deprecated, and QuantLib's note.
MARKERS = re.compile(r"QL_DEPRECATED(?!_(?:DISABLE|ENABLE)_WARNING)|\\deprecated|" + re.escape(sources.DEPRECATED))
VECTORS = "tests/vectors/"
ROUTES = "bindings/wheel-routes.json"
NOTICES = "THIRD_PARTY_NOTICES.md"
TABLE = "tools/porting-map.json"
# The pin's configuration homes: the files census lists first, each line naming the version or QuantLib's commit.
CONFIGURATION = ("tools/porting-map.json", "tools/cxx/build.py", "tools/cxx/CMakeLists.txt", "tools/vectors/cxx.py",
                 "tools/vectors/vectors.py", "tools/vectors/requirements.txt", "Directory.Build.props",
                 ".github/workflows/ci.yml", ".github/workflows/release.yml")
# The kinds census sorts the other mentions into, the first that holds.
PROSE = (("docs", lambda p: p.endswith(".md")),
         ("divergence tests", lambda p: p.startswith("tests/NanoQL.Tests/Divergences/")),
         ("generators", lambda p: p.startswith("tools/vectors/")), ("library comments", lambda p: p.startswith("src/")))
TOLERANCE = 1e-10
SHOWN = 3


class Refused(Exception):
    """A step the command won't take, with the reason."""


def tree_files(root):
    """A QuantLib tree's files under ql/, test-suite/ and Examples/, {path from the tree's root: its full path}."""
    files = {}
    for top in TOPS:
        for dp, _, fns in os.walk(os.path.join(root, top)):
            for fn in fns:
                full = os.path.join(dp, fn)
                files[os.path.relpath(full, root).replace(os.sep, "/")] = full
    return files


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def same_text(old, new):
    """Whether two files hold the same bytes with each CR LF read as LF: two trees checked out under different
    line-ending settings hold the same files."""
    return read_bytes(old).replace(b"\r\n", b"\n") == read_bytes(new).replace(b"\r\n", b"\n")


def tree_pin(root):
    """A tree's pin, "v" and its QL_VERSION, or a refusal for a tree without one."""
    version = sources.ql_version(root)
    if version is None:
        raise Refused(f"{root}: no QL_VERSION in ql/version.hpp")
    return "v" + version


def change_kind(old, new, rel):
    """How a QuantLib file present in both trees changed: code, comments (a comment other than a copyright line),
    copyright (its copyright lines alone) or layout (whitespace); "other" for a file that isn't .hpp or .cpp."""
    if not rel.endswith((".hpp", ".cpp")):
        return "other"
    a, b = (sources.comment_lines(sources.ql_read(t, rel)) for t in (old, new))
    if [t for _, t, code in a if code] != [t for _, t, code in b if code]:
        return "code"
    comments = [[t for _, t, code in lines if not code and t and not sources.COPYRIGHT.search(t)] for lines in (a, b)]
    if comments[0] != comments[1]:
        return "comments"
    if sources.upstream_copyrights(old, rel) != sources.upstream_copyrights(new, rel):
        return "copyright"
    return "layout"


def markers(text):
    return len(MARKERS.findall(text))


class Move:
    """QuantLib's changes between the old tree and the new, read against the repository."""

    def __init__(self, old, new, root=REPO):
        self.old, self.new, self.root = old, new, root
        self.old_files, self.new_files = tree_files(old), tree_files(new)
        self.changes = {}  # QuantLib path -> added | removed | code | comments | copyright | layout | other
        for rel in sorted(set(self.old_files) | set(self.new_files)):
            if rel not in self.new_files:
                self.changes[rel] = "removed"
            elif rel not in self.old_files:
                self.changes[rel] = "added"
            elif not same_text(self.old_files[rel], self.new_files[rel]):
                self.changes[rel] = change_kind(old, new, rel)
        self.old_units, self.new_units = sources.ql_units(old), sources.ql_units(new)
        self.table = sources.load_table(root)
        self.headers = {}  # nanoql path -> Header, every file whose Upstream line names QuantLib files
        for path in sources.git_files(root):
            if path.endswith(check_upstream.CHECKED):
                h = sources.Header(os.path.join(root, path))
                if h.upstream and all(u.startswith(tuple(t + "/" for t in TOPS)) for u in h.upstream):
                    self.headers[path] = h
        self.naming = {}  # QuantLib path -> [nanoql paths]
        for path, h in self.headers.items():
            for up in h.upstream:
                self.naming.setdefault(up, []).append(path)

    def rule(self, root, units, unit):
        files = units.get(unit)
        return sources.rule_status(root, unit, files) if files else None

    def file_class(self, h):
        """A nanoql file's class at the move, with the QuantLib files behind it."""
        gone = [u for u in h.upstream if u not in self.new_files]
        if gone:
            return "gone", gone
        units = sorted({sources.unit_of(u) for u in h.upstream})
        deprecated = [u for u in units if self.rule(self.new, self.new_units, u) == "deprecated" and
                      self.rule(self.old, self.old_units, u) != "deprecated"]
        if deprecated:
            return "deprecated", deprecated
        for kind in ("code", "comments"):
            hit = [u for u in h.upstream if self.changes.get(u) == kind]
            if hit:
                return kind, hit
        if self.copyrights(self.old, h.upstream) != self.copyrights(self.new, h.upstream):
            return "header", [u for u in h.upstream if u in self.changes]
        return "tag", []

    @staticmethod
    def copyrights(root, files):
        lines, faults = sources.port_copyrights(root, files)
        return lines if not faults else ("faults", tuple(faults))

    def moved(self, path, h):
        """Each of a file's Moved lines whose QuantLib test file changed, as (case, old line, its text, the new line
        or None when lost)."""
        rows = []
        for case, line, _ in h.moved:
            if case is None or len(h.upstream) != 1:
                continue
            rel = h.upstream[0]
            if rel not in self.changes or rel not in self.new_files:
                continue
            old_lines = sources.ql_read(self.old, rel).splitlines()
            text = old_lines[line - 1].strip() if 0 < line <= len(old_lines) else None
            new_lines = sources.ql_read(self.new, rel).splitlines()
            body = check_upstream.case_body(self.new, sources.unit_of(rel), case)
            hits = [n for n in body if text and new_lines[n - 1].strip() == text]
            rows.append((case, line, text or "", hits[0] if len(hits) == 1 else None))
        return rows

    def cases(self):
        """The test cases each changed test file adds and removes: [(QuantLib file, added, removed, nanoql classes)]."""
        rows = []
        for rel, kind in self.changes.items():
            if not rel.startswith("test-suite/") or not rel.endswith(".cpp"):
                continue
            before = porting_map.CASE.findall(sources.ql_read(self.old, rel)) if kind != "added" else []
            after = porting_map.CASE.findall(sources.ql_read(self.new, rel)) if kind != "removed" else []
            added, removed = [c for c in after if c not in before], [c for c in before if c not in after]
            if added or removed:
                rows.append((rel, added, removed, self.naming.get(rel, [])))
        return rows

    def deprecations(self):
        """The deprecation markers a ported QuantLib file gains: [(QuantLib file, markers added, nanoql files)]."""
        rows = []
        for rel, kind in self.changes.items():
            if kind in ("added", "removed") or rel not in self.naming:
                continue
            gained = markers(sources.ql_read(self.new, rel)) - markers(sources.ql_read(self.old, rel))
            if gained > 0:
                rows.append((rel, gained, self.naming[rel]))
        return rows

    def table_gone(self):
        """The name table's entries the new tree doesn't hold: [(section, entry)]."""
        gone = [(section, unit) for section in ("files", "tests", "replaced", "notPorted")
                for unit in self.table[section] if unit not in self.new_units]
        gone += [("directories", d) for d in self.table["directories"] if not os.path.isdir(os.path.join(self.new, d))]
        gone += [("examples", e) for e in self.table.get("examples", {}) if e not in self.new_files]
        return gone


def log(clone, old_ref, new_ref, root=REPO):
    """The first-parent commits between the refs, sorted by subject, and the divergence classes citing a pull request
    they merge: ([(commit, subject)], [(class file, cited, merged)])."""
    run = subprocess.run(["git", "-C", clone, "log", "--first-parent", "--format=%h%x09%s", f"{old_ref}..{new_ref}"],
                         capture_output=True, text=True, encoding="utf-8")
    if run.returncode != 0:
        raise Refused(f"git log {old_ref}..{new_ref} in {clone}: {run.stderr.strip()}")
    commits = sorted((line.split("\t", 1) for line in run.stdout.splitlines() if line), key=lambda c: c[1].lower())
    merged = {n for _, subject in commits for pair in re.findall(r"\(#(\d+)\)|Merge pull request #(\d+)", subject)
              for n in pair if n}
    classes = []
    folder = "tests/NanoQL.Tests/Divergences/"
    for path in sources.git_files(root):
        if path.startswith(folder) and not path.startswith(folder + "QLNet/") and path.endswith(".cs"):
            text = sources.read_text(os.path.join(root, path))
            cited = sorted({n for pair in re.findall(r"(?<![\w/])#(\d{3,5})\b|lballabio/QuantLib/(?:pull|issues)/(\d+)",
                                                     text) for n in pair if n}, key=int)
            if cited:
                classes.append((path, cited, [n for n in cited if n in merged]))
    return commits, classes


def write_tsv(folder, name, header, rows):
    with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(header) + "\n")
        for row in rows:
            f.write("\t".join(" ".join(c) if isinstance(c, list) else str(c) for c in row) + "\n")


def do_map(old, new, out=None, log_args=None, root=REPO):
    m = Move(old, new, root)
    kinds = {}
    for rel, kind in m.changes.items():
        kinds[kind] = kinds.get(kind, 0) + 1
    source = {rel: k for rel, k in m.changes.items() if rel.endswith((".hpp", ".cpp"))}
    classes = {path: m.file_class(h) for path, h in m.headers.items()}
    counts = {c: sum(1 for k, _ in classes.values() if k == c) for c in CLASSES}
    added_units = sorted(set(m.new_units) - set(m.old_units))
    removed_units = sorted(set(m.old_units) - set(m.new_units))
    dirs = [{os.path.dirname(r) for r in files if r.endswith((".hpp", ".cpp"))} for files in (m.old_files, m.new_files)]
    cases = m.cases()
    moved = [(path, *row) for path, h in sorted(m.headers.items()) for row in m.moved(path, h)]
    deprecations = m.deprecations()
    gone = m.table_gone()
    modified = sum(1 for k in m.changes.values() if k not in ("added", "removed"))
    print(f"QuantLib files changed under {', '.join(t + '/' for t in TOPS)}: {len(m.changes)} ({modified} modified, "
          f"{kinds.get('added', 0)} added, {kinds.get('removed', 0)} removed)")
    print("  .hpp/.cpp modified: " + ", ".join(f"{k} {sum(1 for v in source.values() if v == k)}"
                                               for k in ("code", "comments", "copyright", "layout")))
    print(f"units added {len(added_units)}, removed {len(removed_units)}; directories with sources added "
          f"{len(dirs[1] - dirs[0])}, removed {len(dirs[0] - dirs[1])}")
    print(f"nanoql files naming QuantLib: {len(classes)}; " + ", ".join(f"{c} {counts[c]}" for c in CLASSES))
    print(f"test cases added {sum(len(r[1]) for r in cases)}, removed {sum(len(r[2]) for r in cases)}, in "
          f"{len(cases)} test files")
    lost = [r for r in moved if r[4] is None]
    print(f"Moved lines in changed test files: {len(moved)}; re-pointable {len(moved) - len(lost)}, lost {len(lost)}")
    print(f"deprecation markers gained: {sum(r[1] for r in deprecations)} in {len(deprecations)} ported QuantLib files,"
          f" named by {len({p for r in deprecations for p in r[2]})} nanoql files")
    print(f"name-table entries the new tree doesn't hold: {len(gone)}"
          + (": " + ", ".join(f"{s} {e}" for s, e in gone) if gone else ""))
    commits, cited = log(*log_args, root=root) if log_args else (None, None)
    if commits is not None:
        settled = [c for c in cited if c[2]]
        print(f"first-parent commits: {len(commits)}; divergence classes citing a QuantLib request: {len(cited)}, "
              f"citing one merged between the refs: {len(settled)}")
    if out:
        os.makedirs(out, exist_ok=True)
        write_tsv(out, "ql-changes.tsv", ["file", "change", "nanoql files"],
                  [(rel, k, m.naming.get(rel, [])) for rel, k in m.changes.items()])
        write_tsv(out, "nanoql-files.tsv", ["file", "pin", "class", "why"],
                  [(p, m.headers[p].pin, c, why) for p, (c, why) in sorted(classes.items())])
        write_tsv(out, "units.tsv", ["unit", "change", "rule"],
                  [(u, "added", m.rule(new, m.new_units, u) or "") for u in added_units]
                  + [(u, "removed", m.rule(old, m.old_units, u) or "") for u in removed_units])
        write_tsv(out, "cases.tsv", ["test file", "added", "removed", "nanoql classes"], cases)
        write_tsv(out, "moved.tsv", ["file", "case", "old line", "text", "new line"],
                  [(p, c, n, t, "lost" if k is None else k) for p, c, n, t, k in moved])
        write_tsv(out, "deprecations.tsv", ["QuantLib file", "markers gained", "nanoql files"], deprecations)
        write_tsv(out, "table-gone.tsv", ["section", "entry"], gone)
        if commits is not None:
            write_tsv(out, "commits.tsv", ["commit", "subject"], commits)
            write_tsv(out, "settled.tsv", ["class", "cited", "merged between the refs"], cited)
        print(f"wrote the lists into {out}")
    return m, classes


def rewrite_header(path, pin, copyrights=None, moved=None):
    """Rewrites a nanoql file's header in place: its Upstream line's pin; its upstream copyright lines, when given, in
    place of the old ones; and its Moved lines' line numbers, by {(case, old line): new line}. Every other byte
    stays."""
    with open(path, "rb") as f:
        data = f.read().decode("utf-8")
    prefix = "#" if path.endswith(".py") else "//"
    lines = data.split("\n")
    out, written, end = [], False, 0
    while end < len(lines) and lines[end].strip().startswith(prefix):
        end += 1
    for line in lines[:end]:
        body = line.strip()[len(prefix):].strip()
        if body.startswith("SPDX-FileCopyrightText:") and copyrights is not None and \
                not sources.NANOQL.fullmatch(body[len("SPDX-FileCopyrightText:"):].strip()):
            if not written:
                out += [f"{prefix} SPDX-FileCopyrightText: {c}" for c in copyrights]
                written = True
            continue
        if body.startswith("Upstream:"):
            m = sources.UPSTREAM.match(body)
            line = f"{prefix} Upstream: {m.group(1)} @ {pin}"
        elif body.startswith("Moved:") and moved:
            items = []
            for item in body[len("Moved:"):].split(";"):
                m = sources.MOVED.fullmatch(item.strip())
                key = (m.group(1), int(m.group(2))) if m else None
                items.append(f"{m.group(1)} line {moved[key]} ({m.group(3).strip()})" if key in moved else item.strip())
            line = f"{prefix} Moved: " + "; ".join(items)
        out.append(line)
    if copyrights is not None and not written:
        nanoql = next(i for i, line in enumerate(out) if sources.NANOQL.search(line))
        out[nanoql:nanoql] = [f"{prefix} SPDX-FileCopyrightText: {c}" for c in copyrights]
    with open(path, "wb") as f:
        f.write("\n".join(out + lines[end:]).encode("utf-8"))


def set_pins(root, pin, previous):
    """Writes the name table's pin and previousPin (None removes it), editing only those lines."""
    path = os.path.join(root, TABLE)
    with open(path, "rb") as f:
        lines = f.read().decode("utf-8").split("\n")
    lines = [line for line in lines if not line.startswith('  "previousPin": ')]
    at = [i for i, line in enumerate(lines) if line.startswith('  "pin": ')]
    if len(at) != 1:
        raise Refused(f"{TABLE}: {len(at)} pin lines")
    lines[at[0]:at[0] + 1] = [f'  "pin": "{pin}",'] + ([f'  "previousPin": "{previous}",'] if previous else [])
    with open(path, "wb") as f:
        f.write("\n".join(lines).encode("utf-8"))


def set_licence(root, new):
    """THIRD_PARTY_NOTICES.md's first fenced block, QuantLib's LICENSE.TXT, from the new tree."""
    path = os.path.join(root, NOTICES)
    with open(path, "rb") as f:
        lines = f.read().decode("utf-8").split("\n")
    start = lines.index("```text")
    end = lines.index("```", start + 1)
    licence = sources.ql_read(new, "LICENSE.TXT").replace("\r\n", "\n").rstrip("\n").split("\n")
    with open(path, "wb") as f:
        f.write("\n".join(lines[:start + 1] + licence + lines[end:]).encode("utf-8"))


def move_files(m, paths, pin, root):
    """Moves each file to the pin: its copyright lines from the new tree and its Moved lines re-pointed. Returns the
    files whose copyright lines changed."""
    rewritten = []
    for path in paths:
        h = m.headers[path]
        copyrights, faults = sources.port_copyrights(m.new, h.upstream)
        if faults:
            raise Refused(f"{path}: the new tree's copyright lines hold U+FFFD with no twin ({', '.join(faults)})")
        moved = {(case, line): new for case, line, _, new in m.moved(path, h)}
        rewrite_header(os.path.join(root, path), pin, copyrights if copyrights != h.copyrights else None, moved)
        if copyrights != h.copyrights:
            rewritten.append(path)
    return rewritten


def do_move(old, new, mode, units=(), root=REPO):
    table = sources.load_table(root)
    pin, previous = sources.pins(table)
    if mode == "--close":
        return move_close(root, pin, previous)
    old_pin, new_pin = tree_pin(old), tree_pin(new)
    m = Move(old, new, root)
    if mode == "--open":
        if previous is not None:
            raise Refused(f"a move from {previous} to {pin} is open already")
        if pin != old_pin:
            raise Refused(f"the old tree is at {old_pin}, the name table's pin {pin}")
        if new_pin == old_pin:
            raise Refused(f"both trees are at {old_pin}")
        left, lost, movable = {}, [], []
        for path, h in sorted(m.headers.items()):
            if h.pin != old_pin:
                continue
            cls, _ = m.file_class(h)
            if cls not in ("tag", "header"):
                left[cls] = left.get(cls, 0) + 1
            elif any(new is None for *_, new in m.moved(path, h)):
                lost.append(path)
            else:
                movable.append(path)
        rewritten = move_files(m, movable, new_pin, root)
        set_pins(root, new_pin, old_pin)
        set_licence(root, new)
        print(f"opened the move from {old_pin} to {new_pin}: moved {len(movable)} files, {len(rewritten)} of them "
              f"with their copyright lines rewritten; left at {old_pin}: "
              + ", ".join(f"{c} {left[c]}" for c in CLASSES if c in left)
              + (f", a lost Moved line {len(lost)}" if lost else ""))
        for path in lost:
            print(f"  left with a lost Moved line: {path}")
        print(f"THIRD_PARTY_NOTICES.md: QuantLib's LICENSE.TXT at {new_pin}")
        return 0
    if previous != old_pin or pin != new_pin:
        raise Refused(f"--units needs the move from {old_pin} to {new_pin} open; the name table holds pin {pin} and "
                      f"previousPin {previous}")
    known = set(m.old_units) | set(m.new_units)
    unknown = [u for u in units if u not in known]
    if unknown:
        raise Refused(f"no such unit in either tree: {', '.join(unknown)}")

    def unchanged(unit):
        files = set(m.old_units.get(unit, [])) | set(m.new_units.get(unit, []))
        return all(m.changes.get(f) in (None, "copyright", "layout") for f in files)

    targets, waiting = [], []
    for path, h in sorted(m.headers.items()):
        named = {sources.unit_of(u) for u in h.upstream}
        if h.pin != previous or not named & set(units):
            continue
        rest = sorted(u for u in named - set(units) if not unchanged(u))
        (waiting if rest else targets).append((path, rest))
    lost = [path for path, _ in targets if any(new is None for *_, new in m.moved(path, m.headers[path]))]
    if lost:
        raise Refused("a lost Moved line, to re-point by hand with the file's move: " + ", ".join(lost))
    rewritten = move_files(m, [path for path, _ in targets], new_pin, root)
    print(f"moved {len(targets)} files of {', '.join(units)} to {new_pin}, {len(rewritten)} of them with their "
          f"copyright lines rewritten")
    for path, rest in waiting:
        print(f"  waits for {', '.join(rest)}: {path}")
    return 0


def vector_versions(root, version):
    """The vector files whose "quantlib" is the version."""
    out = []
    for dp, _, fns in os.walk(os.path.join(root, *VECTORS.rstrip("/").split("/"))):
        for fn in fns:
            if fn.endswith(".json"):
                with open(os.path.join(dp, fn), "rb") as f:
                    found = re.search(rb'"quantlib"\s*:\s*"([^"]+)"', f.read(512))
                if found and found.group(1).decode() == version:
                    out.append(os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/"))
    return sorted(out)


def move_close(root, pin, previous):
    if previous is None:
        raise Refused("no move is open")
    files = [path for path in sources.git_files(root) if path.endswith(check_upstream.CHECKED)
             and sources.Header(os.path.join(root, path)).pin == previous]
    vectors = vector_versions(root, sources.pin_version(previous))
    moving = []
    path = os.path.join(root, ROUTES)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            exclusions = json.load(f).get("exclusions", {})
        moving = [k for k, reason in exclusions.items() if reason.startswith("moving:")]
    if files or vectors or moving:
        for label, items in (("files at", files), ("vector files at", vectors), ("moving: exclusions with", moving)):
            if items:
                print(f"  {label} {previous if 'exclusions' not in label else 'the move'}: {len(items)}, the first "
                      + ", ".join(items[:SHOWN]))
        raise Refused(f"the move from {previous} can't close yet")
    set_pins(root, pin, None)
    print(f"closed the move from {previous} to {pin}")
    return 0


def census(old_pin, root=REPO):
    version = sources.pin_version(old_pin)
    mention = re.compile(r"(?<![\d.])" + re.escape(version) + r"(?![\d])")
    commit = re.compile(r"^\s*QUANTLIB(?:_PREVIOUS)?_COMMIT\s*[:=]")
    configuration, upstream, prose = [], {}, {}
    vectors = vector_versions(root, version)
    for path in sources.git_files(root):
        if path.startswith(VECTORS) and path.endswith(".json"):
            continue
        try:
            text = sources.read_text(os.path.join(root, path))
        except (UnicodeDecodeError, OSError):
            continue
        if path.endswith(check_upstream.CHECKED):
            h = sources.Header(os.path.join(root, path))
            if h.pin == old_pin and h.upstream and h.upstream[0].startswith(tuple(t + "/" for t in TOPS)):
                kind = next((k for k, p in (("library", "src/"), ("tests", "tests/"), ("docs samples", "docs/"))
                             if path.startswith(p)), "other")
                upstream.setdefault(kind, []).append(path)
        for n, line in enumerate(text.splitlines(), 1):
            if line.lstrip("/# ").startswith("Upstream:"):
                continue
            if path in CONFIGURATION and (mention.search(line) or commit.search(line)):
                configuration.append((path, n, line.strip()))
            elif mention.search(line):
                kind = next((k for k, test in PROSE if test(path)), "other")
                prose.setdefault(kind, []).append((path, n, line.strip()))
    print(f"the configuration, {len(configuration)} lines:")
    for path, n, line in configuration:
        print(f"  {path}:{n}: {line}")
    print(f"files whose Upstream line names {old_pin}: {sum(len(v) for v in upstream.values())} ("
          + ", ".join(f"{k} {len(v)}" for k, v in sorted(upstream.items())) + f"); vector files at {version}: "
          f"{len(vectors)}")
    for kind, _ in PROSE + (("other", None),):
        rows = prose.get(kind, [])
        print(f"{kind}, {len(rows)} lines:")
        for path, n, line in rows:
            print(f"  {path}:{n}: {line[:160]}")
    return 0


def header(new, files, root=REPO):
    missing = [f for f in files if not os.path.isfile(os.path.join(new, f))]
    if missing:
        raise Refused(f"not in the new tree: {', '.join(missing)}")
    copyrights, faults = sources.port_copyrights(new, files)
    if faults:
        raise Refused(f"U+FFFD with no twin in a copyright line: {', '.join(faults)}")
    blocks, licences = [], []
    for line in check_upstream.read_list(root, "tools/third-party-notices.txt"):
        row = line.split("\t")
        if len(row) in (4, 5) and row[0] in files:
            source = row[4] if len(row) == 5 else row[0]
            block, block_faults, problem = sources.notice_block(root, new, source, row[1], row[2],
                                                                files if source == row[0] else ())
            if problem or block_faults:
                raise Refused(f"{row[0]}'s third-party block: {problem or ', '.join(block_faults)}")
            blocks.append(block)
            licences.append(row[3])
    licence = " AND ".join(["Apache-2.0", "BSD-3-Clause"] + list(dict.fromkeys(licences)))
    lines = [f"SPDX-FileCopyrightText: {c}" for c in copyrights]
    lines += [f"SPDX-FileCopyrightText: {datetime.date.today().year} The nanoql Authors",
              f"SPDX-License-Identifier: {licence}", f"Upstream: {' '.join(files)} @ {tree_pin(new)}",
              "Ported to C# from QuantLib and modified by the nanoql Authors."]
    for block in blocks:
        lines += block
    for line in lines:
        print(f"// {line}".rstrip())
    return 0


def kind(x):
    if x is None:
        return "null"
    if isinstance(x, bool):
        return "boolean"
    if isinstance(x, int):
        return "integer"
    if isinstance(x, float):
        return "real"
    if isinstance(x, str):
        return "string"
    if isinstance(x, list):
        return "array"
    if isinstance(x, dict) and "throws" in x:
        return "throws"
    if isinstance(x, dict) and "value" in x:
        return "amount"
    return "object"


def compare_outputs(a, b, label, found):
    """Compares two expected values leaf by leaf, adding (state, label, a, b) to found for each that differs:
    within, beyond or kind."""
    ka, kb = kind(a), kind(b)
    if ka != kb or (ka == "array" and len(a) != len(b)):
        found.append(("kind", label, a, b))
        return
    if ka == "array":
        for i, (x, y) in enumerate(zip(a, b)):
            compare_outputs(x, y, f"{label}[{i}]", found)
        return
    if ka == "object":
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                found.append(("kind", f"{label}.{k}", a.get(k), b.get(k)))
            else:
                compare_outputs(a[k], b[k], f"{label}.{k}", found)
        return
    scale, tolerance = 1.0, TOLERANCE
    if ka == "amount":
        scale, tolerance = a.get("scale", 1.0), a.get("tolerance", TOLERANCE)
        a, b = a["value"], b["value"]
        if kind(a) != kind(b):
            found.append(("kind", label, a, b))
            return
    if isinstance(a, float) and isinstance(b, float):
        if struct.pack("<d", a) == struct.pack("<d", b):
            return
        if math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tolerance * max(abs(a), abs(b), scale):
            found.append(("within", label, a, b))
        else:
            found.append(("beyond", label, a, b))
    elif a != b or type(a) is not type(b):
        found.append(("beyond" if ka in ("integer", "string", "boolean") else "kind", label, a, b))


def compare_vector(committed, fresh):
    """(the state, its first differences) of a vector file against its fresh generation."""
    if committed == fresh:
        return "same", []
    try:
        a, b = json.loads(committed.decode("utf-8")), json.loads(fresh.decode("utf-8"))
    except ValueError:
        return "differs", []
    if [(c["name"], c["inputs"]) for c in a.get("cases", [])] != [(c["name"], c["inputs"]) for c in b.get("cases", [])]:
        return "cases", []
    found = []
    for x, y in zip(a["cases"], b["cases"]):
        compare_outputs(x["expected"], y["expected"], x["name"], found)
    states = {s for s, *_ in found}
    for state in ("kind", "beyond", "within"):
        if state in states:
            return {"kind": "kinds"}.get(state, state), [f for f in found if f[0] == state][:SHOWN]
    rest = {k: v for k, v in a.items() if k not in ("cases", "quantlib")} != \
        {k: v for k, v in b.items() if k not in ("cases", "quantlib")}
    return ("fields" if rest else "version"), []


def do_vectors(fresh, take, root=REPO):
    states, rows = {}, []
    committed = [p for p in sources.git_files(root) if p.startswith(VECTORS) and p.endswith(".json")]
    for path in committed:
        full = os.path.join(fresh, *path.split("/"))
        if not os.path.isfile(full):
            state, first = "not generated", []
        else:
            state, first = compare_vector(read_bytes(os.path.join(root, *path.split("/"))), read_bytes(full))
        states.setdefault(state, []).append(path)
        rows.append((path, state, first))
    print(f"vector files: {len(committed)}; " + ", ".join(f"{s} {len(states[s])}" for s in sorted(states)))
    for path, state, first in rows:
        if state in ("kinds", "beyond", "within", "cases", "differs", "fields"):
            shown = "; ".join(f"{label}: {a!r} -> {b!r}" for _, label, a, b in first)
            print(f"  {state} {path}" + (f": {shown}" if shown else ""))
    copied = []
    if take == ["same-values"]:
        copied = states.get("version", [])
    elif take:
        for path in take:
            path = path.replace("\\", "/").strip("/")
            source = os.path.join(fresh, *path.split("/"))
            if os.path.isdir(source):
                copied += [os.path.relpath(os.path.join(dp, fn), fresh).replace(os.sep, "/")
                           for dp, _, fns in os.walk(source) for fn in fns]
            elif os.path.isfile(source):
                copied.append(path)
            else:
                raise Refused(f"{path}: not under {fresh}")
    for path in copied:
        target = os.path.join(root, *path.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(fresh, *path.split("/")), target)
    if take:
        print(f"took {len(copied)} files from {fresh}")
    return 0


def self_tree(version, extra=None):
    """A small QuantLib tree's files at a version, {path: text}: a unit per nanoql class, and three test files."""
    def unit(name, holders, body="    class {N} {{}};", note=""):
        lines = ["/*"] + [f" Copyright (C) {h}" for h in holders] + ["*/", ""] + ([note] if note else [])
        return "\n".join(lines + ["namespace QuantLib {", body.format(N=name.capitalize()), "}", ""])

    def tests(holders, body):
        return "\n".join(["/*"] + [f" Copyright (C) {h}" for h in holders] + ["*/"] + body + [""])

    files = {"ql/version.hpp": f'#define QL_VERSION "{version}"\n',
             "LICENSE.TXT": f"QuantLib's licence, as of {version}.\n",
             "ql/tag.hpp": unit("tag", ["2020 A Holder"]), "ql/head.hpp": unit("head", ["2020 A Holder"]),
             "ql/note.hpp": unit("note", ["2020 A Holder"], note="// a note"),
             "ql/code.hpp": unit("code", ["2020 A Holder"]), "ql/gone.hpp": unit("gone", ["2019 D Holder"]),
             "ql/dep.hpp": unit("dep", ["2018 E Holder"]), "ql/mark.hpp": unit("mark", ["2018 E Holder"]),
             "test-suite/tag.cpp": tests(["2020 A Holder"], ["BOOST_AUTO_TEST_CASE(testTag) {", "    check(1);",
                                                              "    check(2);", "}"]),
             "test-suite/head.cpp": tests(["2020 A Holder"], ["BOOST_AUTO_TEST_CASE(testHead) {", "    check(1);",
                                                               "    check(2);", "}"]),
             "test-suite/code.cpp": tests(["2020 A Holder"], ["BOOST_AUTO_TEST_CASE(testCode) {", "    check(1);",
                                                               "    check(2);", "}"])}
    files.update(extra or {})
    return files


SELF_NEW_CHANGES = {
    "ql/head.hpp": "/*\n Copyright (C) 2020 A Holder\n Copyright (C) 2026 B Holder\n*/\n\nnamespace QuantLib {\n"
                   "    class Head {};\n}\n",
    "ql/note.hpp": "/*\n Copyright (C) 2020 A Holder\n*/\n\n// a note, reworded\nnamespace QuantLib {\n"
                   "    class Note {};\n}\n",
    # A use of a deprecated name, wrapped: not a deprecation marker.
    "ql/code.hpp": "/*\n Copyright (C) 2020 A Holder\n*/\n\nnamespace QuantLib {\n    QL_DEPRECATED_DISABLE_WARNING\n"
                   "    class Code { int x; };\n    QL_DEPRECATED_ENABLE_WARNING\n}\n",
    "ql/gone.hpp": None,
    "ql/dep.hpp": "/*\n Copyright (C) 2018 E Holder\n*/\n\n/*! It will disappear in a future release. */\n"
                  "namespace QuantLib {\n    class Dep {};\n}\n",
    "ql/mark.hpp": "/*\n Copyright (C) 2018 E Holder\n*/\n\nnamespace QuantLib {\n    class QL_DEPRECATED Mark {};\n"
                   "}\n",
    "ql/added.hpp": "/*\n Copyright (C) 2026 B Holder\n*/\n\nnamespace QuantLib {\n    class Added {};\n}\n",
    "test-suite/head.cpp": "/*\n Copyright (C) 2020 A Holder\n Copyright (C) 2026 B Holder\n*/\n"
                           "BOOST_AUTO_TEST_CASE(testHead) {\n    check(1);\n    check(2);\n}\n",
    "test-suite/code.cpp": "/*\n Copyright (C) 2020 A Holder\n*/\nBOOST_AUTO_TEST_CASE(testCode) {\n    check(1);\n"
                           "    check(2);\n    check(2);\n}\n",
}
# Each nanoql port: (path, its upstream files, its copyright holders at the old tree, its class at the move).
SELF_PORTS = [("src/NanoQL/Tag.cs", "ql/tag.hpp", ["2020 A Holder"], "tag"),
              ("src/NanoQL/Head.cs", "ql/head.hpp", ["2020 A Holder"], "header"),
              ("src/NanoQL/Note.cs", "ql/note.hpp", ["2020 A Holder"], "comments"),
              ("src/NanoQL/Code.cs", "ql/code.hpp", ["2020 A Holder"], "code"),
              ("src/NanoQL/Gone.cs", "ql/gone.hpp", ["2019 D Holder"], "gone"),
              ("src/NanoQL/Dep.cs", "ql/dep.hpp", ["2018 E Holder"], "deprecated"),
              ("src/NanoQL/Mark.cs", "ql/mark.hpp", ["2018 E Holder"], "code")]
SELF_TESTS = [("tests/NanoQL.Tests/TestSuite/TagTests.cs", "test-suite/tag.cpp", "testTag", "tag"),
              ("tests/NanoQL.Tests/TestSuite/HeadTests.cs", "test-suite/head.cpp", "testHead", "header"),
              ("tests/NanoQL.Tests/TestSuite/CodeTests.cs", "test-suite/code.cpp", "testCode", "code")]
# Vector files at the old version, and their fresh generations at the new: same bytes (no version field), the version
# only, within the tolerance, beyond it, a kind changed, a case changed.
SELF_VECTORS = {
    "same": ('{"upstream":"ql/tag.hpp","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}', None),
    "version": ('{"upstream":"ql/tag.hpp","quantlib":"1.44","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}',
                '{"upstream":"ql/tag.hpp","quantlib":"1.45","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}'),
    "within": ('{"quantlib":"1.44","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}',
               '{"quantlib":"1.45","cases":[{"name":"a","inputs":{},"expected":{"x":1.00000000000001}}]}'),
    "beyond": ('{"quantlib":"1.44","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}',
               '{"quantlib":"1.45","cases":[{"name":"a","inputs":{},"expected":{"x":1.5}}]}'),
    "kinds": ('{"quantlib":"1.44","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}',
              '{"quantlib":"1.45","cases":[{"name":"a","inputs":{},"expected":{"x":{"throws":true}}}]}'),
    "cases": ('{"quantlib":"1.44","cases":[{"name":"a","inputs":{},"expected":{"x":1.0}}]}',
              '{"quantlib":"1.45","cases":[{"name":"b","inputs":{},"expected":{"x":1.0}}]}'),
}


def self_port(path, upstream, pin, holders):
    name = os.path.basename(path)[:-3]
    namespace = "NanoQL.Tests.TestSuite" if "/TestSuite/" in path else "NanoQL"
    return "\n".join([f"// SPDX-FileCopyrightText: Copyright (C) {h}" for h in holders]
                     + ["// SPDX-FileCopyrightText: 2026 The nanoql Authors",
                        "// SPDX-License-Identifier: Apache-2.0 AND BSD-3-Clause", f"// Upstream: {upstream} @ {pin}",
                        "// Ported to C# from QuantLib and modified by the nanoql Authors.", "",
                        f"namespace {namespace};", "", f"public class {name}", "{", "}", ""])


def self_repository(base, old, new):
    """The self-test's repository at base, its files at the old tree's pin, its pages generated."""
    check_upstream.self_write(old, self_tree("1.44"))
    check_upstream.self_write(new, dict(self_tree("1.45"), **SELF_NEW_CHANGES))
    table = {"pin": "v1.44", "boostPin": "boost-1.90.0", "qlnetPin": "QLNet-v1.13.2",
             "directories": {"ql": {"folder": "", "namespace": "NanoQL"}},
             "files": {f"ql/{n}": {"words": n.capitalize()} for n in ("tag", "head", "note", "code", "gone", "dep",
                                                                       "mark")},
             "tests": {f"test-suite/{n}": {"words": n.capitalize()} for n in ("tag", "head", "code")},
             "replaced": {}, "notPorted": {}, "renames": {}, "boost": {}, "qlnet": {}, "examples": {}}
    files = {TABLE: json.dumps(table, indent=2) + "\n",
             "tools/no-upstream.txt": "tests/NanoQL.Tests/Divergences/**\ntools/**\n",
             "tools/third-party-notices.txt": "",
             NOTICES: "# Notices\n\n```text\nQuantLib's licence, as of 1.44.\n```\n",
             "docs/porting-plan.md": "## Partial ports\n\n",
             "docs/guide.md": "Checked against QuantLib 1.44.\n",
             "tools/vectors/vectors.py": 'QUANTLIB = "1.44"\n',
             "tools/vectors/gen/time/date.py": "# QuantLib-Python 1.44's Date\n",
             ROUTES: json.dumps({"routes": {}, "exclusions": {"Added": "moving: ql/added"}}, indent=1) + "\n",
             "tests/NanoQL.Tests/Divergences/FooDivergenceTests.cs": check_upstream.SELF_DIVERGENCE}
    for path, upstream, holders, _ in SELF_PORTS:
        files[path] = self_port(path, upstream, "v1.44", holders)
    for path, upstream, case, _ in SELF_TESTS:
        lines = self_port(path, upstream, "v1.44", ["2020 A Holder"]).split("\n")
        lines.insert(5, f"// Moved: {case} line 6 (Divergences/FooDivergenceTests.cs)")
        files[path] = "\n".join(lines)
    for name, (committed, _) in SELF_VECTORS.items():
        files[f"{VECTORS}{name}.json"] = committed + "\n"
    check_upstream.self_write(base, files)
    subprocess.run(["git", "init", "-q", base], check=True)
    self_pages(base, old, None)


def self_pages(base, main_tree, previous):
    pins = sources.pins(sources.load_table(base))
    check_upstream.self_write(base, {
        "docs/porting-map.md": porting_map.render(*porting_map.build(base, main_tree, previous)),
        "docs/divergences.md": check_upstream.divergences.render(check_upstream.divergences.build(base), pins)})


def captured(f, *args, **kw):
    """f's return value, or its refusal, and what it printed."""
    out = io.StringIO()
    with redirect_stdout(out):
        try:
            value = f(*args, **kw)
        except Refused as e:
            value = e
    return value, out.getvalue()


def self_test():
    """upstream-diff's commands on a small repository and two small QuantLib trees: map's classes and lists, move
    --open with check-upstream's window checks passing on the result, move --units, census, header, vectors and its
    --take, and move --close refused while a file at the previous pin or a moving: exclusion is left, then accepted."""
    sys.path.insert(0, os.path.join(TOOLS, "vectors"))
    import agree  # noqa: E402
    import reproduce  # noqa: E402
    results = []

    def expect(name, ok, detail=""):
        results.append(bool(ok))
        print(f"  {'ok' if ok else 'FAILED'}: {name}" + (f" ({str(detail)[:300]})" if detail and not ok else ""))

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        old, new, base = (os.path.join(tmp, n) for n in ("v1.44", "v1.45", "repo"))
        self_repository(base, old, new)
        (m, classes), text = captured(do_map, old, new, root=base)
        wanted = {path: cls for path, _, _, cls in SELF_PORTS} | {path: cls for path, _, _, cls in SELF_TESTS}
        expect("map: each file's class", {p: c for p, (c, _) in classes.items()} == wanted,
               {p: c for p, (c, _) in classes.items()})
        moved = {path: rows for path, h in m.headers.items() if (rows := m.moved(path, h))}
        expect("map: a re-pointable Moved line and a lost one",
               moved.get("tests/NanoQL.Tests/TestSuite/HeadTests.cs") == [("testHead", 6, "check(2);", 7)] and
               moved.get("tests/NanoQL.Tests/TestSuite/CodeTests.cs") == [("testCode", 6, "check(2);", None)], moved)
        expect("map: the deprecation markers gained",
               sorted(r[0] for r in m.deprecations()) == ["ql/dep.hpp", "ql/mark.hpp"], m.deprecations())
        expect("map: the table's entry the new tree doesn't hold", m.table_gone() == [("files", "ql/gone")],
               m.table_gone())
        expect("map: the counts printed", "units added 1, removed 1" in text and "re-pointable 1, lost 1" in text, text)
        # A new tree checked out with CR LF: a file whose bytes differ in line endings alone is unchanged.
        tag = os.path.join(new, "ql", "tag.hpp")
        kept = read_bytes(tag)
        with open(tag, "wb") as f:
            f.write(read_bytes(os.path.join(old, "ql", "tag.hpp")).replace(b"\n", b"\r\n"))
        (crlf, crlf_classes), crlf_text = captured(do_map, old, new, root=base)
        expect("map: a file differing in line endings alone is unchanged, the counts as without it",
               "ql/tag.hpp" not in crlf.changes and crlf_classes["src/NanoQL/Tag.cs"][0] == "tag" and crlf_text == text,
               (crlf.changes.get("ql/tag.hpp"), crlf_text))
        with open(tag, "wb") as f:
            f.write(kept)
        value, text = captured(do_move, old, new, "--open", root=base)
        table = sources.load_table(base)
        headers = {p: sources.Header(os.path.join(base, p)) for p in wanted}
        expect("move --open: the table's pins", (table["pin"], table.get("previousPin")) == ("v1.45", "v1.44"), table)
        expect("move --open: the tag and header classes moved, the rest left",
               {p for p, h in headers.items() if h.pin == "v1.45"} == {p for p, c in wanted.items()
                                                                     if c in ("tag", "header")},
               {p: h.pin for p, h in headers.items()})
        expect("move --open: a header's copyright lines from the new tree",
               headers["src/NanoQL/Head.cs"].copyrights == ["Copyright (C) 2020 A Holder",
                                                             "Copyright (C) 2026 B Holder"],
               headers["src/NanoQL/Head.cs"].copyrights)
        expect("move --open: a moved file's Moved line re-pointed",
               headers["tests/NanoQL.Tests/TestSuite/HeadTests.cs"].moved[0][1] == 7,
               headers["tests/NanoQL.Tests/TestSuite/HeadTests.cs"].moved)
        expect("move --open: the notices' licence block", "QuantLib's licence, as of 1.45." in
               sources.read_text(os.path.join(base, NOTICES)))
        self_pages(base, new, old)
        checker = check_upstream.Checker(base, new, previous_root=old)
        checker.run()
        expect("move --open: check-upstream's window checks pass", not checker.errors, checker.errors)
        expect("move --open: reproduce.py skips a vector file at v1.44 through a folder",
               reproduce.window_rule(False, "1.44", ("v1.45", "v1.44")) == "skip")
        value, _ = captured(do_move, old, new, "--units", ["test-suite/code"], root=base)
        expect("move --units: refused for a lost Moved line", isinstance(value, Refused) and "lost" in str(value),
               value)
        value, text = captured(do_move, old, new, "--units", ["ql/code"], root=base)
        expect("move --units: the unit's file moved",
               value == 0 and sources.Header(os.path.join(base, "src/NanoQL/Code.cs")).pin == "v1.45", text)
        _, text = captured(census, "v1.44", root=base)
        expect("census: the configuration, the files at v1.44 and the prose",
               "tools/vectors/vectors.py:1:" in text.split("files whose")[0] and
               "files whose Upstream line names v1.44: 5" in text and
               "docs/guide.md:1:" in text and "tools/vectors/gen/time/date.py:1:" in text, text)
        _, text = captured(header, new, ["ql/head.hpp"], root=base)
        expect("header: the new tree's copyright lines and pin", "Copyright (C) 2026 B Holder" in text and
               "Upstream: ql/head.hpp @ v1.45" in text, text)
        fresh = os.path.join(tmp, "fresh")
        check_upstream.self_write(fresh, {f"{VECTORS}{n}.json": (f if f else c) + "\n"
                                          for n, (c, f) in SELF_VECTORS.items()})
        _, text = captured(do_vectors, fresh, [], root=base)
        expect("vectors: one file of each kind", all(f"{k} 1" in text for k in ("same", "version", "within", "beyond",
                                                                                "kinds", "cases")), text)
        _, text = captured(do_vectors, fresh, ["same-values"], root=base)
        expect("vectors --take same-values: the version-only file taken",
               '"quantlib":"1.45"' in sources.read_text(os.path.join(base, VECTORS, "version.json")) and
               '"quantlib":"1.44"' in sources.read_text(os.path.join(base, VECTORS, "within.json")), text)
        expect("agree.py: a twin at the old version against its wheel file taken",
               not agree.same_version(*(json.loads(sources.read_text(os.path.join(base, VECTORS, f"{n}.json")))
                                        for n in ("within", "version"))))
        value, text = captured(do_move, old, new, "--close", root=base)
        expect("move --close: refused while files are at v1.44",
               isinstance(value, Refused) and "\n  files at v1.44: 5," in "\n" + text, text)
        # The move done but for the exclusion: the files left at v1.44 retired, every vector file taken.
        check_upstream.self_write(base, {p: None for p, h in headers.items() if h.pin == "v1.44" and p !=
                                         "src/NanoQL/Code.cs"})
        captured(do_vectors, fresh, ["tests/vectors"], root=base)
        value, text = captured(do_move, old, new, "--close", root=base)
        expect("move --close: refused while a moving: exclusion is left",
               isinstance(value, Refused) and "moving: exclusions" in text and "files at" not in text, text)
        check_upstream.self_write(base, {ROUTES: json.dumps({"routes": {}, "exclusions": {}}) + "\n"})
        value, text = captured(do_move, old, new, "--close", root=base)
        expect("move --close: accepted, previousPin removed",
               value == 0 and "previousPin" not in sources.load_table(base), text)
    print(f"self-test: {sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


def main(argv):
    # A header's copyright lines quote names such as "Jäckel": written as UTF-8, they paste into a source file whole.
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    if argv == ["--self-test"]:
        return self_test()
    try:
        if len(argv) >= 3 and argv[0] == "map":
            rest = argv[3:]
            out = log_args = None
            while rest:
                if rest[0] == "--out" and len(rest) >= 2:
                    out, rest = rest[1], rest[2:]
                elif rest[0] == "--log" and len(rest) >= 4:
                    log_args, rest = rest[1:4], rest[4:]
                else:
                    raise IndexError
            do_map(argv[1], argv[2], out, log_args)
            return 0
        if len(argv) >= 4 and argv[0] == "move" and argv[3] in ("--open", "--units", "--close"):
            units = argv[4:]
            if (argv[3] == "--units") != bool(units):
                raise IndexError
            return do_move(argv[1], argv[2], argv[3], units)
        if len(argv) == 2 and argv[0] == "census":
            return census(argv[1])
        if len(argv) >= 3 and argv[0] == "header":
            return header(argv[1], argv[2:])
        if len(argv) >= 2 and argv[0] == "vectors":
            take = argv[3:] if len(argv) >= 4 and argv[2] == "--take" else []
            if len(argv) > 2 and not take:
                raise IndexError
            return do_vectors(argv[1], take)
    except IndexError:
        pass
    except Refused as e:
        print(f"upstream-diff: refused: {e}")
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
# REUSE-IgnoreEnd
