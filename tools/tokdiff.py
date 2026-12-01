#!/usr/bin/env python3
"""The figures, hashes, names and links a rewrite of a text added or removed.

Usage: python3 tools/tokdiff.py OLD NEW
       python3 tools/tokdiff.py OLD_DIR NEW_DIR [FILE...]
       python3 tools/tokdiff.py --self-test

Each text is read as a multiset of tokens, and each token whose count differs
between the two is printed with the difference, under its file's name:

  B  a backticked span, `chooseFreeReg` or `-O2`;
  L  a link's target, inline or a reference definition's;
  H  a hash: 7 to 40 hex digits, a digit and a letter among them;
  N  a figure: any other word holding a digit, whatever letters, signs
     or units stand around the digits, as x1.4115, -O1, T3294, fr50, +0.381%,
     2026-12-01 and ghc-t504, its trailing punctuation and 's dropped;
  I  an issue or merge request, #28128 or !16891;
  F  a flag outside backticks, -fcmm-static-pred or --procs;
  C  a camel-case name outside backticks, loopInfo or ManyBasicBlocks.

Backticked spans and links are read first and taken out of the text, so
a figure inside one counts once, as part of it. Two directories compare
each FILE under both, or with none every file either holds, a file one side
lacks named so. This is the comparison a fresh writer's rewrite of a draft owes
before it replaces the draft (~/.claude/main-session-1.md): what a rewrite
may not change is its facts, and a fact it changed or dropped shows here
as a token gone. A swap, two tokens trading places as in fr50 against fr51
reversed, leaves every count as it was and shows nowhere: read the paragraphs
holding figures that were reordered.

Exit 0 when no count differs, 1 when one does, 2 on a usage error or a file
that cannot be read.
"""

import collections
import os
import re
import sys
import tempfile

BACKTICK = re.compile(r'`[^`\n]+`')
LINK = re.compile(r'\]\(([^)\s]+)[^)]*\)|^ {0,3}\[[^\]]+\]:\s*(\S+)', re.M)
ISSUE = re.compile(r'(?<![\w&])[#!]\d{3,6}\b')
HASH = re.compile(r'(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}')
WORD = re.compile(r'[^\s()\[\]{}<>"`,;:]*\d[^\s()\[\]{}<>"`,;:]*')
FLAG = re.compile(r'(?<![\w`-])--?[a-zA-Z][\w-]*[\w]')
CAMEL = re.compile(r'\b(?:[a-z]+[A-Z]|[A-Z][a-z]+[A-Z])[A-Za-z0-9_]*\b')


def tokens(text):
    c = collections.Counter()
    for m in BACKTICK.findall(text):
        c['B ' + m] += 1
    text = BACKTICK.sub(' ', text)
    for a, b in LINK.findall(text):
        c['L ' + (a or b)] += 1
    text = LINK.sub(' ', text)
    for m in ISSUE.findall(text):
        c['I ' + m] += 1
    text = ISSUE.sub(' ', text)
    for m in WORD.findall(text):
        w = re.sub(r"'s$", '', m).rstrip('.!?\'').lstrip('\'')
        if w:
            c[('H ' if HASH.fullmatch(w) else 'N ') + w] += 1
    for m in FLAG.findall(text):
        if not re.search(r'\d', m):
            c['F ' + m] += 1
    for m in CAMEL.findall(text):
        if not re.search(r'\d', m):
            c['C ' + m] += 1
    return c


def compare(a, b):
    """[(token, count in b minus count in a)] where the two differ."""
    ta, tb = tokens(a), tokens(b)
    return [(k, tb[k] - ta[k]) for k in sorted(set(ta) | set(tb))
            if ta[k] != tb[k]]


def read(path):
    with open(path, encoding='utf-8', errors='surrogateescape') as f:
        return f.read()


def files_under(root):
    return {os.path.relpath(os.path.join(d, f), root)
            for d, _, fs in os.walk(root) for f in fs}


def run(argv):
    """(output lines, exit status)."""
    if len(argv) < 2:
        raise ValueError('want OLD and NEW')
    old, new, names = argv[0], argv[1], argv[2:]
    if os.path.isdir(old) != os.path.isdir(new) or \
            (names and not os.path.isdir(old)):
        raise ValueError('want two files, or two directories')
    if os.path.isdir(old):
        pairs = sorted(names or (files_under(old) | files_under(new)))
        pairs = [(n, os.path.join(old, n), os.path.join(new, n))
                 for n in pairs]
    else:
        pairs = [(new, old, new)]
    out, differ = [], 0
    for name, a, b in pairs:
        ha, hb = os.path.exists(a), os.path.exists(b)
        if not (ha and hb):
            out.append(f'== {name}: only in {"OLD" if ha else "NEW"}')
            differ += 1
            continue
        d = compare(read(a), read(b))
        if d:
            differ += 1
            out.append(f'== {name}')
            out += [f'  {v:+d} {k}' for k, v in d]
    return out, 1 if differ else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    try:
        out, rc = run(argv)
    except (ValueError, OSError) as e:
        print(f'tokdiff: {e}', file=sys.stderr)
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    if out:
        print('\n'.join(out))
    return rc


OLD = ('At the tip the 49 changed modules cost x1.4115 by the stage-1'
       ' compiler; fr50 against fr51 at -O1, T3294 up 2.5%, commit'
       ' 5f30e2bb58, `chooseFreeReg`, #28128, MR 16891, union rose +0.381%.\n'
       'The words effaced and deadbeef stay; loopInfo is quadratic under'
       ' -fcmm-static-pred, see [the Note](https://x.org/a#L3) and [r].\n\n'
       '[r]: https://x.org/b\n')
NEW = ('At the tip the 49 changed modules cost x1.4511 by the stage-1'
       ' compiler; fr51 against fr50 at -O2, T3249 up 2.5%, commit'
       ' 5f30e2bb58, `chooseFreeRegs`, #28129, MR 16891, union rose +0.318%.\n'
       'The words effaced and deadbeef stay; loopInfos is quadratic under'
       ' -fcmm-static-predict, see [the Note](https://x.org/a#L4) and [r].\n\n'
       '[r]: https://x.org/c\n')
# tokdiff-01: every change but the percentage's was missed, the figures
# carrying a letter before their digits.
WANT = [
    ('B `chooseFreeReg`', -1), ('B `chooseFreeRegs`', 1),
    ('C loopInfo', -1), ('C loopInfos', 1),
    ('F -fcmm-static-pred', -1), ('F -fcmm-static-predict', 1),
    ('I #28128', -1), ('I #28129', 1),
    ('L https://x.org/a#L3', -1), ('L https://x.org/a#L4', 1),
    ('L https://x.org/b', -1), ('L https://x.org/c', 1),
    ('N +0.318%', 1), ('N +0.381%', -1), ('N -O1', -1), ('N -O2', 1),
    ('N T3249', 1), ('N T3294', -1), ('N x1.4115', -1), ('N x1.4511', 1),
]


def self_test():
    failures = []
    got = compare(OLD, NEW)
    if got != WANT:
        failures.append(f'the planted rewrite gave {got}')
    if compare(OLD, OLD.replace('fr50 against fr51', 'fr51 against fr50')):
        failures.append('a swap counted, which the docstring says it is not')
    t = tokens('A hash 5f30e2bb58, a number 1234567, the word effaced, and'
               ' `-O2 5` in backticks, with 9462.1. ending a sentence and'
               " section 1.8's bullet.")
    want = {'H 5f30e2bb58': 1, 'N 1234567': 1, 'B `-O2 5`': 1, 'N 9462.1': 1,
            'N 1.8': 1}
    if dict(t) != want:
        failures.append(f'the token classes gave {dict(t)}')
    with tempfile.TemporaryDirectory() as d:
        for side, files in (('a', {'x.md': OLD, 'same.md': OLD,
                                   'gone.md': ''}),
                            ('b', {'x.md': NEW, 'same.md': OLD,
                                   'sub/new.md': ''})):
            for p, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(d, side, p)),
                            exist_ok=True)
                with open(os.path.join(d, side, p), 'w') as f:
                    f.write(text)
        out, rc = run([os.path.join(d, 'a'), os.path.join(d, 'b')])
        heads = [ln for ln in out if ln.startswith('==')]
        if heads != ['== gone.md: only in OLD', '== sub/new.md: only in NEW',
                     '== x.md'] or rc != 1:
            failures.append(f'two directories gave {heads}, exit {rc}')
        out, rc = run([os.path.join(d, 'a'), os.path.join(d, 'b'), 'same.md'])
        if (out, rc) != ([], 0):
            failures.append(f'one unchanged file gave {out}, exit {rc}')
        try:
            run([os.path.join(d, 'a'), os.path.join(d, 'b', 'x.md')])
            failures.append('a directory against a file not refused')
        except ValueError:
            pass
    for f in failures:
        print('FAIL ' + f)
    print(f'tokdiff self-test: {len(failures)} failures')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
