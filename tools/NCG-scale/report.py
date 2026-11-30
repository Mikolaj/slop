#!/usr/bin/env python3
"""run.sh's lines compared with the base, the first label, per shape, level
and measure (bytes allocated, the compiler's instructions, assembly lines), N
ascending, each N double the one before.

Usage: python3 tools/NCG-scale/report.py OUT...
       python3 tools/NCG-scale/report.py --self-test

A row is judged by its increments, the cost from one N to the next, in which
a cost the same at every N (the compile's start-up, a fixed number of lines)
cancels: q, the label's increment over the base's at each doubling. A row
is flagged ORDER where q rises at every doubling and by 2% or more from
the first doubling to the last, and the label's extra increment (its increment
less the base's) rises at every doubling too: the label's cost then grows
faster in order than the base's, as N^2 against N. A row not so flagged is
flagged FACTOR where q is 1.01 or more at every doubling: the label's cost
per unit of N is a fixed share above the base's. A cost added to every N
is neither; a saving, q under 1, is neither, even where it shrinks toward 1
on a base growing faster than the saving does. The row prints the ratio
of the totals at each N and q at each doubling. An instr row is marked
"(collections)" where a line of its label or the base's, the eighth field being
the compile's collections, collected more than once: its instructions then
include the collector's work. A failed compile, run.sh's FAILED line, is printed
after the rows, and its label counts as named there; where a label has rows of
a shape and level but the base has fewer than two of its N, as where the base
failed, a "no ratio" line says at which N each has rows. "base^" is the base's
own growth exponent over the last doubling, so that the base's own super-linear
shapes are told apart: on chain, assembly grows about as N^1.9 and allocation as
N^2.4. The self-test replays the first scaling run's figures, in which mw's
code and compile cost on chain grow faster in order than the base's (q 2.11
to 3.17), as lf8's allocation on loops does (q 1.065 to 1.255), while lf8's
instructions on loops and on chain cost a fixed share more (q 1.030 to 1.101
and 1.021 to 1.036); and a label emitting a fixed number of assembly lines
fewer than the base, one costing a fixed number of instructions more, one
saving a linear amount on chain's quadratic allocation, and one within 0.3%
of the base at every N, none flagged."""
import math
import subprocess
import sys
import tempfile


def increments(v):
    """The cost from each N to the next."""
    return [y - x for x, y in zip(v, v[1:])]


def judge(b, lab):
    """'ORDER', 'FACTOR' or '', and q, for the base's and the label's figures
    at N ascending; q is None where the base's cost does not grow at every
    doubling, and no verdict is given on fewer than two doublings."""
    bi, li = increments(b), increments(lab)
    if len(bi) < 2 or any(x <= 0 for x in bi):
        return '', None
    q = [y / x for x, y in zip(bi, li)]
    extra = [y - x for x, y in zip(bi, li)]
    if (all(y > x for x, y in zip(q, q[1:])) and q[-1] >= q[0] * 1.02
            and all(y > x for x, y in zip(extra, extra[1:]))):
        return 'ORDER', q
    if all(x >= 1.01 for x in q):
        return 'FACTOR', q
    return '', q


def report(lines):
    """The report's lines, and the flagged rows: (label, shape, level,
    measure) to 'ORDER' or 'FACTOR'."""
    rows, labels, fails, gcs = {}, [], [], {}
    for line in lines:
        f = line.split()
        if not f or f[0] == 'scale':
            continue
        # a failed compile's label is a label too, so that a base failing
        # every compile is still the base
        if f[0] == 'FAILED' and len(f) > 1 and f[1] not in labels:
            labels.append(f[1])
        if f[0] == 'FAILED' or len(f) < 7:
            fails.append(line.rstrip())
            continue
        lab, shape, lev, n = f[0], f[1], f[2], int(f[3])
        if lab not in labels:
            labels.append(lab)
        rows[(lab, shape, lev, n)] = [int(x) for x in f[4:7]]
        if len(f) > 7 and f[7].isdigit():
            gcs[(lab, shape, lev, n)] = int(f[7])
    out, flagged = [], {}
    if not rows:
        return ['no rows'] + fails, flagged
    base = labels[0]
    keys = sorted({(s, v) for (_, s, v, _) in rows})
    allns = sorted({n for (_, _, _, n) in rows})
    for lab in labels[1:]:
        for shape, lev in keys:
            ns = sorted(n for (b, s, v, n) in rows
                        if (b, s, v) == (base, shape, lev)
                        and (lab, shape, lev, n) in rows)
            if len(ns) < 2:
                # where the base failed, a label's rows still show
                own = sorted(n for (b, s, v, n) in rows if (b, s, v) == (lab, shape, lev))
                theirs = sorted(n for (b, s, v, n) in rows if (b, s, v) == (base, shape, lev))
                if own:
                    out.append(f"       {lab:6} {shape:9} {lev} no ratio: rows at N = "
                               + ' '.join(map(str, own)) + ", the base's at "
                               + (' '.join(map(str, theirs)) or 'none'))
                continue
            for m, name in enumerate(('bytes', 'instr', 'asm')):
                bv = [rows[(base, shape, lev, n)][m] for n in ns]
                lv = [rows[(lab, shape, lev, n)][m] for n in ns]
                r = [y / x for x, y in zip(bv, lv)]
                exp = math.log(bv[-1] / bv[-2]) / math.log(ns[-1] / ns[-2])
                verdict, q = judge(bv, lv)
                if verdict:
                    flagged[(lab, shape, lev, name)] = verdict
                coll = name == 'instr' and any(
                    gcs.get((x, shape, lev, n), 0) > 1
                    for x in (lab, base) for n in ns)
                out.append(f"{verdict:6} {lab:6} {shape:9} {lev} {name:5} "
                           + ' '.join(f'{x:.3f}' for x in r)
                           + '  q ' + (' '.join(f'{x:.3f}' for x in q) if q else '-')
                           + f'  base^{exp:.2f}'
                           + ('  (collections)' if coll else ''))
    out += fails
    kinds = list(flagged.values())
    out.append(f"{kinds.count('ORDER')} order, {kinds.count('FACTOR')} factor")
    out.append(f'{len(flagged)} flagged; N = {" ".join(map(str, allns))}; base {base}')
    return out, flagged


# The first scaling run: chain and loops at -O by a base (x2), a change whose
# code grows faster than the base's (mw) and one whose compile cost does on
# loops (lf8).
CONTROL = """\
x2 chain O1 50 173518808 702230393 8166
x2 chain O1 100 423615968 1297571650 26180
x2 chain O1 200 1539473288 4138428522 91884
x2 chain O1 400 7901250904 19328225305 344090
x2 loops O1 50 190264256 677332727 3349
x2 loops O1 100 370021096 1502096181 6599
x2 loops O1 200 769855032 3282360327 13099
x2 loops O1 400 1752228576 7831471199 26099
mw chain O1 50 233342536 884614638 14547
mw chain O1 100 760050872 2498123554 53726
mw chain O1 200 3728229600 10435666374 206760
mw chain O1 400 23703650288 58591734877 813626
mw loops O1 50 190369624 677315462 3353
mw loops O1 100 370143400 1500573376 6603
mw loops O1 200 769944040 3283778478 13103
mw loops O1 400 1752481528 7649254974 26103
lf8 chain O1 50 177183664 707025858 8190
lf8 chain O1 100 431696912 1323983293 26204
lf8 chain O1 200 1559457920 4224651644 91908
lf8 chain O1 400 7956272376 19751093641 344114
lf8 loops O1 50 192546856 682835703 2854
lf8 loops O1 100 384008448 1532339506 5604
lf8 loops O1 200 839478096 3492315982 11104
lf8 loops O1 400 2072058096 8473187896 22104
"""


def self_test():
    bad = []
    lines = CONTROL.splitlines() + ['FAILED lf8 nest O1 50: out of memory',
                                    'lf8 nest O1 100 1 2']
    out, flagged = report(lines)
    want = {('mw', 'chain', 'O1', m): 'ORDER' for m in ('bytes', 'instr', 'asm')}
    want[('lf8', 'loops', 'O1', 'bytes')] = 'ORDER'
    want[('lf8', 'loops', 'O1', 'instr')] = 'FACTOR'
    want[('lf8', 'chain', 'O1', 'instr')] = 'FACTOR'
    if flagged != want:
        bad.append(f'flagged {sorted(flagged.items())}, not {sorted(want.items())}')
    if '4 order, 2 factor' not in out:
        bad.append(f'the counts line: {out[-2]!r}')
    for x in lines[-2:]:
        if x not in out:
            bad.append(f'{x!r} not reported as a failure')
    same = [x for x in CONTROL.splitlines() if x.startswith('x2 ')]
    _, flagged = report(same + ['x3' + x[2:] for x in same])
    if flagged:
        bad.append(f'a base against itself flagged {sorted(flagged)}')
    loops = [x.split() for x in same if ' loops ' in x]
    chain = [x.split() for x in same if ' chain ' in x]

    def lab(name, rows, fn):
        """rows given a new label and their three figures by fn(field, N, value)."""
        return [' '.join([name] + f[1:4] + [str(fn(i, int(f[3]), int(v)))
                                            for i, v in enumerate(f[4:7])])
                for f in rows]

    # Within 0.3% of the base at every N, twice the noise measured between two
    # runs of one compiler: neither.
    # answered filtered-zip: CONTROL's x2 loops rows are four, N ascending,
    # one for each factor
    jit = dict(zip((50, 100, 200, 400), (1.0, 1.003, 1.001, 1.002)))
    _, flagged = report(same + lab('nz', loops, lambda i, n, v: round(v * jit[n])))
    if flagged:
        bad.append(f'a label within 0.3% of the base flagged {sorted(flagged)}')
    # A fixed saving: 170 assembly lines fewer at every N, the ratio rising
    # toward 1 (0.949 to 0.993 on loops) while the increments stay the base's.
    _, flagged = report(same + lab('fs', loops, lambda i, n, v: v - 170 if i == 2 else v))
    if flagged:
        bad.append(f'a fixed saving flagged {sorted(flagged)}')
    # A fixed cost: 100M instructions more at every N.
    _, flagged = report(same + lab('fc', loops, lambda i, n, v: v + 10**8 if i == 1 else v))
    if flagged:
        bad.append(f'a fixed cost flagged {sorted(flagged)}')
    # A saving linear in N on chain's allocation, which grows about as N^2.4:
    # q rises toward 1 (0.600, 0.821, 0.937) while the extra increment falls.
    _, flagged = report(same + lab('sv', chain, lambda i, n, v: v - 2 * 10**6 * n if i == 0 else v))
    if flagged:
        bad.append(f'a linear saving on a faster base flagged {sorted(flagged)}')
    # A fixed share: 7.5% more per unit of N over a base whose fixed cost
    # is 100M, the ratio rising (1.025 to 1.060) as the fixed cost is diluted.
    fixed = [f'x2 cases O1 {n} 1000000 {10**8 + 10**6 * n} 1000 1' for n in (50, 100, 200, 400)]
    share = [f'sh cases O1 {n} 1000000 {10**8 + 1075000 * n} 1000 1' for n in (50, 100, 200, 400)]
    _, flagged = report(fixed + share)
    if flagged != {('sh', 'cases', 'O1', 'instr'): 'FACTOR'}:
        bad.append(f'a fixed share flagged {sorted(flagged.items())}, not a factor')
    # The eighth field: one collection everywhere but x2 loops at N = 400.
    gl = [x + (' 3' if x.startswith('x2 loops O1 400') else ' 1') for x in same]
    out, _ = report(gl + ['x3' + x[2:] for x in gl])
    marked = [[t for t in x.split() if t not in ('ORDER', 'FACTOR')][:3]
              for x in out if x.endswith('(collections)')]
    if marked != [['x3', 'loops', 'O1']]:
        bad.append(f'collections marked on {marked}, not x3 loops instr')
    # A base failing loops, then failing every compile: the label's rows show
    # and the base stays the base.
    fl = ['FAILED x2 loops O1 50: panic', 'FAILED x2 loops O1 100: panic']
    x3 = ['x3' + x[2:] for x in same]
    nr = "       x3     loops     O1 no ratio: rows at N = 50 100 200 400, the base's at none"
    for part in ([x for x in same if ' loops ' not in x] + fl + x3, fl + x3):
        out, _ = report(part)
        if nr not in out or not out[-1].endswith('; base x2'):
            bad.append(f'a base failing loops: {out[-3:]}')
    # Several files read as one: battery.py writes a file per compiler.
    other = ['x3' + x[2:] for x in same]
    with tempfile.TemporaryDirectory(prefix='ncg-report-') as d:
        for name, part in (('a', same), ('b', other)):
            with open(f'{d}/{name}', 'w') as fh:
                fh.write('\n'.join(part) + '\nscale DONE 12:00:00\n')
        p = subprocess.run([sys.executable, __file__, f'{d}/a', f'{d}/b'],
                           capture_output=True, text=True)
        with open(f'{d}/a') as a, open(f'{d}/b') as b:
            whole = '\n'.join(report(list(a) + list(b))[0]) + '\n'
    if p.returncode or p.stdout != whole or 'x3' not in p.stdout:
        bad.append(f'two files, exit {p.returncode}: {p.stdout[:200]!r}')
    for x in bad:
        print('FAIL', x)
    print('ok   report.py self-test' if not bad else f'{len(bad)} failed')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        sys.exit(self_test())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lines = []
    for path in sys.argv[1:]:
        with open(path) as f:
            lines += f
    print('\n'.join(report(lines)[0]))
