#!/usr/bin/env python3
"""The table of noise runreport.py marks its nofib and A2T rows by,
pins/noise.tsv beside this script: for each row of nofib's that runreport.py
lists by program and each cell of A2T's sample and groups, the largest move
that records measuring the same code twice show for it.

Usage: python3 tools/NCG-battery/noisepin.py [--work DIR] [OUT]
       python3 tools/NCG-battery/noisepin.py --self-test

The records: the ten label pairs fr00-fr01 to fr09-fr10 of WORK/battery,
whose commits fr01 to fr10 change no compiled code (comments and documents
only), each label's nofib -O2, -O1 and -O0 (nofib-cfrNN-frNN.tsv,
nofib-o1-frNN.tsv and nofib-o0-frNN.tsv, with the compiles' counts under
WORK/nofib-r/stats, read as runreport.py reads them), a2t-frNN.tsv and
a2t-groups-frNN.tsv; and m4t's repeat of A2T's full count, its shards 3, 6, 7
and 9 counted again on the binaries of labels p106 and t504
(WORK/tests/rev2/m4t/rep, M-*.tsv and P-*.tsv), each against its label's
count, WORK/battery/a2t-full-p106.tsv and a2t-full-t504.tsv, for every cell
of A2T's sample or groups of the same name. A move is |b / a - 1|; a row's
noise is its largest over the pairs where both figures are there and a's is
not zero, and a row without such a pair, or whose noise is zero, is left
out, no move runreport.py lists lying within zero. A line a row: the
report's section, the statistic (nbcmp.py's key; A2T's instr and alloc a
call), the row, the noise as a fraction and the pair it is the move of. OUT
is the pin by default. Exits 0 when the table was written.
"""

import contextlib
import glob
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a2tcmp  # noqa: E402
import nbcmp  # noqa: E402
import runreport  # noqa: E402
from battery import WORK  # noqa: E402

PAIRS = [(f'fr{i:02d}', f'fr{i + 1:02d}') for i in range(10)]
M4T = 'tests/rev2/m4t/rep'
REPEATS = (('p106', 'M'), ('t504', 'P'))
A2T_STATS = (('instr', 1), ('alloc', 3))


def note(noise, key, row, a, b, where):
    """noise[key][row] raised to b's move from a where it is larger."""
    if a and b is not None:
        m = abs(b / a - 1)
        old = noise.setdefault(key, {}).get(row)
        if old is None or m > old[0]:
            noise[key][row] = (m, where)


def nofib(work, noise):
    n, outdir = os.path.join(work, 'nofib-r'), os.path.join(work, 'battery')
    for a, b in PAIRS:
        for (lev, ra), (_, rb) in zip(runreport.nofib_runs(a), runreport.nofib_runs(b)):
            fa, fb = nbcmp.load(n, ra, outdir), nbcmp.load(n, rb, outdir)
            for key in runreport.NOFIB:
                for t in sorted(set(fa) & set(fb)):
                    note(noise, (f'nofib {lev}', key), t, fa[t].get(key), fb[t].get(key), f'{a}-{b}')


def a2t(work, noise):
    outdir = os.path.join(work, 'battery')
    cells = {}
    for variant, pre in (('', 'a2t-'), ('groups', 'a2t-groups-')):
        sec = f'A2T {variant}'.rstrip()
        for a, b in PAIRS:
            for key, col in A2T_STATS:
                ca, cb = (a2tcmp.load(os.path.join(outdir, f'{pre}{x}.tsv'), col) for x in (a, b))
                cells.setdefault(sec, set()).update(ca)
                for c in sorted(ca):
                    note(noise, (sec, key), c, ca[c], cb.get(c), f'{a}-{b}')
    for label, prefix in REPEATS:
        parts = sorted(glob.glob(os.path.join(glob.escape(os.path.join(work, M4T)), f'{prefix}-*.tsv')))
        if not parts:
            raise OSError(f'no {prefix}-*.tsv in {os.path.join(work, M4T)}')
        for key, col in A2T_STATS:
            full = a2tcmp.load(os.path.join(outdir, f'a2t-full-{label}.tsv'), col)
            rep = {}
            for p in parts:
                rep.update(a2tcmp.load(p, col))
            for sec, cs in cells.items():
                for c in sorted(cs & set(rep)):
                    note(noise, (sec, key), c, full.get(c), rep[c], f'm4t-{label}')


def self_test():
    """A work directory of every table the pin is made from, its eleven
    labels the same but where a row is meant to move, and the pin made from
    it compared with the rows those moves imply."""
    bad = []
    labels = [a for a, _ in PAIRS] + [PAIRS[-1][1]]
    with tempfile.TemporaryDirectory(prefix='noisepin-') as w:
        n, o, r = f'{w}/nofib-r', f'{w}/battery', f'{w}/{M4T}'
        os.makedirs(o)
        os.makedirs(r)
        for lab in labels:
            # -O2: x's instructions up at fr04, its compile's allocation at
            # fr09 and instructions at fr10, its allocation and size the same; y
            # in fr00 only. -O1: x's instructions up at fr07. -O0: x's
            # instructions the same, its allocation 0 in fr00.
            (_, r2), (_, r1), (_, r0) = runreport.nofib_runs(lab)
            nbcmp.plant(n, r2, 'spectral/x', {'instr': 1003 if lab == 'fr04' else 1000, 'alloc': 500},
                        [('Main', {'calloc': 2010 if lab == 'fr09' else 2000, 'size': 300})],
                        [(['-c', 'x.hs', '-o', f'_make/{r2}/spectral/x/Main.o'],
                          4040 if lab == 'fr10' else 4000)])
            if lab == 'fr00':
                nbcmp.plant(n, r2, 'spectral/y', {'instr': 1000}, [], [])
            nbcmp.plant(n, r1, 'spectral/x', {'instr': 1002 if lab == 'fr07' else 1000}, [], [])
            nbcmp.plant(n, r0, 'spectral/x', {'instr': 1000, 'alloc': 0 if lab == 'fr00' else 500}, [], [])
            for run in (r2, r1, r0):
                nbcmp.keep(n, run, o, drop=True, say=lambda *_: None)
            # The sample: c's instructions up at fr02, its allocation at
            # fr06; d the same; e's allocation not counted. The groups:
            # summed:c the same.
            with open(f'{o}/a2t-{lab}.tsv', 'w') as fh:
                fh.write(f'c\t{100.5 if lab == "fr02" else 100}\t0\t{51 if lab == "fr06" else 50}\n'
                         'd\t100\t0\t20\ne\t70\t0\n')
            with open(f'{o}/a2t-groups-{lab}.tsv', 'w') as fh:
                fh.write('summed:c\t200\t0\t30\n')
        # m4t's repeats, each in its label's shards, against its label's
        # full count: p106's moves c's instructions by more than the pairs
        # do, t504's summed:c's; f is in neither the sample nor the groups.
        for path, cells in ((f'{o}/a2t-full-p106.tsv', 'c 200 0 50, d 100 0 20, f 10 0 5, summed:c 150 0 30'),
                            (f'{o}/a2t-full-t504.tsv', 'c 300 0 80, d 100 0 20, summed:c 200 0 30'),
                            (f'{r}/M-3.tsv', 'c 203 0 50, f 20 0 5'), (f'{r}/M-6.tsv', 'd 100 0 20'),
                            (f'{r}/P-3.tsv', 'c 300 0 80'), (f'{r}/P-7.tsv', 'summed:c 202 0 30')):
            with open(path, 'w') as fh:
                fh.writelines('\t'.join(c.split()) + '\n' for c in cells.split(', '))
        want = sorted(f'{s}\t{k}\t{row}\t{abs(b / a - 1)!r}\t{where}\n' for s, k, row, a, b, where in (
            ('nofib -O2', 'instr', 'spectral/x', 1000, 1003, 'fr03-fr04'),
            ('nofib -O2', 'calloc', 'spectral/x', 2000, 2010, 'fr08-fr09'),
            ('nofib -O2', 'cinstr', 'spectral/x', 4000, 4040, 'fr09-fr10'),
            ('nofib -O1', 'instr', 'spectral/x', 1000, 1002, 'fr06-fr07'),
            ('A2T', 'instr', 'c', 200, 203, 'm4t-p106'),
            ('A2T', 'alloc', 'c', 50, 51, 'fr05-fr06'),
            ('A2T groups', 'instr', 'summed:c', 200, 202, 'm4t-t504')))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = main(['--work', w, f'{w}/noise.tsv'])
        with open(f'{w}/noise.tsv') as fh:
            got = sorted(line for line in fh if not line.startswith('#'))
        if rc != 0 or out.getvalue() != f'{len(want)} rows into {w}/noise.tsv\n':
            bad.append(f'the run: {rc} {out.getvalue()!r}')
        for x in sorted(set(want) - set(got)):
            bad.append(f'a row not written: {x!r}')
        for x in sorted(set(got) - set(want)):
            bad.append(f'a row written: {x!r}')
        if len(got) != len(set(got)):
            bad.append(f'a row written twice: {got}')
    for x in bad:
        print('FAIL', x)
    print('ok   noisepin.py self-test' if not bad else f'{len(bad)} failed')
    return 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    work = WORK
    if argv[:1] == ['--work'] and len(argv) > 1:
        work, argv = os.path.abspath(argv[1]), argv[2:]
    if len(argv) > 1 or argv[:1] and argv[0].startswith('-'):
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    out = argv[0] if argv else runreport.NOISE
    noise = {}
    nofib(work, noise)
    a2t(work, noise)
    rows = [(sec, key, row, m, where) for (sec, key), d in noise.items()
            for row, (m, where) in sorted(d.items()) if m]
    with open(out, 'w') as fh:
        fh.write('# runreport.py\'s noise, a line a row: section, statistic, row, its largest\n'
                 '# move as a fraction, the pair it is the move of; a row of noise 0 left out.\n'
                 '# Made by `python3 tools/NCG-battery/noisepin.py'
                 f'{"" if work == WORK else " --work " + work}` from {work}:\n'
                 f'# the label pairs {PAIRS[0][0]}-{PAIRS[0][1]} to {PAIRS[-1][0]}-{PAIRS[-1][1]},'
                 ' whose commits change no compiled code,\n'
                 '# their battery/nofib-cfrNN-frNN.tsv, nofib-o1-frNN.tsv and nofib-o0-frNN.tsv\n'
                 '# with nofib-r/stats, battery/a2t-frNN.tsv and a2t-groups-frNN.tsv; and\n'
                 f'# {M4T}/M-*.tsv and P-*.tsv, against battery/a2t-full-p106.tsv\n'
                 '# and a2t-full-t504.tsv, two counts of one binary each.\n')
        fh.writelines(f'{sec}\t{key}\t{row}\t{m!r}\t{where}\n' for sec, key, row, m, where in rows)
    print(f'{len(rows)} rows into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
