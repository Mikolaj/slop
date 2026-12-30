#!/usr/bin/env python3
"""Rewrite the prose of commits or of a document, and check that nothing else
changed.

Usage: python3 tools/prose-pass.py setup [-C REPO] BASE..TIP DIR [N...]
       python3 tools/prose-pass.py check DIR [--width COLUMNS]
       python3 tools/prose-pass.py doc OLD NEW
       python3 tools/prose-pass.py fill FILE START END [COLUMNS]
       python3 tools/prose-pass.py --self-test

docs/prose-pass.md is the style, the procedure and the readers' brief;
this is its mechanical half.

setup makes DIR, which must not exist, for the commits N of the range,
counted from 1 at the oldest, or for all of them. DIR/msg/N.old and N.new
are the message, and DIR/tree/N/PATH is each text file that commit N adds
or changes, as it is in that commit. The writer edits N.new and the files
under tree/ in place. DIR/batch has the repository and the commits' hashes,
so check compares with these commits even after the branch has moved.

check prints FAIL for

  - a line that the commit did not add, changed, or a line inserted away
    from those it added;
  - code that differs once comments are taken out: codeonly.py's readers for
    Haskell, C, Cmm and cabal, and for Python (.py and GHC's .T) its syntax
    tree without docstrings; and a fenced block of a Markdown file;
  - an issue, a merge request, a hash or a link that is gone or new;
  - a line over 80 columns (--width), or 72 in a message, a tab, a trailing
    blank or a character outside Basic Latin, unless the old text has it;
  - a Haskell comment that becomes a haddock or stops being one;
  - in a message: its subject, its trailers, its table rows, and a paragraph
    indented by four columns or more;

and "look:" for what the writer has to settle by reading: a figure, a flag,
a code name, a quotation or the title of a Note that is gone or new,
a citation of a Note broken over two lines, and a file for whose comments
there is no reader, whose diff is then read by eye. After these come the
counts before and after: words, possessives, the words that CLAUDE.md asks
to avoid, and sentences of more than 45 words. The last line is ALL PASS
or the number of FAILs. No check can tell whether a sentence still says
the same: that takes a reader.

doc compares two versions of a Markdown document, such as the body of an issue
or a merge request, section by section. Issues, figures, names and the like
and the characters are judged as by check, without a width. Beside these it
prints FAIL for a heading, a fenced block or a <details> or <summary> line that
differs and for an unpaired backtick, and "look:" for a table row that differs,
for a first person and for a dollar sign outside backticks, which GitLab can
read as mathematics.

fill refills lines START to END of FILE, one paragraph or bullet of a comment
or a message, to COLUMNS (80), by `par`. It reads the prefix off the lines,
keeps "Note [...]" and a label with its issue number on one line, and prints
the result. A whole message is wrapped by tools/commit-wrap.py instead, and
a Markdown document by wrap80.

Exit 0 when nothing fails, 1 when something does, 2 on a usage error or when
git, par or a file cannot be read.
"""

import ast
import collections
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import codeonly  # noqa: E402
import common  # noqa: E402
import tokdiff  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'commit_wrap', os.path.join(HERE, 'commit-wrap.py'))
commit_wrap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(commit_wrap)

MESSAGE_WIDTH, LONG = 72, 45
PYTHON = ('.py', '.T')
# An issue or a merge request by its word, as GHC's commit messages have it.
NAMED = re.compile(r'\b(?:ISSUE|MR|PR) [#!]?\d+')
NOTE = re.compile(r'\b(?:Note|Wrinkle) \[[^]]*\]')
QUOTE = re.compile(r'"([^"]{3,})"')
OVERUSED = re.compile(r'\b(?:own|whole|itself|alone|nothing|hence|thus|nor)\b',
                      re.I)
POSSESSIVE = re.compile(r"\w(?:'s|s') (?=\w)")
CONTRACTION = re.compile(r"\b(?:it|that|there|here|what|let|who)'s ", re.I)
FIRST = re.compile(r'\b(?:I|we|our|us|my)\b')
HADDOCK = re.compile(r'\s*-- ?([|^$*])')
# The classes of tokdiff.tokens that no rewrite changes, and their names.
HARD = {'L': 'links', 'H': 'hashes', 'I': 'issues'}
SOFT = {'N': 'figures', 'F': 'flags', 'B': 'code names', 'C': 'code names'}


class Usage(Exception):
    pass


class Report:
    def __init__(self):
        self.lines, self.failures = [], 0

    def fail(self, *a):
        self.failures += 1
        self.lines.append('FAIL ' + ' '.join(map(str, a)))

    def look(self, *a):
        self.lines.append('look: ' + ' '.join(map(str, a)))

    def say(self, line):
        self.lines.append(line)

    def end(self):
        self.say(f'{self.failures} FAIL' if self.failures else 'ALL PASS')
        return self.lines, 1 if self.failures else 0


# --- what a text says that no rewrite may change

def tokens(text):
    """{class: the set of its tokens}, a class as HARD, SOFT, NAMED, NOTE
    and QUOTE have it."""
    out = collections.defaultdict(set)
    for m in NAMED.findall(text):
        out['issues'].add(m)
    text = NAMED.sub(' ', text)
    for m in NOTE.findall(text):
        out['Notes'].add(m)
    for m in QUOTE.findall(text):
        out['quotations'].add(' '.join(m.split()))
    for t in tokdiff.tokens(text):
        out[HARD.get(t[0]) or SOFT[t[0]]].add(t[2:])
    return out


def compare_tokens(rep, where, old, new):
    a, b = tokens(old), tokens(new)
    for what in sorted(set(a) | set(b)):
        gone, fresh = sorted(a[what] - b[what]), sorted(b[what] - a[what])
        if gone or fresh:
            (rep.fail if what in HARD.values() else rep.look)(
                where, what, 'gone:', gone, 'new:', fresh)


def counts(text):
    """(words, possessives, overused words, long sentences)."""
    sentences = [s for p in re.split(r'\n\s*\n|\n(?=\s*[-*] )', text)
                 for s in re.split(r'(?<=[.:;?!])\s+', p)]
    return (len(text.split()),
            len(POSSESSIVE.findall(text)) - len(CONTRACTION.findall(text)),
            len(OVERUSED.findall(text)),
            sum(len(s.split()) > LONG for s in sentences))


def compare_counts(rep, where, old, new):
    a, b = counts(old), counts(new)
    rep.say(f'{where}: words {a[0]} -> {b[0]}; possessives {a[1]} -> {b[1]};'
            f' overused {a[2]} -> {b[2]};'
            f' over {LONG} words {a[3]} -> {b[3]}')


def bad_characters(rep, where, lines, old, width):
    """LINES is [(number, line)] of the changed lines, OLD the old text."""
    before, letters = set(old.split('\n')), set(old)
    for n, line in lines:
        if line in before:
            continue
        if width and len(line) > width:
            rep.fail(where, f'line {n}: over {width} columns')
        if line != line.rstrip() or '\t' in line and '\t' not in letters:
            rep.fail(where, f'line {n}: a tab or a trailing blank')
        odd = sorted({c for c in line if not c.isascii()} - letters)
        if odd:
            rep.fail(where, f'line {n}: not Basic Latin:', odd)


# --- a commit message

def message_parts(msg):
    """(subject, body, trailers)."""
    subject, _, rest = msg.rstrip('\n').partition('\n')
    head, sep, last = rest.rstrip('\n').rpartition('\n\n')
    if sep and commit_wrap.trailers(last):
        return subject, head.strip('\n'), last
    return subject, rest.strip('\n'), ''


def fixed_lines(body):
    """The table rows, and the paragraphs indented by four or more."""
    out = []
    for p in body.split('\n\n'):
        lines = p.split('\n')
        out += lines if all(ln.startswith('    ') for ln in lines) else \
            [ln for ln in lines if ln.startswith('|')]
    return out


def check_message(rep, n, old, new):
    where = f'message {n}'
    (sa, a, ta), (sb, b, tb) = message_parts(old), message_parts(new)
    if sa != sb:
        rep.fail(where, 'the subject changed')
    if ta != tb:
        rep.fail(where, 'the trailers changed')
    if fixed_lines(a) != fixed_lines(b):
        rep.fail(where, 'a table or an indented block changed')
    lines = new.rstrip('\n').split('\n')
    bad_characters(rep, where, list(enumerate(lines, 1)), old, MESSAGE_WIDTH)
    compare_tokens(rep, where, ' '.join(a.split()), ' '.join(b.split()))
    compare_counts(rep, where, a, b)


# --- a file of a commit

def python_code(text):
    """The syntax tree of TEXT without its docstrings, printed."""
    tree = ast.parse(text)
    for node in ast.walk(tree):
        body = getattr(node, 'body', None)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)) and body and \
                isinstance(body[0], ast.Expr) and \
                isinstance(body[0].value, ast.Constant) and \
                isinstance(body[0].value.value, str):
            node.body = body[1:]
    return ast.dump(tree)


def code_kind(path, old, new):
    """codeonly.kind's answer, a Python file read here."""
    if path.endswith(PYTHON):
        try:
            return 'comments' if python_code(old) == python_code(new) \
                else 'code'
        except SyntaxError:
            return 'unread'
    return codeonly.kind(path, old, new)


def comment_text(lines):
    """LINES without the comment marks at their heads, a blank one kept."""
    return '\n'.join(re.sub(r'^\s*(?:--+|//|#+|/\*+|\*/?(?= |$))?\s?[|^]?\s*',
                            '', ln) for ln in lines)


def check_file(rep, n, path, old, new, added):
    """ADDED: the numbers, from 0, of the lines of OLD that the commit adds."""
    where = f'{n} {path}'
    a, b = old.split('\n'), new.split('\n')
    changed, kept = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, a, b, False).get_opcodes():
        if tag == 'equal':
            kept += [j1 + i - i1 for i in range(i1, i2) if i in added]
            continue
        changed += range(j1, j2)
        out = [i for i in range(i1, i2) if i not in added]
        if out:
            rep.fail(where, f'line {out[0] + 1} of the old text changed, which'
                     f' the commit does not add: {a[out[0]][:60]!r}')
        elif i1 == i2 and not {i1 - 1, i1} & added:
            rep.fail(where, f'line {j1 + 1} inserted away from the lines that'
                     ' the commit adds')
    lines = [(j + 1, b[j]) for j in changed]
    bad_characters(rep, where, lines, old, rep.width)
    kind = code_kind(path, old, new)
    if kind in ('code', 'layout'):
        rep.fail(where, 'the code changed' if kind == 'code' else
                 'white space among the code changed')
    elif kind == 'unread':
        rep.look(where, 'no reader for the comments of this file: read its'
                 ' diff')
    elif path.endswith('.md') and \
            [s[1] for s in sections(old)] != [s[1] for s in sections(new)]:
        rep.fail(where, 'a fenced block changed, or went to another section')
    if path.endswith(codeonly.HASKELL):
        marks = [collections.Counter(
            m[1] for ln in t if (m := HADDOCK.match(ln))) for t in (a, b)]
        if marks[0] != marks[1]:
            rep.fail(where, 'a comment became a haddock, or stopped being'
                     ' one:', dict(marks[0]), '->', dict(marks[1]))
    for j, ln in lines:
        if re.search(r'\b(?:Note|Wrinkle)(?: \[[^]]*)?$|\b[Ss]ee$', ln) and \
                re.match(r'\W*(?:Note )?\[?\w[^]]*\]', b[j] if j < len(b)
                         else ''):
            rep.look(where, f'line {j}: a citation of a Note over two lines')
    x = comment_text(a[i] for i in sorted(added) if i < len(a))
    y = comment_text(b[j] for j in sorted(kept + changed))
    join = [re.sub(r'\n(?!\n)', ' ', t) for t in (x, y)]
    compare_tokens(rep, where, *join)
    compare_counts(rep, where, x, y)


# --- a batch

def git(repo, *args):
    return common.git_out(repo, *args, error=Usage)


def old_text(repo, rev, path):
    return git(repo, 'show', f'{rev}:{path}')


def commit_files(repo, rev):
    """The files that REV adds or changes against its first parent, or adds
    where it is the first commit; a submodule is none."""
    out = git(repo, 'diff-tree', '-r', '-m', '--first-parent', '--root',
              '--no-commit-id', '--no-renames', '--diff-filter=AMT', '-z', rev)
    rows = out.split('\0')
    return [p for meta, p in zip(rows[::2], rows[1::2])
            if meta.split()[1] != '160000']


def added_lines(repo, rev, path):
    out = set()
    patch = git(repo, 'diff-tree', '-p', '-m', '--first-parent', '--root',
                '-U0', '--no-renames', '--no-commit-id', '--no-color',
                '--no-ext-diff', rev, '--', path)
    for m in re.finditer(r'(?m)^@@ -\S+ \+(\d+)(?:,(\d+))? @@', patch):
        start, count = int(m[1]), int(m[2] or 1)
        out |= set(range(start - 1, start - 1 + count))
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8', errors='surrogateescape',
              newline='') as f:
        f.write(text)


def read(path):
    with open(path, encoding='utf-8', errors='surrogateescape',
              newline='') as f:
        return f.read()


def setup(argv):
    repo = '.'
    if argv[:1] == ['-C']:
        repo, argv = (argv + [''])[1], argv[2:]
    if len(argv) < 2 or '..' not in argv[0] or \
            not all(x.isdigit() for x in argv[2:]):
        raise Usage('want BASE..TIP, a directory and numbers')
    rng, d, chosen = argv[0], argv[1], [int(x) for x in argv[2:]]
    if os.path.exists(d):
        raise Usage(f'{d} exists')
    revs = git(repo, 'rev-list', '--reverse', '--topo-order', rng).split()
    chosen = chosen or list(range(1, len(revs) + 1))
    if not revs or min(chosen) < 1 or max(chosen) > len(revs):
        raise Usage(f'the range has {len(revs)} commits')
    batch = {'repo': os.path.abspath(git(repo, 'rev-parse',
                                         '--show-toplevel').rstrip('\n')),
             'commits': {str(n): revs[n - 1] for n in chosen}}
    lines = []
    for n in chosen:
        rev = revs[n - 1]
        msg = git(repo, 'log', '-1', '--format=%B', rev).rstrip('\n') + '\n'
        write(f'{d}/msg/{n}.old', msg)
        write(f'{d}/msg/{n}.new', msg)
        paths = []
        for p in commit_files(repo, rev):
            text = old_text(repo, rev, p)
            if '\0' not in text:
                write(f'{d}/tree/{n}/{p}', text)
                paths.append(p)
        lines.append(f'{n} {rev[:10]} {msg.splitlines()[0]}'
                     f' ({len(msg.split())} words)')
        lines += [f'    {p}' for p in paths]
    write(f'{d}/batch', json.dumps(batch, indent=1) + '\n')
    return lines, 0


def check(argv):
    width = 80
    if '--width' in argv:
        k = argv.index('--width')
        if not (argv + [''])[k + 1].isdigit():
            raise Usage('--width wants a number')
        width, argv = int(argv[k + 1]), argv[:k] + argv[k + 2:]
    if len(argv) != 1:
        raise Usage('want a directory')
    d = argv[0]
    batch = json.loads(read(f'{d}/batch'))
    repo, rep = batch['repo'], Report()
    rep.width = width
    for n, rev in batch['commits'].items():
        old = read(f'{d}/msg/{n}.old')
        check_message(rep, n, old, read(f'{d}/msg/{n}.new'))
        root = f'{d}/tree/{n}'
        there = {os.path.relpath(os.path.join(r, f), root)
                 for r, _, fs in os.walk(root) for f in fs}
        for p in sorted(there - set(commit_files(repo, rev))):
            rep.fail(f'{n} {p}: no file of the commit')
        for p in commit_files(repo, rev):
            text = old_text(repo, rev, p)
            if '\0' in text:
                continue
            if p not in there:
                rep.fail(f'{n} {p}: gone from the batch')
            elif (new := read(f'{root}/{p}')) != text:
                check_file(rep, n, p, text, new, added_lines(repo, rev, p))
    return rep.end()


# --- a document

def sections(text):
    """[(heading, fenced blocks, details lines, table rows, prose)]."""
    out, block = [['the top', [], [], [], []]], []
    for line, kind, info in common.fence_scan(text.split('\n')):
        cur = out[-1]
        if kind == 'open':
            block = [info]
        elif kind == 'in':
            block.append(line)
        if kind == 'close':
            cur[1].append('\n'.join(block))
            block = []
        elif kind is None:
            if common.ATX_HEADING.match(line):
                out.append([line.strip(), [], [], [], []])
            elif re.match(r'\s*</?(?:details|summary)', line):
                cur[2].append(line)
            elif line.lstrip().startswith('|'):
                cur[3].append(line)
            else:
                cur[4].append(line)
    if block:
        out[-1][1].append('\n'.join(block))
    return out


def doc(argv):
    if len(argv) != 2:
        raise Usage('want OLD and NEW')
    old, new = read(argv[0]), read(argv[1])
    rep = Report()
    a, b = sections(old), sections(new)
    if [s[0] for s in a] != [s[0] for s in b]:
        rep.fail('the headings differ:',
                 [x for x in difflib.ndiff([s[0] for s in a],
                                           [s[0] for s in b])
                  if x[0] in '+-'])
        return rep.end()
    plain = re.compile(r'`[^`]*`')
    for (head, fa, da, ta, pa), (_, fb, db, tb, pb) in zip(a, b):
        where = head[:50]
        if fa != fb:
            rep.fail(where, 'a fenced block changed, moved or went:', len(fa),
                     '->', len(fb))
        if da != db:
            rep.fail(where, 'the <details> or <summary> lines differ')
        if ta != tb:
            rep.look(where, 'a table differs')
        x, y = '\n'.join(pa), '\n'.join(pb)
        bad_characters(rep, where, list(enumerate(pb, 1)), old, None)
        for p in re.split(r'\n\s*\n|\n(?=\s*[-*] )', y):
            q = plain.sub('', p)
            if '`' in q:
                rep.fail(where, 'an unpaired backtick:', repr(p[:60]))
            if '$' in q and p not in x:
                rep.look(where, 'a dollar sign outside backticks:',
                         repr(p[:60]))
            if FIRST.search(QUOTE.sub('', q)) and p not in x:
                rep.look(where, 'a first person:', repr(p[:60]))
        compare_tokens(rep, where, '\n'.join(pa + ta), '\n'.join(pb + tb))
        compare_counts(rep, where, x, y)
    return rep.end()


# --- one paragraph

KEEP = re.compile(r'\(?(?:[Ss]ee )?(?:also )?(?:Note|Wrinkle) \[[^]]*\]'
                  r'|\b(?:BUG|WIP|TODO)(?: (?:BUG|WIP|TODO))*(?: [#!]\d+)?:?'
                  r'|\b(?:ISSUE|MR|PR) [#!]?\d+')
MARK = re.compile(r'\s*(?:(?:--|//|#)(?: [|^])?| \*(?= ))?\s*')
BULLET = re.compile(r'(?:[-*+]|\d+[.)]) +')
PARINIT = "rTbgqR B=.,?'_A_a_@ Q=_s>|"


def fill(argv):
    if not 3 <= len(argv) <= 4 or not all(x.isdigit() for x in argv[1:]):
        raise Usage('want FILE, START, END and perhaps COLUMNS')
    path, start, end = argv[0], int(argv[1]), int(argv[2])
    columns = int(argv[3]) if len(argv) == 4 else 80
    lines = read(path).split('\n')
    par = lines[start - 1:end]
    if not 1 <= start <= end <= len(lines) or \
            any(not MARK.sub('', ln, count=1) for ln in par):
        raise Usage('START to END has to be a paragraph without a blank line')
    mark = MARK.match(par[0])[0]
    bullet = BULLET.match(par[0][len(mark):])
    first = mark + (bullet[0] if bullet else '')
    sign = re.match(r'\s*(?:--|//|#| \*(?= ))?', mark)[0]
    rest = sign + ' ' * (len(first) - len(sign))
    if len(par) > 1 and not bullet:
        rest = MARK.match(par[1])[0]
    words = ' '.join(' '.join([par[0][len(first):]] + [
        MARK.sub('', ln, count=1) for ln in par[1:]]).split())
    joined = KEEP.sub(lambda m: m[0].replace(' ', '\x7f'), words)
    try:
        r = subprocess.run(['par', str(columns - len(rest))],
                           input=joined + '\n', capture_output=True, text=True,
                           env=dict(os.environ, PARINIT=PARINIT))
    except OSError as e:
        raise Usage(f'par: {e}')
    out = r.stdout.replace('\x7f', ' ').rstrip('\n').split('\n')
    if r.returncode or ' '.join(' '.join(out).split()) != words:
        raise Usage(f'par lost words: {r.stderr.strip()}')
    out = [(rest if k else first) + ln for k, ln in enumerate(out)]
    lines[start - 1:end] = out
    write(path, '\n'.join(lines))
    return out, 0


COMMANDS = {'setup': setup, 'check': check, 'doc': doc, 'fill': fill}


def run(argv):
    if not argv or argv[0] not in COMMANDS:
        raise Usage('want setup, check, doc or fill')
    return COMMANDS[argv[0]](argv[1:])


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    try:
        out, rc = run(argv)
    except (Usage, OSError, ValueError) as e:
        print(f'prose-pass: {e}', file=sys.stderr)
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    print('\n'.join(out))
    return rc


# --- self-test

HS_OLD = '''module A where
-- An old comment that the commit leaves.
f :: Int -> Int
f x = x + 1  -- the old end
'''
HS_NEW = '''module A where
-- An old comment that the commit leaves.
-- | Adds 2, under -fadd, as Note [Adding] says (#12345): x's own successor's
-- successor, the "next but one", 81ad0cf1f1 having had it so.
f :: Int -> Int
f x = x + 2  -- the old end

{- Note [Adding]
~~~~~~~~~~~~~~~~
We add. -}
'''
PY = '''def f(x):
    """The old text."""
    return x  # as given
'''
MSG = '''Add two in place of one

The parent's f added 1, and so its callers' sums were wrong, ISSUE 777
having been about it.

| suite | change |
| nofib | -1.5%  |

    f 1 == 3

* A caller, g, is as it was with -O0.

Assisted-by: Claude Opus 5.6
'''
# (what, file under DIR, old text, new text, what check has to print)
PLANTS = [
    ('a good rewrite', 'tree/1/A.hs',
     "as Note [Adding] says (#12345): x's own successor's\n-- successor, the",
     'see Note [Adding] (#12345). This is the\n-- successor of the successor,'
     ' the', 'ALL PASS'),
    ('code', 'tree/1/A.hs', 'x + 2', 'x + 3', 'the code changed'),
    ('layout', 'tree/1/A.hs', 'x + 2', 'x  + 2', 'white space among the code'),
    ('an old line', 'tree/1/A.hs', 'commit leaves', 'commit left',
     'which the commit does not add'),
    ('an insertion', 'tree/1/A.hs', 'module A where\n',
     'module A where\n-- New.\n', 'inserted away from'),
    ('an issue', 'tree/1/A.hs', '#12345', '#12354',
     "issues gone: ['#12345'] new: ['#12354']"),
    ('a hash', 'tree/1/A.hs', '81ad0cf1f1', '81ad0cf1f2', 'hashes gone'),
    ('a haddock', 'tree/1/A.hs', '-- | Adds', '-- Adds', 'became a haddock'),
    ('a width', 'tree/1/A.hs', 'We add.', 'We add' + ' it' * 26 + '.',
     'over 80 columns'),
    ('a dash', 'tree/1/A.hs', 'We add.', 'We add \u2014 it.',
     'not Basic Latin'),
    ('a figure', 'tree/1/A.hs', 'Adds 2', 'Adds 3', 'figures gone'),
    ('a flag', 'tree/1/A.hs', '-fadd', '-fsub', 'flags gone'),
    ('a quotation', 'tree/1/A.hs', 'next but one', 'one but next',
     'quotations gone'),
    ('a split citation', 'tree/1/A.hs', 'as Note [Adding] says',
     'as Note\n-- [Adding] says', 'over two lines'),
    ('a docstring', 'tree/1/b.py', 'The old text.', 'A better text.',
     'ALL PASS'),
    ('Python code', 'tree/1/b.py', 'return x', 'return -x',
     'the code changed'),
    ('no reader', 'tree/1/c.sh', 'the old', 'the new', 'no reader for'),
    ('a block of a document', 'tree/1/r.md', 'f = 1', 'f = 2',
     'a fenced block'),
    ('a stray file', 'tree/1/d.txt', None, 'x\n', 'no file of the commit'),
    ('a missing file', 'tree/1/c.sh', None, None, 'gone from the batch'),
    ('a good message', 'msg/1.new',
     "The parent's f added 1, and so its callers' sums were wrong, ISSUE 777"
     '\nhaving been about it.', 'Before, f added 1, and the sums of its'
     ' callers were wrong (ISSUE 777).', 'ALL PASS'),
    ('a subject', 'msg/1.new', 'in place of', 'instead of', 'the subject'),
    ('a trailer', 'msg/1.new', 'Opus 5.6', 'Opus 5.5', 'the trailers'),
    ('a message table', 'msg/1.new', '-1.5% ', '-1.4% ',
     'a table or an indented'),
    ('a block', 'msg/1.new', 'f 1 == 3', 'f 1 == 4', 'a table or an indented'),
    ('a named issue', 'msg/1.new', 'ISSUE 777', 'ISSUE 778',
     "issues gone: ['ISSUE 777'] new: ['ISSUE 778']"),
    ('a message width', 'msg/1.new', 'with -O0.', 'with -O0' + ' x' * 25 + '.',
     'over 72 columns'),
]
LOOKS = {'a figure', 'a flag', 'a quotation', 'a split citation', 'no reader',
         'a table', 'a first person', 'a dollar'}
DOC = '''Intro with `f`, see [the Note](https://x.org/a).

## One

It's our f's result, 5 in all.

```hs
f = 1
```

<details>
| a | 1 |
</details>
'''
DOC_PLANTS = [
    ('a good rewrite', "It's our f's result, 5 in all.",
     'The result of f is 5 in all.', 'ALL PASS'),
    ('a heading', '## One', '## Two', 'the headings differ'),
    ('a block', 'f = 1', 'f = 2', 'a fenced block'),
    ('details', '<details>\n', '<details open>\n', '<details> or'),
    ('a link', 'x.org/a', 'x.org/b', 'links gone'),
    ('a backtick', '`f`', '`f', 'an unpaired backtick'),
    ('a table', '| 1 |', '| 2 |', 'a table differs'),
    ('a first person', '5 in all', '5, as we saw', 'a first person'),
    ('a dollar', '5 in all', '$5 in all', 'a dollar sign'),
]
FILLS = [
    ('-- One two three four five six seven eight nine ten, see Note [A long'
     '\n-- title here] in B.', 40,
     '-- One two three four five\n-- six seven eight nine ten,\n'
     '-- see Note [A long title here] in B.'),
    ('  * one two three four five\n    six seven', 20,
     '  * one two three\n    four five six\n    seven'),
]


def missed(what, want, out, rc):
    """Whether OUT and RC are not what the plant WHAT has to give: WANT on a
    line of its kind and no other FAIL."""
    fails = [ln for ln in out if ln.startswith('FAIL')]
    if want == 'ALL PASS':
        return bool(fails or rc or out[-1] != want)
    if what in LOOKS:
        return bool(fails or rc) or not any(
            want in ln for ln in out if ln.startswith('look:'))
    return len(fails) != 1 or want not in fails[0] or rc != 1


def self_test():
    failures = []
    with tempfile.TemporaryDirectory() as t:
        repo = os.path.join(t, 'repo')
        os.mkdir(repo)
        common.scratch_repo(repo)
        for files, msg in (({'A.hs': HS_OLD}, 'Begin\n'),
                           ({'A.hs': HS_NEW, 'b.py': PY, 'bin': 'x\0y',
                             'c.sh': '# the old\necho\n', 'r.md': DOC},
                            MSG)):
            for p, text in files.items():
                write(os.path.join(repo, p), text)
            git(repo, 'add', '-A')
            git(repo, 'commit', '-q', '-m', msg)
        good = os.path.join(t, 'good')
        run(['setup', '-C', repo, 'HEAD~1..HEAD', good])
        out, rc = run(['check', good])
        if (out[-1], rc) != ('ALL PASS', 0):
            failures.append(f'an untouched batch gave {out}, exit {rc}')
        if os.path.exists(good + '/tree/1/bin'):
            failures.append('a binary file in the batch')
        try:
            run(['setup', '-C', repo, 'HEAD~1..HEAD', good])
            failures.append('an existing directory not refused')
        except Usage:
            pass
        for what, path, a, b, want in PLANTS:
            f = os.path.join(good, path)
            keep = read(f) if os.path.exists(f) else None
            if a is not None:
                if keep.count(a) != 1:
                    failures.append(f'{what}: the plant has no place')
                write(f, keep.replace(a, b))
            elif b is not None:
                write(f, b)
            else:
                os.remove(f)
            out, rc = run(['check', good])
            if missed(what, want, out, rc):
                failures.append(f'{what}: wanted {want!r}, got {out}')
            os.remove(f) if keep is None else write(f, keep)
        x, y = os.path.join(t, 'x.md'), os.path.join(t, 'y.md')
        write(x, DOC)
        for what, a, b, want in DOC_PLANTS:
            write(y, DOC.replace(a, b, 1))
            out, rc = run(['doc', x, y])
            if DOC.count(a) < 1 or missed(what, want, out, rc):
                failures.append(f'document, {what}: wanted {want!r},'
                                f' got {out}')
        for text, columns, want in FILLS:
            write(x, 'a\n\n' + text + '\n\nb\n')
            run(['fill', x, '3', str(3 + text.count('\n')), str(columns)])
            if read(x) != 'a\n\n' + want + '\n\nb\n':
                failures.append(f'fill gave {read(x)!r}')
    got = counts("The cat's own tail, the dogs' tails: it's thus.\n\n"
                 + 'w ' * 46)
    if got != (55, 2, 2, 1):
        failures.append(f'the counts are {got}')
    for f in failures:
        print('FAIL ' + f)
    print(f'prose-pass self-test: {len(failures)} failures')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
