#!/usr/bin/env python3
"""Whether what differs between two revisions is code, or only comments.

Usage: python3 tools/codeonly.py [-C REPO] A B [-- PATHSPEC...]
       python3 tools/codeonly.py [-C REPO] OLD_BASE..OLD_TIP NEW_BASE..NEW_TIP
           [-- PATHSPEC...]
       python3 tools/codeonly.py --self-test

Every path whose content differs between revisions A and B, under PATHSPEC
where one is given (a rename read as a deletion and an addition), is printed
with its kind:

  code      it differs once comments are removed and every run of white
            space is read as one space;
  layout    it differs only in white space among its code, line breaks
            included, which Haskell's layout rule can read as code;
  comments  only comments, trailing blanks or blank lines differ;
  doc       a document: .md, .rst, .txt, .adoc;
  unread    no reader for its kind, not text (a submodule's commit among
            them), or a block comment still open at its end, the reader
            having lost step;
  added, deleted  one revision alone holds it.

Comments are read as the language writes them: Haskell's (.hs, .hs-boot,
.hsc, .y, .x) nested {- -} and the -- line comment whose dashes neither
follow nor precede an operator's symbol, so `-->` and `|--` stay code, with
{-# #-} pragmas, string literals and character literals kept as code,
a string ending at its line's end unless a gap continues it, so that a stray
quote, as an Alex escape \" is, loses step for one line and not for the rest
of the file, and a prime after a name read as part of it, and so is a .h
file holding Haskell for CPP to include, as GHC's compiler/CodeGen.Platform.h
does, known by a line that opens with a type signature, `name :: `; C's
and Cmm's (.c, .h, .cmm) /* */ and //, outside string and character
literals; and cabal's (.cabal, .cabal.in, cabal.project*) whole-line --.

Given two ranges, the commits of each are paired by position and every pair's
two trees are compared, each line prefixed with the pair's number; the ranges
must hold as many commits. That is the check that a rewrite of a branch, a
fold of comment fixes say, changed no code at any commit; whether it changed
anything else, messages, order or the commits' patches, is
tools/rewrite-check.py's.

Exit 0 when every path is comments or doc, 1 when any is code, layout,
unread, added or deleted, 2 on a usage error or a revision git cannot read.
"""

import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

HASKELL = ('.hs', '.hs-boot', '.hsc', '.y', '.x')
C_LIKE = ('.c', '.h', '.cmm')
# A line of Haskell that no C or Cmm header has: a type signature.
HASKELL_SIG = re.compile(r"^[a-z_][A-Za-z0-9_']* +:: ", re.M)
DOC = ('.md', '.rst', '.txt', '.adoc')
SYM = set('!#$%&*+./<=>?@\\^|-~:')
# A character literal: an escape (\', \\, \n, \x41, \SOH, \^A) or one
# character; a quote that starts none is a promotion or a Template Haskell
# name quote, and stays.
CHAR = re.compile(r"'(?:\\'|\\[^'\n]{1,9}|[^\\'\n])'")
FAIL = 'fail'


class Usage(Exception):
    pass


class Unclosed(Exception):
    """A block comment still open at the end of the text: the reader has
    lost step with the language, and what follows is unread."""


def strip_haskell(s):
    """S with its comments removed: a block comment becomes one space and
    the line breaks inside it, a line comment nothing."""
    out, i, n, depth = [], 0, len(s), 0
    while i < n:
        if depth:
            if s.startswith('{-', i):
                depth, i = depth + 1, i + 2
            elif s.startswith('-}', i):
                depth, i = depth - 1, i + 2
                if not depth:
                    out.append(' ')
            else:
                if s[i] == '\n':
                    out.append('\n')
                i += 1
            continue
        c = s[i]
        if s.startswith('{-#', i):
            j = s.find('#-}', i + 3)
            j = n if j < 0 else j + 3
            out.append(s[i:j])
            i = j
        elif s.startswith('{-', i):
            depth, i = 1, i + 2
        elif c == '"':
            j = i + 1
            while j < n and s[j] not in '"\n':
                if s[j] == '\\' and j + 1 < n and s[j + 1].isspace():
                    # a gap: a backslash, white space, a backslash
                    j += 1
                    while j < n and s[j].isspace():
                        j += 1
                    j += 1
                else:
                    j += 2 if s[j] == '\\' else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif c == "'":
            m = None
            if not (i and (s[i - 1].isalnum() or s[i - 1] in "_'")):
                m = CHAR.match(s, i)
            j = m.end() if m else i + 1
            out.append(s[i:j])
            i = j
        elif s.startswith('--', i) and not (i and s[i - 1] in SYM):
            j = i
            while j < n and s[j] == '-':
                j += 1
            if j < n and s[j] in SYM:
                out.append(s[i:j])
                i = j
            else:
                k = s.find('\n', j)
                i = n if k < 0 else k
        else:
            out.append(c)
            i += 1
    if depth:
        raise Unclosed
    return ''.join(out)


def strip_c(s):
    """S with C's /* */ and // comments removed, outside string and
    character literals: a block comment becomes one space and its line
    breaks."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if s.startswith('/*', i):
            j = s.find('*/', i + 2)
            if j < 0:
                raise Unclosed
            j += 2
            out.append(' ' + '\n' * s.count('\n', i, j))
            i = j
        elif s.startswith('//', i):
            k = s.find('\n', i)
            i = n if k < 0 else k
        elif c in '"\'':
            j = i + 1
            while j < n and s[j] not in (c, '\n'):
                j += 2 if s[j] == '\\' else 1
            out.append(s[i:j + 1])
            i = j + 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def strip_cabal(s):
    return '\n'.join(l for l in s.split('\n')
                     if not l.lstrip().startswith('--'))


def reader(path, a='', b=''):
    """The comment stripper for PATH, A and B its two texts."""
    base = os.path.basename(path)
    if path.endswith(HASKELL):
        return strip_haskell
    if path.endswith('.h') and (HASKELL_SIG.search(a) or
                                HASKELL_SIG.search(b)):
        return strip_haskell
    if path.endswith(C_LIKE):
        return strip_c
    if path.endswith(('.cabal', '.cabal.in')) or \
            base.startswith('cabal.project'):
        return strip_cabal
    return None


def code_lines(text):
    """The non-blank lines, trailing blanks removed."""
    return [l.rstrip() for l in text.split('\n') if l.strip()]


def kind(path, a, b):
    """The kind of PATH, A and B its contents (None where absent)."""
    if path.endswith(DOC):
        return 'doc'
    if a is None and b is None:
        return 'unread'
    if a is None or b is None:
        return 'added' if a is None else 'deleted'
    strip = reader(path, a, b)
    if strip is None or '\x00' in a or '\x00' in b:
        return 'unread'
    try:
        x, y = code_lines(strip(a)), code_lines(strip(b))
    except Unclosed:
        return 'unread'
    if x == y:
        return 'comments'
    if [l.split() for l in x] == [l.split() for l in y] or \
            ' '.join(x).split() == ' '.join(y).split():
        return 'layout'
    return 'code'


def show(repo, rev, path):
    try:
        return common.git_out(repo, 'show', f'{rev}:{path}', error=Usage)
    except Usage:
        return None


def compare(repo, a, b, spec):
    """[(kind, path)] of what differs between revisions A and B."""
    names = common.git_out(repo, 'diff', '--no-renames', '--name-only', a, b,
                           '--', *spec, error=Usage).split('\n')
    return [(kind(p, show(repo, a, p), show(repo, b, p)), p)
            for p in names if p]


def commits(repo, rng):
    return common.git_out(repo, 'rev-list', '--reverse', '--topo-order', rng,
                          error=Usage).split()


def run(argv):
    """(output lines, exit status)."""
    repo, args = '.', list(argv)
    if args[:1] == ['-C']:
        if len(args) < 2:
            raise Usage('-C wants a directory')
        repo, args = args[1], args[2:]
    spec = []
    if '--' in args:
        k = args.index('--')
        args, spec = args[:k], args[k + 1:]
    if len(args) != 2 or any(x.startswith('-') for x in args):
        raise Usage('want two revisions or two ranges')
    if ('..' in args[0]) != ('..' in args[1]):
        raise Usage('want two revisions or two ranges, not one of each')
    if '..' in args[0]:
        old, new = commits(repo, args[0]), commits(repo, args[1])
        if not old or len(old) != len(new):
            raise Usage(f'the ranges hold {len(old)} and {len(new)} commits')
        pairs = list(zip(old, new))
    else:
        for r in args:
            common.git_out(repo, 'rev-parse', '--verify', r + '^{commit}',
                           error=Usage)
        pairs = [tuple(args)]
    out, counts = [], {}
    for k, (a, b) in enumerate(pairs, 1):
        pre = f'{k:3} ' if len(pairs) > 1 or '..' in args[0] else ''
        for t, p in compare(repo, a, b, spec):
            counts[t] = counts.get(t, 0) + 1
            out.append(f'{pre}{t:9} {p}')
    bad = sum(v for t, v in counts.items() if t not in ('comments', 'doc'))
    out.append(f'{sum(counts.values())} paths differ'
               + ''.join(f', {counts[t]} {t}' for t in sorted(counts))
               + ('' if len(pairs) == 1 else f' over {len(pairs)} pairs'))
    return out, 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0 if argv else 2
    try:
        out, rc = run(argv)
    except Usage as e:
        print(f'codeonly: {e}', file=sys.stderr)
        return 2
    print('\n'.join(out))
    return rc


# The self-test's cases: path, the text at the base, the text after, the kind.
CASES = [
    ('A.hs', 'f x = x + 1  -- adds one\n', 'f x = x + 1  -- adds ONE\n',
     'comments'),
    ('B.hs', 'a --> b = a\nr = 1 --> 2\n', 'a --> b = b\nr = 1 --> 2\n',
     'code'),
    ('B2.hs', 'x = a |-- b\n', 'x = a |-- c\n', 'code'),
    ('C.hs', '{-# INLINE f #-}\nf x = x\n', '{-# NOINLINE f #-}\nf x = x\n',
     'code'),
    ('D.hs', 's = "a -- b"\n', 's = "a -- c"\n', 'code'),
    ('E.hs', '{- outer {- inner -} still -}\ne = 1\n',
     '{- outer {- inner -} STILL\n  over two lines -}\ne = 1\n', 'comments'),
    ('G.hs', '-- | doc one\ng = 2\n', '-- | doc TWO\n\n-- more\ng = 2\n',
     'comments'),
    ('H.hs', 'a = "{-"\nb = 1\n', 'a = "{-"\nb = 2\n', 'code'),
    ('I.hs', "f '\"' = 1 -- c\ng = 2\n", "f '\"' = 1 -- d\ng = 3\n", 'code'),
    ('J.hs', "f x' = x' -- a\n", "f x' = x' -- b\n", 'comments'),
    ('K.hs', 's = "a\\\n  \\b -- c"\n', 's = "a\\\n  \\b -- d"\n', 'code'),
    ('L.hs', 'f = g\n  where g = 1\n', 'f = g\n    where g = 1\n', 'layout'),
    ('M.hs', "c = '\\'' -- x\n", "c = '\\'' -- y\n", 'comments'),
    # codeonly-02: a stray quote, an Alex escape, ran a string past the line,
    # its close the quote before {-, whose comment ran to the end.
    ('N.x', '@q = \\"\nx = "{-"\ny = 1\n', '@q = \\"\nx = "{-"\ny = 2\n',
     'code'),
    ('O.hs', '{- unclosed\nx = 1\n', '{- unclosed\nx = 2\n', 'unread'),
    ('x.c', 'int x; /* c one */\nint y; // c two\n',
     'int x; /* c ONE\n   more */\nint y; // c TWO\n', 'comments'),
    # codeonly-01: a // inside a C string was taken for a comment.
    ('y.c', 'const char *s = "a//b";\n', 'const char *s = "a//c";\n', 'code'),
    ('z.cmm', "w = 'a'; // c\n", "w = 'b'; // c\n", 'code'),
    # codeonly-03: a .h file of Haskell that CPP includes, as GHC's
    # compiler/CodeGen.Platform.h, read as C, so its -- comments were code.
    ('P.h', 'import M\nf :: Int\n-- c one\nf = 1\n',
     'import M\nf :: Int\n-- c TWO\nf = 1\n', 'comments'),
    # A C or Cmm header with a Cmm import and no signature stays C.
    ('Q.h', 'import CLOSURE stg_x;\n// c one\n',
     'import CLOSURE stg_x;\n// c TWO\n', 'comments'),
    ('p.cabal', '-- c one\nname: p\n', '-- c two\nname: p\n', 'comments'),
    ('q.cabal', 'name: p\n', 'name: q\n', 'code'),
    ('g.cabal.in', '-- c @X@\nname: g\n', '-- d @X@\nname: g\n', 'comments'),
    ('r.md', 'one\n', 'two\n', 'doc'),
    ('s.S', 'nop # a\n', 'nop # b\n', 'unread'),
    ('t.hs', 'x = 1\x00\n', 'x = 1\x00 -- b\n', 'unread'),
    ('gone.hs', 'x = 1\n', None, 'deleted'),
    ('new.hs', None, 'x = 1\n', 'added'),
]


def self_test():
    failures = []

    def check(name, got, want):
        if got != want:
            failures.append(f'{name}: {got!r}, want {want!r}')

    def git(*args):
        common.git_out(d, *args)

    def commit(files, msg):
        for p, t in files.items():
            f = os.path.join(d, p)
            if t is None:
                if os.path.exists(f):
                    os.remove(f)
            else:
                os.makedirs(os.path.dirname(f), exist_ok=True)
                with open(f, 'w') as h:
                    h.write(t)
        git('add', '-A')
        git('commit', '-qm', msg)
        return common.git_out(d, 'rev-parse', 'HEAD').strip()

    with tempfile.TemporaryDirectory() as d:
        common.scratch_repo(d)
        b0 = commit({p: a for p, a, _, _ in CASES}, 'base')
        b1 = commit({p: b for p, _, b, _ in CASES}, 'after')
        out, rc = run(['-C', d, b0, b1])
        got = dict((l.split()[1], l.split()[0]) for l in out[:-1])
        for p, _, _, want in CASES:
            check(p, got.get(p), want)
        # A submodule's commit: git show reads it at neither revision.
        check('submodule', kind('sub', None, None), 'unread')
        check('two revisions exit', rc, 1)
        # Comments alone: exit 0, and a pathspec narrows the paths.
        out, rc = run(['-C', d, b0, b1, '--', 'A.hs', 'E.hs', 'r.md'])
        check('comments alone', (out[-1], rc),
              ('3 paths differ, 2 comments, 1 doc', 0))
        # Two ranges: b0..b1 against b0..b2, where b2 changes only comments
        # of b1's tree; pair 1 is b1 against b2.
        git('checkout', '-q', '-b', 'alt', b0)
        b2 = commit({p: (b if p != 'A.hs' else 'f x = x + 1  -- other\n')
                     for p, _, b, _ in CASES}, 'after, reworded')
        out, rc = run(['-C', d, f'{b0}..{b1}', f'{b0}..{b2}'])
        check('ranges', (out, rc),
              (['  1 comments  A.hs', '1 paths differ, 1 comments'], 0))
        b3 = commit({'A.hs': 'f x = x + 1  -- third\n'}, 'third')
        # Usage errors.
        for argv, name in ((['-C', d, b0], 'one revision'),
                           (['-C', d, b0, f'{b0}..{b1}'], 'mixed forms'),
                           (['-C', d, f'{b0}..{b1}', f'{b0}..{b3}'],
                            'unequal ranges'),
                           (['-C', d, f'{b1}..{b1}', f'{b1}..{b1}'],
                            'empty ranges'),
                           (['-C', d, b0, 'nosuchrev'], 'bad revision')):
            try:
                run(argv)
                failures.append(f'{name}: no usage error')
            except Usage:
                pass
    for f in failures:
        print('FAIL ' + f)
    print(f'codeonly self-test: {len(failures)} failures')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
