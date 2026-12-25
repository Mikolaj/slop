"""What several scripts under tools/ share, kept once so a fix lands once.

Imported by its neighbours, never run: each puts its own directory first on
sys.path, which running it does anyway and importing it by path does not.

chdir_root serves the checkers whose configuration is root-relative, the
root being the repository holding the documents named, since these tools
live in ~/slop/tools and serve every repository in ~/slop from outside;
repo_config reads that repository's settings for check-doc-refs.py and
check-plan-citations.py, tools/check-doc-refs.config.py and its like;
require_readable the four that kept a copy of it each, check-doc-examples.py,
check-doc-refs.py, check-plan-citations.py and heading-outline.py;
lines_backwards serves plan-check.py and ctx-size.py, which look for the
newest entries of transcripts; and fence_scan those that must tell fenced
code from prose: check-doc-examples.py, check-doc-refs.py, check-doc-wrap.py,
heading-outline.py and check-plan-citations.py. The first four once kept a
fence tracker each, and each tracker was fixed for the same defects separately
(check-doc-refs-05, check-doc-wrap-06, heading-outline-03), one of them never
(check-doc-examples-06). headings returns a document's headings, ATX and
Setext, for heading-outline.py and check-doc-refs.py, and blocks tells its
indented code from prose, measured from the content of the innermost list item,
for check-doc-refs.py and check-doc-wrap.py: each had a reader of its own,
and each lacked a case another had (heading-outline-07, check-doc-refs-14,
check-doc-wrap-11).

bucket sorts a profile's functions into the collector's, the RTS's with
libc's, and the program's own, and zdecode and demangle make a GHC symbol
readable, all three from Simon Jakobi's cgwork.py, for compile-cost.py and
cg-read.py.

The criterion reader serves ab-time.py and bench-baseline.py, which each
read a `--json` collection's regressions against the iteration count;
horde-ad's check-conv-bench-props.py keeps a copy of it, CI checking
that repository out alone. A file that is not such a collection raises
CriterionError, which each turns into its own exit 2, the run not having
happened; so does an estimate that is not a finite number, criterion writing
a NaN as null. measured_env is the environment of a cachegrind-per-call.py
run, the RTS clock stopped.

GIT_LOCATION and git_env serve the git calls that must not run in a
repository the caller set: check-doc-refs.py's, check-plan-citations.py's
into a foreign clone, loop-offsets.py's, pragma-calls.py's,
rewrite-check.py's and rewrite-fold.py's, which name theirs by -C, and
those of the self-tests that build a scratch one, check-doc-wrap.py's,
check-plan-citations.py's and pragma-calls.py's among them. git_out makes
the calls of rewrite-check.py and rewrite-fold.py, and scratch_repo the
scratch repository of check-doc-wrap.py's and check-plan-citations.py's
self-tests. github_repo returns the OWNER/REPO a remote names on GitHub,
by which check-doc-refs.py and check-plan-citations.py tell this
repository's links from others', and unwrapped puts a document's
paragraphs on one line each for both, a phrase a line break splits being
otherwise unread (check-plan-citations-16, -17).

table, chain and harness find the processes of a Claude Code session, and
read and args_of what /proc says of each, for stall-watch.py and
session-limits.py.
"""

import glob
import json
import math
import os
import re
import subprocess
import sys

# Git's location variables. `git -C dir` does not override GIT_DIR, so a git
# call made with one inherited answers for whatever repository the caller
# had set (rewrite-check-13, rewrite-fold-03).
GIT_LOCATION = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES")


def git_env(**extra):
    """The environment with git's location variables removed, and EXTRA
    set."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION}
    env.update(extra)
    return env


def git_out(repo, *args, stdin=None, env=None, error=RuntimeError):
    """git's output in REPO, its bytes kept: decoded with surrogateescape,
    where text mode turned CR LF into LF (rewrite-check-12, rewrite-fold-02)
    and raised on a byte that is not UTF-8 (rewrite-check-10); git_env's
    environment, with ENV set. A git that cannot run, or fails, raises
    ERROR saying so."""
    try:
        r = subprocess.run(
            ["git", "-C", repo] + list(args), capture_output=True,
            input=None if stdin is None
            else stdin.encode("utf-8", "surrogateescape"),
            env=git_env(**(env or {})))
    except OSError as e:
        raise error(f"git {' '.join(args)}: {e}")
    if r.returncode != 0:
        raise error(f"git {' '.join(args)}: "
                    + r.stderr.decode("utf-8", "replace").strip())
    return r.stdout.decode("utf-8", "surrogateescape")


def scratch_repo(where="."):
    """Make WHERE a git repository a self-test can commit to whatever the
    user's configuration: an identity set, and signing off."""
    for args in (["init", "-q"], ["config", "user.email", "t@t"],
                 ["config", "user.name", "t"],
                 ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", "-C", where] + args, check=True,
                       capture_output=True, env=git_env())


def github_repo(remote):
    """OWNER/REPO, lower-cased, of the GitHub repository REMOTE names; None
    when that remote is absent or not on GitHub."""
    # answered dropped-status: a failed lookup prints no URL, which matches
    # nothing, and each caller handles the None that follows
    url = subprocess.run(["git", "remote", "get-url", remote],
                         capture_output=True, text=True).stdout.strip()
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return m.group(1).lower() if m else None


def unwrapped(text):
    """(the document with each paragraph on one line, via `wrap80 --unwrap`,
    whether wrap80 ran).

    Shelled out to rather than reimplemented, so that what counts as a
    paragraph here is what counts as one everywhere else: the formatter that
    writes these documents is the only definition worth having. Without
    wrap80 the text is returned as it came, which loses nothing that a
    line-based read did not already lose -- so a caller degrades to that
    read and says so rather than failing.
    """
    try:
        return subprocess.run(["wrap80", "--unwrap"], input=text, text=True,
                              capture_output=True, check=True).stdout, True
    except (OSError, subprocess.CalledProcessError):
        return text, False


# A fence: three or more backticks or tildes, indented at most three spaces;
# four make the line indented code (check-doc-wrap-08).
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")


def toplevel(where="."):
    """The toplevel of the repository holding the directory WHERE, or ""
    outside one or with no git to ask."""
    # answered dropped-status: an empty top is the failure, and each caller
    # tests it
    try:
        return subprocess.run(["git", "-C", where, "rev-parse",
                               "--show-toplevel"],
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def chdir_root(paths=(), outside=False):
    """Run from the repository root whatever the cwd -- the configuration's
    paths are root-relative -- and return PATHS rebased to it. The root is
    the repository holding the documents named, else the cwd's: these tools
    live in ~/slop/tools and serve every repository inside it, so the cwd
    says nothing about which one a document is in. Documents in two
    repositories exit 2, a root being one configuration. Outside a
    repository, or with no git to ask, exit 2, the run not happening: where
    nothing moved, check-plan-citations failed each citation of a repository
    file as unresolved, and check-doc-refs under --without-siblings resolved
    no path and exited 0 (check-plan-citations-12, check-doc-refs-12). With
    OUTSIDE, for a checker whose verdict needs no repository, nothing moves
    there instead."""
    tops = {t for t in (toplevel(os.path.dirname(os.path.abspath(p)))
                        for p in paths) if t}
    if len(tops) > 1:
        print("the documents named sit in %d repositories (%s), and a run"
              " reads one repository's settings: check each apart"
              % (len(tops), ", ".join(sorted(tops))), file=sys.stderr)
        sys.exit(2)
    top = tops.pop() if tops else toplevel()
    if not top:
        if outside:
            return list(paths)
        print("not inside a git repository, or no git on PATH; the paths"
              " this checker reads are root-relative, so nothing was checked",
              file=sys.stderr)
        sys.exit(2)
    paths = [os.path.relpath(os.path.abspath(p), top) for p in paths]
    os.chdir(top)
    return paths


# A repository's settings for a checker here, root-relative: the checker's
# per-repo block as it stood in the checker before the tools left the
# repositories, assignments of upper-case names, comments and all.
CONFIG_FILE = os.path.join("tools", "%s.config.py")


def repo_config(checker, defaults):
    """DEFAULTS, with the upper-case names the root's CONFIG_FILE for
    CHECKER assigns over them; DEFAULTS alone where there is no such file.
    Run after chdir_root. A file that cannot be run, or a name DEFAULTS
    does not have, exits 2: a misspelt setting would otherwise leave its
    default switched on without a word."""
    path = CONFIG_FILE % checker
    if not os.path.exists(path):
        return dict(defaults)
    ns = {}
    try:
        with open(path, encoding="utf-8") as f:
            exec(compile(f.read(), path, "exec"), ns)
    except Exception as e:
        print(f"{path} cannot be run ({type(e).__name__}: {e}), so nothing"
              f" was checked", file=sys.stderr)
        sys.exit(2)
    got = {k: v for k, v in ns.items() if k.isupper()}
    unknown = sorted(set(got) - set(defaults))
    if unknown:
        print(f"{path} sets {', '.join(unknown)}, which {checker} does not"
              f" have; nothing was checked", file=sys.stderr)
        sys.exit(2)
    return {**defaults, **got}


def require_there(paths):
    """Exit 2 where one of PATHS is no file, reading none of them: what
    require_readable asks of a file too large to read whole."""
    for p in paths:
        if not os.path.isfile(p):
            print(f"no such document: {p}", file=sys.stderr)
            sys.exit(2)


def lines_backwards(path, block=1 << 20):
    """The lines of PATH as bytes, the last first, read from its end BLOCK
    bytes at a time and no further than the caller goes. For a transcript,
    whose newest entries are its last ones and which can be gigabytes
    long."""
    with open(path, "rb") as fh:
        pos = fh.seek(0, 2)
        held = []
        while pos > 0:
            n = min(block, pos)
            pos -= n
            fh.seek(pos)
            parts = fh.read(n).split(b"\n")
            if len(parts) > 1:
                yield parts[-1] + b"".join(reversed(held))
                yield from reversed(parts[1:-1])
                held = []
            held.append(parts[0])
        yield b"".join(reversed(held))


def require_readable(paths):
    """Exit cleanly on a mistyped name, or a document that is not UTF-8,
    rather than with a traceback (check-doc-examples-08,
    check-doc-refs-11, check-plan-citations-11, heading-outline-06).

    Exit 2 means the run did not happen, as distinct from 1, which means
    it ran and found something.
    """
    for p in paths:
        require_there([p])
        try:
            with open(p, encoding="utf-8") as fh:
                fh.read()
        except UnicodeDecodeError as e:
            print(f"not UTF-8: {p} ({e})", file=sys.stderr)
            sys.exit(2)


def fence_scan(lines):
    """Each line of a Markdown document with its place in fenced code, as
    (line, kind, info). kind is "open" or "close" on a fence line, "in" on
    a line inside a block, which comes with the opening fence's indentation
    removed, and None outside; info is the opening fence's info string.

    CommonMark's rules: a block closes only on a fence of the same
    character at least as long with nothing after it, so a backtick fence
    shown inside a tilde block is content; a backtick fence's info string
    holds no backtick; and a block never closed runs to the end."""
    fence = indent = info = None
    for line in lines:
        m = FENCE.match(line)
        if fence is None:
            if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
                fence, indent, info = (m.group(2), len(m.group(1)),
                                       m.group(3).strip())
                yield line, "open", info
            else:
                yield line, None, None
        elif (m and m.group(2)[0] == fence[0]
              and len(m.group(2)) >= len(fence) and not m.group(3).strip()):
            fence = None
            yield line, "close", info
        else:
            yield re.sub(r"^ {0,%d}" % indent, "", line), "in", info


# A heading as CommonMark and GitHub take it: an ATX line indented at most
# three spaces, a closing run of `#` dropped only after a space; or a Setext
# underline of `=` or `-` under a line of paragraph text, which no heading,
# list item, blank line, fence or fenced line is.
ATX_HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
SETEXT = re.compile(r" {0,3}(=+|-+)[ \t]*$")
# A list item's marker and the spaces after it, its end the item's content
# column; behind five spaces or more the content starts after one, the rest
# opening code inside the item.
LIST_ITEM = re.compile(r" *(?:[-*+]|\d{1,9}[.)])(?: {1,4}(?! )| |$)")


def headings(lines):
    """[(index, level, text)] of the headings of a Markdown document's
    lines, a Setext heading indexed by its text's line. heading-outline
    took no ATX heading indented and check-doc-refs no Setext one, each
    with a reader of its own (heading-outline-07, check-doc-refs-14)."""
    out, prev = [], None
    for i, (line, kind, _) in enumerate(fence_scan(lines)):
        if kind:
            prev = None    # neither a fence nor its contents underlines
            continue
        atx, under = ATX_HEADING.match(line), SETEXT.match(line)
        if atx:
            out.append((i, len(atx.group(1)), atx.group(2) or ""))
        elif under and prev is not None:
            out.append((prev, 1 if under.group(1)[0] == "=" else 2,
                        lines[prev].strip()))
        prev = (i if line.strip() and not atx and not under
                and not LIST_ITEM.match(line) else None)
    return out


def blocks(lines):
    """Each line of a Markdown document as (line, kind, starts): kind is
    fence_scan's on a fence or a fenced line, "code" on a line of an
    indented code block and None elsewhere; starts says the line continues
    no paragraph, the line before it being blank, a heading, a fence line
    or code, or there being none.

    An indented block is taken as CommonMark takes one: four or more
    columns past the content of the innermost list item open there, after
    a blank line, a heading or more such code, never continuing a
    paragraph. Taken at four columns from the margin, a list item's
    paragraph was read as code (check-doc-refs-13, check-doc-wrap-11)."""
    # items: the content columns of the open list items, innermost last;
    # para: the line before continues a paragraph; code: it is code.
    items, para, code = [], False, False
    for line, kind, _ in fence_scan(lines):
        starts = not para
        if kind is not None:
            para = code = False
        elif not line.strip():
            para = False
        else:
            flat = line.expandtabs(4)
            ind = len(flat) - len(flat.lstrip(" "))
            if ind >= (items[-1] if items else 0) + 4 and (code or not para):
                code, kind = True, "code"
            else:
                code = False
                # A marker, a heading or a paragraph's first line closes the
                # items it is not inside; a heading continues no paragraph.
                m = LIST_ITEM.match(flat)
                heading = ATX_HEADING.match(flat)
                if m or heading or not para:
                    while items and items[-1] > ind:
                        items.pop()
                if m:
                    items.append(m.end())
                para = not heading
        yield line, kind, starts


class CriterionError(ValueError):
    """A file that is not a usable criterion --json collection."""


def finite(v):
    """Is v a number, neither NaN nor infinite?"""
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v))


def criterion_reports(path):
    """[(name, regressions, report)] of the criterion --json collection at
    path, regressions mapping each fitted responder to its regression."""
    try:
        with open(path) as f:
            reports = json.load(f)[2]
        if not isinstance(reports, list):
            raise TypeError("the third element is not a list of reports")
    except (OSError, ValueError, LookupError, TypeError) as e:
        raise CriterionError(f"{path}: not a readable criterion --json"
                             f" collection ({type(e).__name__}: {e})")
    out = []
    for r in reports:
        try:
            name = r["reportName"]
            regs = {g["regResponder"]: g
                    for g in r["reportAnalysis"]["anRegress"]}
        except (KeyError, TypeError) as e:
            raise CriterionError(f"{path}: a report without {e} is not"
                                 f" criterion's")
        out.append((name, regs, r))
    return out


def estimate(path, name, reg, *keys):
    """reg[keys[0]][keys[1]]... of benchmark name's regression, a finite
    number; CriterionError naming what is missing or what is there."""
    v = reg
    try:
        for k in keys:
            v = v[k]
    except (KeyError, TypeError) as e:
        # The regression's own fields, which a guard on the report does
        # not reach (bench-baseline-04, check-conv-bench-props-04).
        raise CriterionError(f"{path}: the regressions of {name} lack {e}")
    if not finite(v):
        raise CriterionError(f"{path}: {name} has {v!r} at"
                             f" {'/'.join(keys)}, not a finite number"
                             f" (criterion writes a NaN as null)")
    return v


def slope(path, name, reg):
    """The finite slope of a regression against the iteration count."""
    return estimate(path, name, reg, "regCoeffs", "iters", "estPoint")


def measured_env():
    """The environment of a measured run: the caller's, with -V0 last in
    GHCRTS."""
    return dict(os.environ,
                GHCRTS=(os.environ.get("GHCRTS", "") + " -V0").strip())

# --- The processes of a Claude Code session, for stall-watch.py and
# session-limits.py.

HARNESS = {'claude', 'node'}
TICK = os.sysconf('SC_CLK_TCK')
PAGE = os.sysconf('SC_PAGE_SIZE')


def read(path):
    """The file's text, '' where it cannot be read, as of a process gone. A
    process's name or arguments need not be UTF-8: the kernel cuts a name
    after 15 bytes, inside a letter too."""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


def table():
    """pid -> (parent, name, start, CPU seconds, resident bytes) of every
    process but the zombies."""
    out = {}
    for d in glob.glob('/proc/[0-9]*'):
        s = read(d + '/stat')
        if s:
            f = s[s.rindex(')') + 2:].split()
            if f[0] != 'Z':
                out[int(d[6:])] = (int(f[1]), s[s.index('(') + 1:s.rindex(')')],
                                   int(f[19]), (int(f[11]) + int(f[12])) / TICK,
                                   int(f[21]) * PAGE)
    return out


def chain(tab, pid):
    """The process and its ancestors, from it up."""
    out = []
    while pid in tab and pid not in out:
        out.append(pid)
        pid = tab[pid][0]
    return out


def harness(tab, pid):
    """The nearest ancestor that is the harness, None where there is none."""
    return next((p for p in chain(tab, pid)[1:] if tab[p][1] in HARNESS), None)


def args_of(pid):
    return ' '.join(read(f'/proc/{pid}/cmdline').replace('\0', ' ').split())


# --- GHC symbols in profiles: the buckets and the z-decoding of Simon
# Jakobi's cgwork.py, for compile-cost.py and cg-read.py:
# https://gist.github.com/sjakobi/eed39b23f41b06fc41337d137067bd8b

# The collector, the storage manager and the bookkeeping coupled to them.
GC = re.compile(
    r'evacuate|scavenge|GarbageCollect|todo_block|mark_root|markCAFs|markSRT'
    r'|push_scanned|popWSDeque|pushWSDeque|stealWSDeque|gcWorkerThread'
    r'|freeGroup|freeChain|allocGroup|allocBlock|allocNursery|allocLargeChunk'
    r'|alloc_mega_group|alloc_todo|resizeNurser|clearNursery|prepare_collected'
    r'|StablePtrTable|StableNameTable|rememberOldStable|gcStableName'
    r'|thunk_selector|threadPaused|nonmoving|update_remembered'
    r'|scheduleFinalizers|stat_end|getNumberOfProcessors'
    r'|notifyTodoBlock|scheduleDoGC|^schedule$|updateThunk|traverseWeakPtr'
    r'|calcNeeded|updateAdjacentFrames|gcThread|waitForGcThreads'
    r'|pruneSparkQueue|markCapability|tidyWeakList|getCurrentThreadCPUTime')
# The RTS's hand-written code, libc and the dynamic linker; unsymbolised code.
RTS_CODE = re.compile(
    r'^stg_|^__stg_|^\?\?\?$|^rts_|^dirty_|^newCAF|^pthread_'
    r'|^__memcpy|^__memset|^__memcmp|^_dl_|^_int_|^_dl'
    r'|do_lookup_x|check_match|dl_lookup|dl_relocate|dl_name_match'
    r'|^strcmp|^strlen|^strncmp|^memcmp|^malloc$|^free$|^calloc$|^realloc$'
    r'|clock_gettime|getMonotonicNSec')


def bucket(fn):
    return 'gc' if GC.search(fn) else 'rts' if RTS_CODE.search(fn) else 'comp'


_ZL = {'z': 'z', 'a': '&', 'b': '|', 'c': '^', 'd': '$', 'e': '=', 'g': '>',
       'h': '#', 'i': '.', 'l': '<', 'm': '-', 'n': '!', 'p': '+', 'q': "'",
       'r': '\\', 's': '/', 't': '*', 'u': '_', 'v': '%'}
_ZU = {'Z': 'Z', 'L': '(', 'R': ')', 'M': '[', 'N': ']', 'C': ':'}


def zdecode(s):
    """GHC's z-encoding undone (GHC.Utils.Encoding.zEncodeString)."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        d = s[i + 1] if i + 1 < n else ''
        if c in 'zZ' and d.isdigit():
            j = i + 1
            while j < n and s[j] in '0123456789abcdefABCDEF':
                j += 1
            if c == 'z' and j < n and s[j] == 'U':
                out.append(chr(int(s[i + 1:j], 16)))
                i = j + 1
                continue
            j = i + 1
            while j < n and s[j].isdigit():
                j += 1
            if c == 'Z' and j < n and s[j] in 'TH':
                a = int(s[i + 1:j])
                sep = ',' * (a - 1) if a else ''
                out.append(f'(#{sep}#)' if s[j] == 'H' else f'({sep})')
                i = j + 1
                continue
            out.append(c)
            i += 1
        elif c == 'z' and d in _ZL:
            out.append(_ZL[d])
            i += 2
        elif c == 'Z' and d in _ZU:
            out.append(_ZU[d])
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def demangle(s):
    """A GHC symbol as Module.name, its unit dropped; another symbol, one
    without an encoded `.`, as it is."""
    if 'zi' not in s:
        return s
    parts = s.split('_')
    if len(parts) < 3:
        return zdecode(s)
    return f'{zdecode(parts[1])}.{zdecode("_".join(parts[2:]))}'
