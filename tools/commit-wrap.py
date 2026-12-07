#!/usr/bin/env python3
"""A commit message with its body at `wrap80 -w 72`'s fixed point, its subject
and its trailer block left as they are.

Usage: python3 tools/commit-wrap.py [FILE]
       python3 tools/commit-wrap.py -i FILE...
       python3 tools/commit-wrap.py --check FILE...
       python3 tools/commit-wrap.py --self-test

A message is a subject line, a blank line, a body and a trailer block: its
last paragraph where each line of it is a trailer, `Token: value` as in
`Assisted-by: Claude Opus 5.5`, or a continuation indented under one. The
body alone goes through `wrap80 -w 72`, which leaves an indented block alone,
as GHC's `Metric Decrease:` and its indented test names; wrap80 pointed at the
whole message would wrap a long subject into two lines and join the trailer
block into prose. A subject alone, or a subject and trailers, comes back
as it was.

The message is read from FILE, or from stdin with none, and printed. With -i
each FILE is rewritten in place and its count of changed body lines printed;
with --check each FILE whose body is not at the fixed point is named, extra
blank lines after the subject or at the end not counted, and the exit is 1 if
any is. Exit 2 when wrap80 cannot run, or a message is empty or has no blank
line after its subject.
"""

import difflib
import re
import subprocess
import sys
import tempfile
import os

TRAILER = re.compile(r'[A-Za-z][A-Za-z0-9-]*: \S')


class Refused(Exception):
    pass


def trailers(par):
    lines = par.split('\n')
    return bool(TRAILER.match(lines[0])) and all(
        TRAILER.match(ln) or ln[:1] in (' ', '\t') for ln in lines[1:])


def wrap(msg):
    """(MSG with its body wrapped, the count of body lines changed)."""
    text = msg.rstrip('\n')
    if not text.strip():
        raise Refused('an empty message')
    subject, nl, rest = text.partition('\n')
    if not nl:
        return subject + '\n', 0
    if not rest.startswith('\n'):
        raise Refused('no blank line after the subject')
    rest = rest.lstrip('\n')
    body, tail = rest, ''
    head, sep, last = rest.rpartition('\n\n')
    if trailers(last):
        body, tail = (head if sep else ''), last
    elif not sep and trailers(rest):
        body, tail = '', rest
    if not body.strip():
        return subject + '\n\n' + tail + '\n', 0
    try:
        new = subprocess.run(['wrap80', '-w', '72'], input=body + '\n',
                             capture_output=True, text=True, check=True
                             ).stdout.rstrip('\n')
    except (OSError, subprocess.CalledProcessError) as e:
        raise Refused(f'wrap80: {e}')
    changed = sum(1 for ln in difflib.ndiff(body.split('\n'), new.split('\n'))
                  if ln[:1] in '+-')
    return (subject + '\n\n' + new + ('\n\n' + tail if tail else '') + '\n',
            changed)


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    mode = argv[0] if argv[:1] in (['-i'], ['--check']) else None
    files = argv[1:] if mode else argv
    if (mode and not files) or (not mode and len(files) > 1) or \
            any(f.startswith('-') for f in files):
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    try:
        if not files:
            sys.stdout.write(wrap(sys.stdin.read())[0])
            return 0
        bad = 0
        for f in files:
            with open(f) as h:
                old = h.read()
            new, n = wrap(old)
            if mode == '-i':
                if new != old:
                    with open(f, 'w') as h:
                        h.write(new)
                print(f'{f}: {n} body lines changed')
            elif mode == '--check':
                if n:
                    print(f'{f}: {n} body lines not at the fixed point')
                    bad = 1
            else:
                sys.stdout.write(new)
        return bad
    except (Refused, OSError) as e:
        print(f'commit-wrap: {e}', file=sys.stderr)
        return 2


LONG = ('The first paragraph of the body runs well past seventy-two columns'
        ' so that it has to be wrapped.')
WRAPPED = ('The first paragraph of the body runs well past seventy-two'
           ' columns\nso that it has to be wrapped.')
# A trailer past 72 columns, continued: prose wrapping would break it.
CONTINUED = ('Co-authored-by: Somebody Whose Name Runs Long Enough To Pass'
             ' Seventy-Two Columns <a@b>\n  and a continuation line')
SUBJECT = ('A subject longer than seventy-two columns stays on its one line,'
           ' as git wants it')


def self_test():
    cases = [
        ('body, Metric block, trailer',
         f'{SUBJECT}\n\n{LONG}\n\nMetric Decrease:\n    T3294\n    T12227\n\n'
         'Assisted-by: Claude Opus 5.5\n',
         f'{SUBJECT}\n\n{WRAPPED}\n\nMetric Decrease:\n    T3294\n    T12227\n'
         '\nAssisted-by: Claude Opus 5.5\n'),
        # commit-wrap-01: a trailer block not opening on Assisted-by was
        # refused, and a message with no body crashed.
        ('stacked trailers', f'S\n\n{LONG}\n\nReviewed-by: A <a@b>\n'
         'Assisted-by: Claude Opus 5.5\n',
         f'S\n\n{WRAPPED}\n\nReviewed-by: A <a@b>\nAssisted-by: Claude Opus'
         ' 5.5\n'),
        ('no body', 'S\n\nAssisted-by: Claude Opus 5.5\n',
         'S\n\nAssisted-by: Claude Opus 5.5\n'),
        ('subject alone', 'S\n', 'S\n'),
        ('no trailer', f'S\n\n{LONG}\n\nA last paragraph.\n',
         f'S\n\n{WRAPPED}\n\nA last paragraph.\n'),
        ('a continued trailer', f'S\n\n{LONG}\n\n{CONTINUED}\n',
         f'S\n\n{WRAPPED}\n\n{CONTINUED}\n'),
        ('already wrapped', f'S\n\n{WRAPPED}\n', f'S\n\n{WRAPPED}\n'),
    ]
    failures = []
    for name, msg, want in cases:
        try:
            got = wrap(msg)[0]
        except Refused as e:
            got = f'refused: {e}'
        if got != want:
            failures.append(f'{name}: {got!r}, want {want!r}')
    for name, msg in (('no blank line', 'S\nbody\n'), ('empty', '\n\n')):
        try:
            wrap(msg)
            failures.append(f'{name}: not refused')
        except Refused:
            pass
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 'msg')
        with open(f, 'w') as h:
            h.write(cases[0][1])
        rc1 = main(['--check', f])
        rc2 = main(['-i', f])
        rc3 = main(['--check', f])
        if (rc1, rc2, rc3) != (1, 0, 0) or open(f).read() != cases[0][2]:
            failures.append(f'--check, -i, --check exited {rc1}, {rc2}, {rc3}')
        # commit-wrap-02: a body at the fixed point failed --check where an
        # extra blank line ended the file, as git log --format=%B prints.
        with open(f, 'a') as h:
            h.write('\n')
        if main(['--check', f]) != 0:
            failures.append('--check named a body at the fixed point')
    for f in failures:
        print('FAIL ' + f)
    print(f'commit-wrap self-test: {len(failures)} failures')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
