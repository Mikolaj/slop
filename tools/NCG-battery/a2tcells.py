#!/usr/bin/env python3
"""The cells of orthotope's A2T and their counts by an A2T binary itself: the
cells that battery.py's parts a2t-full and a2t-groups count (its setting 17),
taken from an A2T binary's tables, and their count; a census's cells, those of
the rows whose Core differs between two builds, their count in each build joined
and the census's reading.

Usage: python3 tools/NCG-battery/a2tcells.py cells [--groups] FORCED SUMMED
       python3 tools/NCG-battery/a2tcells.py rows ROWS FORCED SUMMED OUT
       python3 tools/NCG-battery/a2tcells.py count [--groups | --cells CELLS]
           [--reps R] [--meminfo FILE] CPUS BIN FORCED SUMMED OUT
       python3 tools/NCG-battery/a2tcells.py census [--reps R] [--meminfo FILE]
           CPUS BIN_A BIN_B FORCED SUMMED CELLS OUT
       python3 tools/NCG-battery/a2tcells.py join COUNT_A COUNT_B FORCED SUMMED OUT
       python3 tools/NCG-battery/a2tcells.py read COUNTS...
       python3 tools/NCG-battery/a2tcells.py --self-test

FORCED and SUMMED are the tables an A2T binary prints, `GHCRTS=-V0 BIN`
and `GHCRTS=-V0 BIN --summed`, battery.py giving every label the pinned
pins/a2t-tables, so that each counts a cell at one N; a line a row
`Family/op/size/view` with six figures, the time of each kind, boxed, Storable
and Unboxed, in ns, then its bytes, an element's at the size `large` and a
call's at the others, `-` where the kind has no such row. The cells are those
of the sweep's count3.py: every row and kind to which a table gives a time, the
forced table's then the summed one's, in the tables' order, an operation whose
name holds a slash (`/=`) read by the kind after the last slash and the size the
row's last but one component, here as everywhere a name is split. --groups takes
one cell of each group as the sweep's steps.py sample did with seed 1 (Mikolaj's
ruling 17, 2026-10-26): a group is the mode, family, operation, size and kind,
the views of a row its members, and the cell is random.Random(1)'s choice over
the groups in sorted order. cells prints them, a line a cell, a summed cell's
name `summed:` and the cell, then the count of cells and groups.

rows writes to OUT the cells of the rows that tools/row-core.py's `rows` output
ROWS marks `differs` in its full verdicts, the forced function's and the
summing one's, those of each that the table of the mode has, a family being a
module's name without its `Ops`; a row marked `literals` is not counted, nor
one UNMATCHED, whose number is printed. OUT is a cells file, a cell a line: the
forced cells, then a line `summed` and the summed cells.

count counts the cells by the binary BIN itself, orthotope's
bench:specialisation from the branch ncg-benchmark-a2t-cells on: in its own
process, `BIN --cells full` or `groups` `--count --reps R --tables FORCED
SUMMED`, R 1 unless --reps says otherwise, at N and 2N calls, N by count3.py's
rule from the table of the cell's mode: N calls take about 20 ms, a call taken
at 100 ns at least, N at least 10 and at most 300000. --cells CELLS counts
the cells of the cells file CELLS instead, in its order, by `BIN --cells
file:OUT.names`, the file of their names in the binary's form that count
writes. First `BIN --cells ... --list --tables FORCED SUMMED` must print the
cells and their N as above, a line a cell, or nothing is counted. The cells are
counted in SHARDS processes, BIN's --shard I/SHARDS, a number fixed whatever
CPUS is, so that every label counts a cell after the same cells: a large cell's
figure moved by 4% with the cells counted before it in the one process. The
shards are dealt to lanes, one a CPU of CPUS (a comma list), each process pinned
to its lane's CPU (BIN's --cpu), and before each shard a lane waits while
MemAvailable (--meminfo, /proc/meminfo by default) is under 8 GiB, as count3.py
did. Shard I appends its cells' lines to OUT.partI as they end and passes over
those it has counted, so that a count stopped resumes; OUT is then written in
the cells' order, battery.py's a2t-LABEL.tsv form, a line a cell: its name, its
instructions a call (- where none were counted), BIN's status, 0 where counted
and 2 where not, and its bytes allocated a call (- where none or negative), and
OUT.partI removed where every cell was counted. Address-space randomisation is
the caller's (battery.py runs count under setarch -R). count exits 0 when every
cell was counted and 2 when one was not, BIN's list differs or an input is
missing or unreadable.

CPUS of count and census written queue:FOLDER,MIB,SECONDS makes each shard
a command of the queue of tools/cpu-queue.py in FOLDER, which gives it a CPU
in its turn, with at most MIB of data and for at most SECONDS; a shard cut
then is resumed as a count stopped is.

The binary's bench/Cells.hs names the cells and sizes their N as above; the
branch pr-mikolaj-toVectorListT's has no `--cells groups`, which count --groups
passes.

census counts CELLS, a cells file, by count --cells in the build BIN_A into
OUT.A and then in BIN_B into OUT.B, at R repetitions, 1 unless --reps says
otherwise, and writes OUT, a line a cell in CELLS' order, the census form of
the plan's scripts/cells-count.py with the bytes added: the mode, the cell,
N, the instructions a call of A and of B, B/A to four decimals, the higher of
the two builds' statuses and A's and B's bytes a call, all from the counts
the instructions come from; where the cell has no figures, - for the three
figures and, after the bytes, each build's status.  Below three repetitions,
a cell without figures or a cell of the size `large` whose B/A moves by 0.2%
or more either way is counted again at three, in both builds from one list,
OUT.again, into OUT.A3 and OUT.B3, its line in OUT that count's and its first
line, without B/A and the bytes, in OUT.rep1.  Then, at any R, a cell of the
size `large` whose B/A rises by 0.2% or more is counted again alone, at three
repetitions in a process a cell and build, LONE times from OUT.alone, into
OUT.Aalone0 to OUT.Aalone44444 and the B files alike, paths of as many lengths,
under LONE_RTS, which stops the RTS clock, its line in OUT that of each build's
median count: counted after other cells in one process, its figure moves with
theirs, and counted alone, with the process's state, which the paths' lengths
and the clock's ticks move.  A count whose file holds every cell runs no more,
but for one at three repetitions or more holding a cell without figures, which
counts that cell again, so that a census stopped resumes; the files beside OUT
are the one census's.  It exits 0 when every cell has figures and 2 otherwise.

join writes to OUT, in the census form, the cells that two counts made apart
both have, COUNT_A and COUNT_B, in COUNT_A's order, N by the tables, and says
how many cells either has alone: a count to compare with several others is
made once. Make both over one list and the same tables, a cell's figure moving
with N and with the cells before it. Nothing is counted again. It exits 0
when every cell joined has figures and 2 otherwise.

read summarises census count files, a cell's last line in a file standing for it
and a line of seven fields, eight where it has no figures, carrying no bytes,
census's having nine or ten: the cells counted, those without figures and those
whose repetitions spread, the cells whose B/A moves by 0.2% or more either way,
and a line per group of operation, kind, size, family (Shaped apart, Dynamic and
Ranked together) and mode: the moving cells over the cells counted, the range of
their change a call and per cent, and their views where fewer than nine. Then,
apart, the moving cells counted over fewer than 200 calls in groups not every
cell of which moves, the shape a census's noise has taken, to be counted again,
and the cells with figures whose bytes a call differ between A and B, with both,
for their reader to judge. It exits 1 where a cell has no figures or is listed
apart for its few calls, and 2 where a line is no count line.
"""

import collections
import contextlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import threading
import time

MEMINFO = '/proc/meminfo'
MEM_FLOOR_KB = 8 * 1024 * 1024
SHARDS = 10
SEED = 1
SUMMED = 'summed:'
KINDS = ('boxed', 'Storable', 'Unboxed')
LETTERS = {'B': 0, 'S': 1, 'U': 2}
# The table's time of a large row is an element's, of 400 by 500.
LARGE = 200000
SIZES = {'small': '[3,3]', 'large': '[400,500]', 'empty': 'empty'}
# A ratio moves at 0.2% either way, one printed exactly at it included.
MOVE = 0.002 - 1e-12
FEW = 200
# The repetitions below which a census counts a cell again.
AGAIN = 3
# The processes in which a census counts a large rise alone, each in another
# state, and the RTS options they run under: the clock's ticks stopped.
LONE = 5
LONE_RTS = ('+RTS', '-V0', '-RTS')
# What CPUS starts with where the shards go through a queue of CPUs.
QUEUE = 'queue:'
CPU_QUEUE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         'cpu-queue.py')


class Unreadable(Exception):
    """The run cannot happen; the message says why."""


def lines_of(path):
    try:
        with open(path) as fh:
            return fh.read().split('\n')
    except OSError as e:
        raise Unreadable(f'{path}: {e.strerror}')


def table(path):
    """Row -> its six figures as written."""
    t = {}
    for line in lines_of(path):
        f = line.split()
        if len(f) == 7 and '/' in f[0]:
            t[f[0]] = f[1:]
    if not t:
        raise Unreadable(f'{path} has no table row')
    return t


def write_cells(path, forced, summed):
    with open(path, 'w') as fh:
        fh.write('\n'.join(forced) + '\nsummed\n' + '\n'.join(summed) + '\n')


def lanes(todo, cpus, work):
    """Run work(item, cpu) over todo, the items split over one lane a CPU
    (one unpinned lane without cpus); True where every call returned
    True. A call that raises counts as False and its lane goes on, where
    the lane's thread would end and leave its other items undone."""
    cpus = cpus or [None]
    ok = []

    def lane(j, cpu):
        for x in todo[j::len(cpus)]:
            try:
                ok.append(work(x, cpu))
            except Exception as e:
                print(f'a2tcells: {x}: {type(e).__name__}: {e}',
                      file=sys.stderr)
                ok.append(False)
    ts = [threading.Thread(target=lane, args=(j, c))
          for j, c in enumerate(cpus)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return all(ok)


def cpus_of(arg):
    """CPUS as count takes it: its CPUs' numbers, or the words that open
    a command for the queue it names."""
    if not arg.startswith(QUEUE):
        return arg.split(',')
    words = arg[len(QUEUE):].rsplit(',', 2)
    if len(words) != 3 or not all(w.isdigit() for w in words[1:]):
        raise Unreadable(f'{arg}: not {QUEUE}FOLDER,MIB,SECONDS')
    return (sys.executable, CPU_QUEUE, *words)


def cell_parts(cell):
    """(row, kind index) of a cell, an operation's name holding a slash
    allowed."""
    row, _, kind = cell.rpartition('/')
    if kind not in KINDS or row.count('/') < 3:
        raise Unreadable(f'{cell!r} is not a cell')
    return row, KINDS.index(kind)


def calls(tab, cell):
    """count3.py's N of a cell, by cell_parts above."""
    row, k = cell_parts(cell)
    if row not in tab or tab[row][k] == '-':
        raise Unreadable(f'no time of {cell} in the table')
    large = row.split('/')[-2] == 'large'
    ns = float(tab[row][k]) * (LARGE if large else 1)
    return max(10, min(300000, int(2e7 / max(ns, 100))))


def group(mode, cell):
    """steps.py's: the mode, family, operation, size and kind."""
    p = cell.split('/')
    return (mode, p[0], '/'.join(p[1:-3]), p[-3], p[-1])


def cells(tabs):
    """[(mode, cell)] of count3.py's cells, tabs {mode: table}."""
    return [(mode, f'{row}/{k}') for mode in ('forced', 'summed')
            for row, f in tabs[mode].items()
            for i, k in enumerate(KINDS) if f[i] != '-']


def one_a_group(all_cells, seed=SEED):
    """steps.py's sample: one cell a group, in all_cells' order."""
    members = collections.defaultdict(list)
    for mc in all_cells:
        members[group(*mc)].append(mc)
    rng = random.Random(seed)
    chosen = {rng.choice(v) for k, v in sorted(members.items())}
    return [mc for mc in all_cells if mc in chosen], len(members)


def name(mode, cell):
    return (SUMMED if mode == 'summed' else '') + cell


def wanted(forced, summed, groups):
    """(tables, cells, groups' count) of the two tables."""
    tabs = {'forced': table(forced), 'summed': table(summed)}
    all_cells = cells(tabs)
    picked, ngroups = one_a_group(all_cells)
    return tabs, picked if groups else all_cells, ngroups


def cells_file(path):
    """[(mode, cell)] of a cells file, each cell checked by cell_parts
    above, a file listing no cell allowed."""
    out, mode = [], 'forced'
    for line in lines_of(path):
        c = line.strip()
        if c == 'summed':
            mode = 'summed'
        elif c:
            cell_parts(c)
            out.append((mode, c))
    return out


def row_cells(path, forced, summed, out):
    """The cells of the rows that the rows file marks differing, written to
    out as a cells file, and the line saying how many."""
    tabs = {'forced': table(forced), 'summed': table(summed)}
    res, marked, unmatched = {'forced': [], 'summed': []}, 0, 0
    for line in lines_of(path):
        f = line.split('\t')
        if len(f) == 5 and f[4].startswith('UNMATCHED'):
            unmatched += 1
        if len(f) < 8 or not f[0].startswith('Ops') or f[2] not in LETTERS:
            continue
        family, size, k, op = f[0][3:], f[1], LETTERS[f[2]], f[3]
        moved = {'forced': f[6] == 'differs', 'summed': f[7] == 'differs'}
        marked += any(moved.values())
        for mode, t in tabs.items():
            if moved[mode]:
                res[mode] += [f'{r}/{KINDS[k]}' for r in t
                              if r.startswith(f'{family}/{op}/{size}/')
                              and t[r][k + 3] != '-']
    write_cells(out, res['forced'], res['summed'])
    return [f'{path}: {marked} rows differ, {unmatched} unmatched left out;'
            f' cells {len(res["forced"])} forced, {len(res["summed"])} summed,'
            f' written to {out}'], 0


def mem_available_kb(meminfo):
    with open(meminfo) as fh:
        for line in fh:
            if line.startswith('MemAvailable:'):
                return int(line.split()[1])
    return 0


def count(cpus, binary, forced, summed, out, groups=False, shards=SHARDS, meminfo=MEMINFO,
          poll=30, cells_path=None, reps=1, rts=()):
    if cells_path is None:
        tabs, want, _ = wanted(forced, summed, groups)
        sel = 'groups' if groups else 'full'
    else:
        tabs = {'forced': table(forced), 'summed': table(summed)}
        want = cells_file(cells_path)
        with open(f'{out}.names', 'w') as fh:
            fh.write(''.join(name(*mc) + '\n' for mc in want))
        sel = f'file:{out}.names'
    tables = ['--tables', forced, summed]
    listed = [f'{name(*mc)}\t{calls(tabs[mc[0]], mc[1])}' for mc in want]
    r = subprocess.run([binary, '--cells', sel, '--list', *tables],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    have = r.stdout.split('\n')[:-1]
    if r.returncode or have != listed:
        first = next((f'{a!r} where {b!r}' for a, b in zip(have, listed) if a != b),
                     f'{len(have)} cells where {len(listed)}')
        print(f'{binary} --cells {sel} --list: exit {r.returncode}, {first}'
              + ''.join(f'; {x}' for x in r.stderr.split('\n')[:3] if x), file=sys.stderr)
        return 2
    parts = [f'{out}.part{i}' for i in range(shards)]
    # Through a queue every shard waits there, in a lane without a CPU.
    queued, cpus = (cpus, [None] * shards) if isinstance(cpus, tuple) else ((), cpus)

    def work(i, cpu):
        while mem_available_kb(meminfo) < MEM_FLOOR_KB:
            time.sleep(poll)
        r = subprocess.run([*queued, binary, *rts, '--cells', sel, '--count',
                            '--reps', str(reps), *tables,
                            '--shard', f'{i}/{shards}', '--out', parts[i]]
                           + (['--cpu', cpu] if cpu is not None else []),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            text = r.stderr.strip().replace('\n', '; ')[-300:]
            print(f'shard {i}/{shards}: exit {r.returncode}: {text}', file=sys.stderr)
        return r.returncode == 0
    ok = lanes(list(range(shards)), cpus, work)
    done = {}
    for p in parts:
        if os.path.exists(p):
            for line in lines_of(p):
                f = line.split('\t')
                if len(f) == 4:
                    done[f[0]] = line
    rows = [done.get(n, f'{n}\t-\t2\t-') for n in (name(*mc) for mc in want)]
    ok = ok and all(x.split('\t')[2] != '2' for x in rows)
    with open(out, 'w') as fh:
        fh.write(''.join(x + '\n' for x in rows))
    if ok:
        for p in parts:
            if os.path.exists(p):
                os.unlink(p)
    print(f'{len(want)} cells in {shards} shards into {out}'
          + ('' if ok else f', some without figures: {out}.part0 to .part{shards - 1} kept'))
    return 0 if ok else 2


def a2t_lines(path):
    """name -> the fields of its line in an a2t file count wrote."""
    return {f[0]: f for f in (line.split('\t') for line in lines_of(path))
            if len(f) == 4}


def finished(path, want, failed_too):
    """Whether count wrote path for the cells want, every cell counted
    unless failed_too."""
    if not os.path.exists(path):
        return False
    got = [line.split('\t') for line in lines_of(path)[:-1]]
    return [f[0] for f in got] == [name(*mc) for mc in want] \
        and (failed_too or all(f[2] != '2' for f in got))


def joined(mode, cell, n, fa, fb):
    """The census line of a cell, cells-count.py's with the bytes added: its
    mode, the cell, N, the instructions a call of A and B, B/A, the higher
    of the two statuses and the bytes a call of A and B, or - for the three
    figures and after the bytes each build's status."""
    st, by = max(int(fa[2]), int(fb[2])), [fa[3], fb[3]]
    if fa[1] != '-' and fb[1] != '-' and float(fa[1]) > 0:
        return [mode, cell, str(n), fa[1], fb[1], f'{float(fb[1]) / float(fa[1]):.4f}',
                str(st), *by]
    return [mode, cell, str(n), '-', '-', '-', str(st), *by,
            f'A status {fa[2]}, B status {fb[2]}']


def join(path_a, path_b, forced, summed, out):
    """The census lines of the cells that both counts have, written to out,
    and the line saying how many."""
    tabs = {'forced': table(forced), 'summed': table(summed)}
    a, b = a2t_lines(path_a), a2t_lines(path_b)
    both = [x for x in a if x in b]
    lines = []
    for x in both:
        mode, cell = ('summed', x[len(SUMMED):]) if x.startswith(SUMMED) else ('forced', x)
        lines.append(joined(mode, cell, calls(tabs[mode], cell), a[x], b[x]))
    with open(out, 'w') as fh:
        fh.write(''.join('\t'.join(x) + '\n' for x in lines))
    bad = sum(x[5] == '-' for x in lines)
    return [f'{len(both)} cells joined into {out}, {bad} without figures;'
            f' {len(a) - len(both)} in {path_a} alone, {len(b) - len(both)} in'
            f' {path_b} alone'], 0 if both and not bad else 2


def median_lines(runs):
    """name -> the line of the median count of the name in runs, a2t_lines'
    maps, by instructions; where a run has no figures for the name, that
    run's line."""
    out = {}
    for nm in runs[0]:
        fs = [r[nm] for r in runs]
        failed = [f for f in fs if f[1] == '-']
        out[nm] = failed[0] if failed else sorted(fs, key=lambda f: float(f[1]))[len(fs) // 2]
    return out


def census(cpus, bin_a, bin_b, forced, summed, cells_path, out, reps=1, shards=SHARDS,
           meminfo=MEMINFO, poll=30):
    tabs = {'forced': table(forced), 'summed': table(summed)}
    want = cells_file(cells_path)
    ns = {mc: calls(tabs[mc[0]], mc[1]) for mc in want}

    def counted(binary, path, src, listed, r, failed_too, k=shards, rts=()):
        if not finished(path, listed, failed_too):
            count(cpus, binary, forced, summed, path, shards=k, meminfo=meminfo,
                  poll=poll, cells_path=src, reps=r, rts=rts)
        if not finished(path, listed, True):
            raise Unreadable(f'{path}: the count of {src} did not run')
        return a2t_lines(path)

    def lines(a, b, which):
        return {mc: joined(*mc, ns[mc], a[name(*mc)], b[name(*mc)]) for mc in which}
    a = counted(bin_a, f'{out}.A', cells_path, want, reps, reps < AGAIN)
    b = counted(bin_b, f'{out}.B', cells_path, want, reps, reps < AGAIN)
    first = lines(a, b, want)
    again = [mc for mc in want if reps < AGAIN and (
        first[mc][5] == '-'
        or mc[1].split('/')[-3] == 'large' and abs(float(first[mc][5]) - 1) >= MOVE)]
    final = dict(first)
    if again:
        src = f'{out}.again'
        write_cells(src, [c for m, c in again if m == 'forced'],
                    [c for m, c in again if m == 'summed'])
        a3 = counted(bin_a, f'{out}.A3', src, again, AGAIN, False)
        b3 = counted(bin_b, f'{out}.B3', src, again, AGAIN, False)
        final.update(lines(a3, b3, again))
    # A shard a cell: the binary deals the listed cells to shards by their
    # position modulo the shards, so each rise runs in a process of its own.
    # The states differ by the length of the paths the binary is given.
    rises = [mc for mc in want if mc[1].split('/')[-3] == 'large' and final[mc][5] != '-'
             and float(final[mc][5]) - 1 >= MOVE]
    if rises:
        src = f'{out}.alone'
        write_cells(src, [c for m, c in rises if m == 'forced'],
                    [c for m, c in rises if m == 'summed'])
        lone = {x: [counted(binary, f'{out}.{x}alone' + str(j) * (j + 1), src, rises, AGAIN,
                            False, len(rises), LONE_RTS) for j in range(LONE)]
                for x, binary in (('A', bin_a), ('B', bin_b))}
        final.update(lines(*(median_lines(lone[x]) for x in 'AB'), rises))
    if reps < AGAIN:
        with open(f'{out}.rep1', 'w') as fh:
            fh.write(''.join('\t'.join(first[mc][:5] + first[mc][6:7]) + '\n' for mc in again))
    with open(out, 'w') as fh:
        fh.write(''.join('\t'.join(final[mc]) + '\n' for mc in want))
    ok = all(final[mc][5] != '-' for mc in want)
    if ok:
        for x in ('A', 'B'):
            for i in range(shards):
                if os.path.exists(f'{out}.{x}.part{i}'):
                    os.unlink(f'{out}.{x}.part{i}')
    print(f'{len(want)} cells of {cells_path} into {out}, {len(again)} counted again'
          f' at {AGAIN} repetitions, {len(rises)} large rises alone'
          + ('' if ok else ', some without figures'))
    return 0 if ok else 2


def line_bytes(r):
    """A census line's bytes a call of A and B, None for a line of the form
    before them, seven fields or eight where it has no figures, the eighth
    the failure's text; census's adds the bytes as the eighth and ninth,
    the text after them."""
    n = len(r) - (r[5] == '-')
    if n == 7:
        return None
    if n != 9:
        raise ValueError
    for x in r[7:9]:
        if x != '-':
            float(x)
    return r[7], r[8]


def census_lines(path):
    """The census lines of a count file, each checked: [mode, cell, N, A, B,
    B/A, exit, ...], numbered from 1."""
    out = []
    for k, line in enumerate(lines_of(path), 1):
        if not line:
            continue
        r = line.split('\t')
        try:
            if len(r) < 7 or r[0] not in ('forced', 'summed'):
                raise ValueError
            cell_parts(r[1])
            int(r[2])
            if r[5] != '-':
                float(r[3]), float(r[4]), float(r[5])
            line_bytes(r)
        except (ValueError, Unreadable):
            raise Unreadable(f'{path}:{k}: not a count line: {line[:80]!r}')
        out.append(r)
    return out


def counts(paths):
    """(counted rows, failed rows) of count files, a cell's last line in a
    file standing for it, as a count retrying a failed cell appends."""
    rows, bad = [], []
    for p in paths:
        last = {}
        for r in census_lines(p):
            last[tuple(r[:2])] = r
        for r in last.values():
            (bad if r[5] == '-' else rows).append(r)
    if not rows and not bad:
        raise Unreadable('no count line in ' + ' '.join(paths))
    return rows, bad


def read_group(r):
    """The operation, kind, size, family (Shaped apart) and mode of a count
    line's cell."""
    p = r[1].split('/')
    return ('/'.join(p[1:-3]), p[-1], SIZES.get(p[-3], p[-3]),
            'Sh' if p[0] == 'Shaped' else 'DR', r[0])


def few_calls(rows):
    """The moving cells counted over fewer than FEW calls in groups not
    every cell of which moves."""
    g, n = collections.defaultdict(list), collections.Counter()
    for r in rows:
        n[read_group(r)] += 1
        if abs(float(r[5]) - 1) >= MOVE:
            g[read_group(r)].append(r)
    return g, n, [r for k in sorted(g) if len(g[k]) < n[k]
                  for r in g[k] if int(r[2]) < FEW]


def read(paths):
    rows, bad = counts(paths)
    spread = [r for r in rows if r[6] != '0']
    g, n, few = few_calls(rows)
    mv = [r for v in g.values() for r in v]
    out = [f'{len(rows) + len(bad)} cells, {len(bad)} failed, {len(spread)}'
           f' spread; {len(mv)} move by 0.2%:'
           f' {sum(float(r[5]) < 1 for r in mv)} fewer,'
           f' {sum(float(r[5]) > 1 for r in mv)} more']
    out += ['failed ' + ' '.join(r[:3] + r[9 if line_bytes(r) else 7:]) for r in bad]
    for k in sorted(g):
        v = g[k]
        d = sorted(float(r[4]) - float(r[3]) for r in v)
        q = sorted(100 * (float(r[5]) - 1) for r in v)
        views = sorted({r[1].split('/')[-2] for r in v})
        out.append(f'{k[0]:20s} {k[1]:8s} {k[2]:9s} {k[3]} {k[4]:6s}'
                   f' {len(v):3d}/{n[k]:<3d}'
                   f'  {d[0]:+10.1f} .. {d[-1]:+10.1f}'
                   f'  {q[0]:+6.2f}% .. {q[-1]:+6.2f}%'
                   + ('  ' + ' '.join(views) if len(views) < 9 else ''))
    if few:
        out.append(f'moving, counted over fewer than {FEW} calls:')
        out += ['  ' + '\t'.join(r[:7]) for r in few]
    differ = [r for r in rows if line_bytes(r) and r[7] != r[8]]
    if differ:
        out.append('bytes a call differing, A then B:')
        out += ['  ' + '\t'.join(r[:3] + r[7:9]) for r in differ]
    return out, 1 if bad or few else 0


# The options each subcommand takes, --groups alone taking no value.
OPTIONS = {'cells': ('--groups',), 'count': ('--groups', '--cells', '--reps', '--meminfo'),
           'census': ('--reps', '--meminfo')}


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    cmd, a = (argv[0], argv[1:]) if argv else (None, [])
    given = {}
    while a[:1] and a[0] in OPTIONS.get(cmd, ()):
        if a[0] == '--groups':
            given['--groups'], a = True, a[1:]
        elif len(a) > 1:
            given[a[0]], a = a[1], a[2:]
        else:
            break
    groups, meminfo = given.get('--groups', False), given.get('--meminfo', MEMINFO)
    reps = given.get('--reps', '1')
    out, rc = None, 2
    try:
        if not reps.isdigit() or int(reps) < 1 or groups and '--cells' in given:
            pass
        elif cmd == 'cells' and len(a) == 2:
            _, want, ngroups = wanted(*a, groups)
            sys.stdout.write(''.join(name(*mc) + '\n' for mc in want))
            print(f'{len(want)} cells, {ngroups} groups', file=sys.stderr)
            return 0
        elif cmd == 'count' and len(a) == 5:
            return count(cpus_of(a[0]), *a[1:], groups=groups, meminfo=meminfo,
                         cells_path=given.get('--cells'), reps=int(reps))
        elif cmd == 'census' and len(a) == 7:
            return census(cpus_of(a[0]), *a[1:], reps=int(reps), meminfo=meminfo)
        elif cmd == 'rows' and len(a) == 4:
            out, rc = row_cells(*a)
        elif cmd == 'join' and len(a) == 5:
            out, rc = join(*a)
        elif cmd == 'read' and a:
            out, rc = read(a)
    except (Unreadable, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    if out is None:
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    for line in out:
        print(line)
    return rc


# --- self-test: planted tables, the cells and groups read from them, a count
# and a census by a fake binary, and the readers over planted files.

HEADER = '                          ns, then bytes\n'
FORCED = HEADER + '''\
Dynamic/fold/small/dense      10.00   20.00     -   48   48    -
Dynamic/fold/small/runs       11.00   21.00     -   48   48    -
Dynamic/fold/small/window     13.00   22.00     -   48   48    -
Dynamic/fold/large/dense       0.50    0.60  0.70    8    8    8
Dynamic//=/small/dense       320.00  120.00     -    0    0    -
Shaped/fold/small/dense       12.00      -      -   48    -    -
'''
SUMMED_T = HEADER + '''\
Dynamic/fold/small/dense      10.00      -      -   16    -    -
'''
# the fake binary: its arguments logged; --list printing the file list-SEL
# beside it, or for file:PATH PATH's names with their N from list-full,
# exit 2 for a name given twice or none of list-full's, one N wrong where
# FAKELISTBAD; a count appending to --out a line for each cell of its shard
# that the file has no figures for, its instructions FAKEFIG's figure for the
# binary's file name and the cell, by default the length of the cell's name,
# FAKEFIG3's at --reps 3, FAKEFIGALONE's where --out is census's count
# of a cell alone, a list's element J at OUT.XaloneJ..., its bytes
# FAKEBYTES's figure, by default 7 + R
# at --reps R, the cell FAKEFAIL names failing, the one FAKEFAIL1 names
# at --reps 1 and the one FAKEFAILALONE names at OUT.Xalone222..., all
# by the binary's file name and the cell,
# and a line `counted CELL` to the log for each
FAKE_BIN = '''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
me = os.path.basename(sys.argv[0])
log = open(os.environ['FAKELOG'], 'a')
log.write(' '.join(a) + '\\n')
sel = a[a.index('--cells') + 1]
def lines(p):
    return open(os.path.join(os.path.dirname(sys.argv[0]), p)).read().split('\\n')[:-1]
if sel.startswith('file:'):
    full = dict(x.split('\\t') for x in lines('list-full'))
    names = open(sel[5:]).read().split('\\n')[:-1]
    if len(set(names)) < len(names) or any(x not in full for x in names):
        sys.exit(2)
    listed = [x + '\\t' + full[x] for x in names]
else:
    listed = lines('list-' + sel)
if '--list' in a:
    if os.environ.get('FAKELISTBAD'):
        listed[-1] += '0'
    print('\\n'.join(listed))
    sys.exit(0)
reps = a[a.index('--reps') + 1]
i, k = map(int, a[a.index('--shard') + 1].split('/'))
out = a[a.index('--out') + 1]
state = os.path.basename(out).split('.part')[0].rsplit('alone', 1)[1:]
figs = json.loads(os.environ.get('FAKEFIGALONE' if state
                                 else 'FAKEFIG3' if reps == '3' else 'FAKEFIG', '{}'))
figs = {c: v[int(state[0][0])] if isinstance(v, list) else v for c, v in figs.items()}
bts = json.loads(os.environ.get('FAKEBYTES', '{}'))
have = open(out).read().split('\\n')[:-1] if os.path.exists(out) else []
kept = [x for x in have if x.split('\\t')[2] != '2']
done = {x.split('\\t')[0] for x in kept}
e = 0
with open(out, 'w') as fh:
    fh.write(''.join(x + '\\n' for x in kept))
    for j, x in enumerate(listed):
        c = x.split('\\t')[0]
        if j % k != i or c in done:
            continue
        log.write('counted ' + c + '\\n')
        if me + ' ' + c in (os.environ.get('FAKEFAIL'),
                            os.environ.get('FAKEFAIL1') if reps == '1' else None,
                            os.environ.get('FAKEFAILALONE') if state == ['222'] else None):
            fh.write(c + '\\t-\\t2\\t-\\n')
            e = 2
        else:
            fh.write('%s\\t%.1f\\t0\\t%.1f\\n' % (c, figs.get(me + ' ' + c, len(c)),
                                                 bts.get(me + ' ' + c, 7 + int(reps))))
sys.exit(e)
'''
# row-core.py's rows: the forced verdict of fold's boxed small rows, the
# summed one of /='s, the forced one of /='s Storable one, literals, a kind
# the row lacks and an unmatched row; the summed table of rows has /= too.
ROWS = '\t'.join(['module', 'size', 'kind', 'name', 'forced local',
                  'summed local', 'forced full', 'summed full', 'calls',
                  'changed library callees']) + '''
OpsDynamic\tsmall\tB\tfold\tsame\tsame\tdiffers\tsame\t\t
OpsDynamic\tsmall\tB\t/=\tsame\tsame\tsame\tdiffers\t\t
OpsDynamic\tsmall\tS\t/=\tsame\tsame\tdiffers\tsame\t\t
OpsDynamic\tlarge\tU\tfold\tsame\tsame\tliterals\tsame\t\t
OpsShaped\tsmall\tS\tfold\tsame\tsame\tdiffers\tsame\t\t
OpsRanked\tsmall\tB\tfold\tUNMATCHED 1 0
'''
SUMMED_ROWS = SUMMED_T + 'Dynamic//=/small/dense       300.00      -      -    0    -    -\n'
# Census lines for read, of the form before the bytes:/='s dense cell failed and then moved, its runs
# cell holding, both counted over 100 calls; a spread; a summed large cell
# moving down over 200 calls; a moving cell alone in its group; a failure.
READ_COUNTS = '''\
forced\tDynamic//=/small/dense/boxed\t100\t-\t-\t-\t2\tA status 2, B status 0
forced\tDynamic//=/small/dense/boxed\t100\t100.0\t101.0\t1.0100\t0
forced\tDynamic//=/small/runs/boxed\t100\t100.0\t100.0\t1.0000\t0
forced\tDynamic/fold/small/dense/boxed\t300000\t50.0\t50.0\t1.0000\t1
summed\tShaped/fold/large/dense/Storable\t200\t10.0\t9.9\t0.9900\t0
forced\tRanked/fold/small/dense/Unboxed\t100\t100.0\t102.0\t1.0200\t0
forced\tDynamic/fold/small/runs/boxed\t100\t-\t-\t-\t2\tA status 2, B status 2
'''
# Census lines with the bytes: a cell moving exactly at 0.2%, over 300
# calls, its bytes equal; its group's other cell holding, its bytes
# differing, and a summed cell's B bytes `-`; a failure whose bytes differ.
READ_BYTES = '''\
forced\tDynamic/fold/small/dense/boxed\t300\t100.0\t100.2\t1.0020\t0\t48.0\t48.0
forced\tDynamic/fold/small/runs/boxed\t300\t100.0\t100.0\t1.0000\t0\t48.0\t56.0
summed\tDynamic/fold/small/dense/boxed\t100\t100.0\t100.0\t1.0000\t0\t16.0\t-
forced\tDynamic/fold/small/window/boxed\t100\t-\t-\t-\t2\t48.0\t-\tA status 0, B status 2
'''


def self_test():
    bad = []
    with tempfile.TemporaryDirectory(prefix='a2tcells-') as d, \
            contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        for f, t in (('forced', FORCED), ('summed', SUMMED_T), ('bin', FAKE_BIN),
                     ('binb', FAKE_BIN), ('meminfo', 'MemAvailable:   9000000 kB\n')):
            with open(f'{d}/{f}', 'w') as fh:
                fh.write(t)
        os.chmod(f'{d}/bin', 0o755)
        os.chmod(f'{d}/binb', 0o755)
        try:
            tabs, full, ngroups = wanted(f'{d}/forced', f'{d}/summed', False)
        except Unreadable as e:
            print('FAIL', e, file=sys.__stdout__)
            return 1
        # Every cell with a time, the forced then the summed, `/=` among them.
        want = [('forced', c) for c in (
            'Dynamic/fold/small/dense/boxed', 'Dynamic/fold/small/dense/Storable',
            'Dynamic/fold/small/runs/boxed', 'Dynamic/fold/small/runs/Storable',
            'Dynamic/fold/small/window/boxed', 'Dynamic/fold/small/window/Storable',
            'Dynamic/fold/large/dense/boxed', 'Dynamic/fold/large/dense/Storable',
            'Dynamic/fold/large/dense/Unboxed', 'Dynamic//=/small/dense/boxed',
            'Dynamic//=/small/dense/Storable', 'Shaped/fold/small/dense/boxed')] \
            + [('summed', 'Dynamic/fold/small/dense/boxed')]
        if full != want or ngroups != 9:
            bad.append(f'cells {full}, groups {ngroups}')
        # N: 20 ms over a call, under 100 ns taken as 100, large an element's.
        ns = {c: calls(tabs[m], c) for m, c in want}
        if (ns['Dynamic/fold/small/dense/boxed'], ns['Dynamic//=/small/dense/boxed'],
                ns['Dynamic/fold/large/dense/boxed']) != (200000, 62500, 200):
            bad.append(f'sized {ns}')
        # One a group: the views of a row its members, seeded.
        picked, _ = one_a_group(full)
        groups = [group(*mc) for mc in picked]
        if len(picked) != 9 or len(set(groups)) != 9 or [mc for mc in picked if mc not in full] \
                or picked[:2] != [('forced', 'Dynamic/fold/small/runs/boxed'),
                                  ('forced', 'Dynamic/fold/small/runs/Storable')]:
            bad.append(f'one a group {picked}')
        if group('forced', 'Dynamic//=/small/dense/boxed') != \
                ('forced', 'Dynamic', '/=', 'small', 'boxed'):
            bad.append('a slashed operation grouped wrong')
        # rows: the cells of each mode's differing rows that its table has,
        # /='s among them, literals, a kind the row lacks and an unmatched
        # row left out.
        with open(f'{d}/rows', 'w') as fh:
            fh.write(ROWS)
        with open(f'{d}/summed-rows', 'w') as fh:
            fh.write(SUMMED_ROWS)
        msg, r = row_cells(f'{d}/rows', f'{d}/forced', f'{d}/summed-rows', f'{d}/rowcells')
        got = open(f'{d}/rowcells').read()
        if r or got != ('Dynamic/fold/small/dense/boxed\nDynamic/fold/small/runs/boxed\n'
                        'Dynamic/fold/small/window/boxed\nDynamic//=/small/dense/Storable\n'
                        'summed\nDynamic//=/small/dense/boxed\n') \
                or '4 rows differ, 1 unmatched' not in msg[0]:
            bad.append(f'rows: {msg}, wrote {got!r}')
        # A cells file as rows writes it: its forced cells, then its summed
        # ones; a line that is no cell refused.
        try:
            got = cells_file(f'{d}/rowcells')
        except Unreadable as e:
            got = e
        if got != [('forced', 'Dynamic/fold/small/dense/boxed'),
                   ('forced', 'Dynamic/fold/small/runs/boxed'),
                   ('forced', 'Dynamic/fold/small/window/boxed'),
                   ('forced', 'Dynamic//=/small/dense/Storable'),
                   ('summed', 'Dynamic//=/small/dense/boxed')]:
            bad.append(f'a cells file read as {got}')
        with open(f'{d}/rowcells', 'a') as fh:
            fh.write('Dynamic/fold/small/boxed\n')
        try:
            bad.append(f'a cells file took a line that is no cell: {cells_file(f"{d}/rowcells")}')
        except Unreadable:
            pass
        for sel, g in (('full', False), ('groups', True)):
            t, cs, _ = wanted(f'{d}/forced', f'{d}/summed', g)
            with open(f'{d}/list-{sel}', 'w') as fh:
                fh.write(''.join(f'{name(*mc)}\t{calls(t[mc[0]], mc[1])}\n' for mc in cs))
        out, log = f'{d}/out.tsv', f'{d}/log'
        os.environ['FAKELOG'] = log

        def parts(prefix='out.tsv'):
            return [p for p in os.listdir(d) if p.startswith(prefix + '.part')]

        def logged():
            return open(log).read().split('\n')[:-1]

        def rows_of(path):
            return open(path).read().split('\n')[:-1] if os.path.isfile(path) else []
        try:
            # count: the binary's list checked, then every cell counted once
            # in ten shards over the lanes' CPUs, a summed cell by its name,
            # OUT in the cells' order and the shards' files gone.
            argv = ['3,5', f'{d}/bin', f'{d}/forced', f'{d}/summed', out]
            r = main(['count', '--meminfo', f'{d}/meminfo', *argv])
            rows = rows_of(out)
            if r or [x.split('\t')[0] for x in rows] != [name(*mc) for mc in want] \
                    or rows[0] != f'Dynamic/fold/small/dense/boxed\t{30}.0\t0\t8.0' or parts():
                bad.append(f'count exited {r}, wrote {rows}')
            ran = logged()
            runs = [x for x in ran if ' --count ' in x]
            cpus = sorted({x.split('--cpu ')[1] for x in runs})
            shards = sorted(int(x.split('--shard ')[1].split('/')[0]) for x in runs)
            tables = f' --tables {d}/forced {d}/summed '
            if cpus != ['3', '5'] or shards != list(range(10)) or not all(
                    x.startswith('--cells full --count --reps 1' + tables) for x in runs) \
                    or [x for x in ran if ' --list ' in x] != [f'--cells full --list{tables[:-1]}'] \
                    or sorted(x for x in ran if x.startswith('counted ')) \
                    != sorted(f'counted {name(*mc)}' for mc in want):
                bad.append(f'the binary ran {ran}')
            # A failed cell fails the count and keeps the shards' files;
            # counting again counts that cell alone.
            os.unlink(out)
            os.environ['FAKEFAIL'] = 'bin Dynamic/fold/large/dense/Unboxed'
            open(log, 'w').close()
            r = main(['count', '--groups', '--meminfo', f'{d}/meminfo', *argv])
            rows = rows_of(out)
            if r != 2 or len(rows) != 9 or 'Dynamic/fold/large/dense/Unboxed\t-\t2\t-' not in rows \
                    or not parts():
                bad.append(f'a failed cell: exit {r}, rows {rows}')
            del os.environ['FAKEFAIL']
            open(log, 'w').close()
            r = main(['count', '--groups', '--meminfo', f'{d}/meminfo', *argv])
            counted = [x for x in logged() if x.startswith('counted ')]
            if r or counted != ['counted Dynamic/fold/large/dense/Unboxed'] or parts():
                bad.append(f'resumed: exit {r}, counted {counted}')
            # A list that differs from the tables' counts nothing.
            os.environ['FAKELISTBAD'] = '1'
            os.unlink(out)
            open(log, 'w').close()
            r = main(['count', '--meminfo', f'{d}/meminfo', *argv])
            if r != 2 or [x for x in logged() if ' --count ' in x] or os.path.exists(out):
                bad.append(f'a wrong list: exit {r}, ran {logged()}')
            del os.environ['FAKELISTBAD']
            # count --cells: a cells file's cells in its order, by the file
            # of their names beside OUT, at --reps R; a list the binary
            # refuses counts nothing.
            census_cells = [('forced', 'Dynamic/fold/small/dense/boxed'),
                            ('forced', 'Dynamic/fold/large/dense/boxed'),
                            ('forced', 'Dynamic/fold/large/dense/Storable'),
                            ('forced', 'Dynamic//=/small/dense/boxed'),
                            ('forced', 'Dynamic/fold/large/dense/Unboxed'),
                            ('summed', 'Dynamic/fold/small/dense/boxed')]
            write_cells(f'{d}/census', [c for m, c in census_cells if m == 'forced'],
                        [c for m, c in census_cells if m == 'summed'])
            open(log, 'w').close()
            out = f'{d}/one.tsv'
            r = main(['count', '--cells', f'{d}/census', '--reps', '2', '--meminfo',
                      f'{d}/meminfo', '3,5', f'{d}/bin', f'{d}/forced', f'{d}/summed', out])
            names = [name(*mc) for mc in census_cells]
            runs = [x for x in logged() if ' --count ' in x]
            if r or [x.split('\t')[0] for x in rows_of(out)] != names \
                    or rows_of(f'{out}.names') != names or len(runs) != 10 or not all(
                        x.startswith(f'--cells file:{out}.names --count --reps 2{tables}')
                        for x in runs):
                bad.append(f'count --cells: exit {r}, wrote {rows_of(out)}, ran {logged()}')
            with open(f'{d}/twice', 'w') as fh:
                fh.write('Dynamic/fold/small/dense/boxed\n' * 2)
            open(log, 'w').close()
            r = main(['count', '--cells', f'{d}/twice', '--meminfo', f'{d}/meminfo', '3',
                      f'{d}/bin', f'{d}/forced', f'{d}/summed', f'{d}/twice.tsv'])
            if r != 2 or [x for x in logged() if ' --count ' in x]:
                bad.append(f'count --cells of a cell twice: exit {r}, ran {logged()}')
            # Through a queue: each shard a command of it, pinned by it and not
            # by the binary, its use left in the folder; a queue misnamed
            # exits 2 and counts nothing.
            os.mkdir(f'{d}/queue')
            with open(f'{d}/queue/cpus', 'w') as fh:
                fh.write(' '.join(map(str, sorted(os.sched_getaffinity(0)))))
            open(log, 'w').close()
            out = f'{d}/queued.tsv'
            with contextlib.redirect_stderr(io.StringIO()):
                r = count(cpus_of(f'queue:{d}/queue,900,60'), f'{d}/bin', f'{d}/forced',
                          f'{d}/summed', out, shards=2, meminfo=f'{d}/meminfo',
                          cells_path=f'{d}/census')
            runs = [x for x in logged() if ' --count ' in x]
            use = rows_of(f'{d}/queue/used')
            if r or [x.split('\t')[0] for x in rows_of(out)] != names or len(runs) != 2 \
                    or any('--cpu' in x for x in runs) or len(use) != 2 \
                    or not all(f'900 60 {d}/bin --cells' in x for x in use):
                bad.append(f'count through a queue: exit {r}, ran {runs}, used {use}')
            open(log, 'w').close()
            r = main(['count', '--cells', f'{d}/census', f'queue:{d}/queue,60', f'{d}/bin',
                      f'{d}/forced', f'{d}/summed', out])
            if r != 2 or logged():
                bad.append(f'a queue misnamed: exit {r}, ran {logged()}')
            # join: the cells of both counts in A's order, a summed one's mode
            # and N its table's, those of one count left out and numbered, one
            # without figures failing it.
            fig = '\t30.0\t0\t8.0\n'
            large, small = 'Dynamic/fold/large/dense/boxed', 'Dynamic/fold/small/dense/boxed'
            for f, t in (('ja', f'{large}{fig}summed:{small}{fig}Dynamic/a/small/b/boxed{fig}'),
                         ('jb', f'summed:{small}\t33.0\t0\t16.0\n{large}{fig}'),
                         ('jc', f'{large}\t-\t2\t-\n')):
                with open(f'{d}/{f}', 'w') as fh:
                    fh.write(t)
            msg, r = join(f'{d}/ja', f'{d}/jb', f'{d}/forced', f'{d}/summed', f'{d}/j')
            if r or rows_of(f'{d}/j') != [
                    f'forced\t{large}\t200\t30.0\t30.0\t1.0000\t0\t8.0\t8.0',
                    f'summed\t{small}\t200000\t30.0\t33.0\t1.1000\t0\t8.0\t16.0'] \
                    or f'1 in {d}/ja alone, 0 in' not in msg[0]:
                bad.append(f'join: exit {r}, {msg}, wrote {rows_of(f"{d}/j")}')
            if join(f'{d}/ja', f'{d}/jc', f'{d}/forced', f'{d}/summed', f'{d}/j')[1] != 2:
                bad.append('join passed a cell without figures')
            # A BIN that does not exist, or an OUT in a directory that does
            # not, exits 2 rather than raising (NCG-battery-22).
            for argv in ([f'{d}/nobin', f'{d}/forced', f'{d}/summed', f'{d}/nobin.tsv'],
                         [f'{d}/bin', f'{d}/forced', f'{d}/summed', f'{d}/nodir/o.tsv']):
                try:
                    r = main(['count', '--cells', f'{d}/census', '--meminfo', f'{d}/meminfo',
                              '3', *argv])
                except OSError as e:
                    r = repr(e)
                if r != 2:
                    bad.append(f'count given {argv[0]} and {argv[-1]}: {r}')
            # census: CELLS counted in each build at --reps 1, joined in its
            # order with each build's bytes; the large cells moving and the
            # cell failing in B counted again at three in both builds from one
            # list, their lines and bytes that count's, their first lines in
            # OUT.rep1; a small cell moving and a large one holding not.  Then
            # the large cells still rising counted again alone, at three in a
            # process a cell and build, five times, the RTS clock stopped and
            # the paths of five lengths, their lines each build's median
            # count's, which is not the first state's.
            os.environ['FAKEFIG'] = json.dumps({'binb Dynamic/fold/small/dense/boxed': 31,
                                                'binb Dynamic/fold/large/dense/boxed': 31,
                                                'binb Dynamic/fold/large/dense/Unboxed': 33.6})
            os.environ['FAKEFIG3'] = json.dumps({'binb Dynamic/fold/large/dense/boxed': 30.5,
                                                 'binb Dynamic/fold/large/dense/Unboxed': 33.6})
            os.environ['FAKEFIGALONE'] = json.dumps({
                'binb Dynamic/fold/large/dense/boxed': [35.0, 29.0, 30.0, 31.0, 30.0],
                'binb Dynamic/fold/large/dense/Unboxed': [40.0, 31.0, 32.4, 32.0, 33.0]})
            os.environ['FAKEBYTES'] = json.dumps({'binb Dynamic/fold/small/dense/boxed': 16})
            os.environ['FAKEFAIL1'] = 'binb Dynamic//=/small/dense/boxed'
            n = {mc: calls(tabs[mc[0]], mc[1]) for mc in census_cells}
            again = census_cells[1:2] + census_cells[3:5]
            rises = census_cells[1:2] + census_cells[4:5]
            exp = ['\t'.join(['forced', 'Dynamic/fold/small/dense/boxed',
                              str(n[census_cells[0]]), '30.0', '31.0', '1.0333', '0',
                              '8.0', '16.0']),
                   '\t'.join(['forced', 'Dynamic/fold/large/dense/boxed',
                              str(n[census_cells[1]]), '30.0', '30.0', '1.0000', '0',
                              '10.0', '10.0']),
                   '\t'.join(['forced', 'Dynamic/fold/large/dense/Storable',
                              str(n[census_cells[2]]), '33.0', '33.0', '1.0000', '0',
                              '8.0', '8.0']),
                   '\t'.join(['forced', 'Dynamic//=/small/dense/boxed',
                              str(n[census_cells[3]]), '28.0', '28.0', '1.0000', '0',
                              '10.0', '10.0']),
                   '\t'.join(['forced', 'Dynamic/fold/large/dense/Unboxed',
                              str(n[census_cells[4]]), '32.0', '32.4', '1.0125', '0',
                              '10.0', '10.0']),
                   '\t'.join(['summed', 'Dynamic/fold/small/dense/boxed',
                              str(n[census_cells[5]]), '37.0', '37.0', '1.0000', '0',
                              '8.0', '8.0'])]
            exp1 = ['\t'.join(['forced', 'Dynamic/fold/large/dense/boxed',
                               str(n[census_cells[1]]), '30.0', '31.0', '0']),
                    '\t'.join(['forced', 'Dynamic//=/small/dense/boxed',
                               str(n[census_cells[3]]), '-', '-', '2']),
                    '\t'.join(['forced', 'Dynamic/fold/large/dense/Unboxed',
                               str(n[census_cells[4]]), '32.0', '33.6', '0'])]
            out = f'{d}/c.tsv'
            cargv = ['3,5', f'{d}/bin', f'{d}/binb', f'{d}/forced', f'{d}/summed',
                     f'{d}/census', out]
            open(log, 'w').close()
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            ran = logged()

            def run_of(x):
                return x.split('--out ')[1].split('.part')[0]
            outs = collections.Counter(run_of(x) for x in ran if ' --count ' in x)
            reps = {run_of(x): x.split('--reps ')[1].split()[0] for x in ran if ' --count ' in x}
            def first_of(run):
                return ran.index(next(y for y in ran if f'--out {out}.{run}.part' in y))

            def lone_runs(o):
                return [f'{o}.{x}alone{j}' + str(j) * j for x in 'AB' for j in range(5)]
            again3 = [x[len('counted '):] for x in ran[first_of('A3'):first_of('Aalone0')]
                      if x.startswith('counted ')]
            alone = [x[len('counted '):] for x in ran[first_of('Aalone0'):]
                     if x.startswith('counted ')]
            shards = {(run_of(x), x.split('--shard ')[1].split()[0])
                      for x in ran if '--out ' in x and 'alone' in run_of(x)}
            rts = {run_of(x): ' +RTS -V0 -RTS ' in f' {x} ' for x in ran if ' --count ' in x}
            if r or rows_of(out) != exp or rows_of(f'{out}.rep1') != exp1 \
                    or outs != {**{f'{out}.{x}': 10 for x in ('A', 'B', 'A3', 'B3')},
                                **{p: 2 for p in lone_runs(out)}} \
                    or reps != {**{f'{out}.{x}': y for x, y in
                                   (('A', '1'), ('B', '1'), ('A3', '3'), ('B3', '3'))},
                                **{p: '3' for p in lone_runs(out)}} \
                    or rts != {p: 'alone' in p for p in outs} \
                    or rows_of(f'{out}.A3.names') != [name(*mc) for mc in again] \
                    or rows_of(f'{out}.B3.names') != [name(*mc) for mc in again] \
                    or sorted(again3) != sorted(2 * [name(*mc) for mc in again]) \
                    or any(rows_of(f'{p}.names') != [name(*mc) for mc in rises]
                           for p in lone_runs(out)) \
                    or sorted(alone) != sorted(10 * [name(*mc) for mc in rises]) \
                    or shards != {(p, f'{i}/2') for p in lone_runs(out) for i in range(2)} \
                    or parts('c.tsv.A') or parts('c.tsv.B') or parts('c.tsv.B3') \
                    or any(parts(os.path.basename(p)) for p in lone_runs(out)):
                bad.append(f'census: exit {r}, wrote {rows_of(out)}, {rows_of(out + ".rep1")},'
                           f' ran {outs} {reps} {rts} {again3} {alone} {shards}')
            # Run again, a count lost: that count alone runs again.
            os.unlink(out)
            os.unlink(f'{out}.B3')
            open(log, 'w').close()
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            outs = {run_of(x) for x in logged() if ' --count ' in x}
            if r or rows_of(out) != exp or outs != {f'{out}.B3'}:
                bad.append(f'census resumed: exit {r}, wrote {rows_of(out)}, ran {outs}')
            # A cell failing in the count again fails the census and is
            # no rise; a census run again counts that cell again, then
            # the rises, now two, alone.
            out = f'{d}/f.tsv'
            cargv[-1] = out
            os.environ['FAKEFAIL'] = 'binb Dynamic/fold/large/dense/boxed'
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            failed = [x for x in rows_of(out) if x.split('\t')[3] == '-']
            if r != 2 or failed != ['\t'.join(['forced', 'Dynamic/fold/large/dense/boxed',
                                               str(n[census_cells[1]]), '-', '-', '-', '2',
                                               '10.0', '-', 'A status 0, B status 2'])]:
                bad.append(f'census with a failing cell: exit {r}, wrote {rows_of(out)}')
            del os.environ['FAKEFAIL']
            open(log, 'w').close()
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            counted = [x for x in logged() if x.startswith('counted ')]
            if r or rows_of(out) != exp \
                    or counted[:1] != ['counted Dynamic/fold/large/dense/boxed'] \
                    or sorted(counted[1:]) != sorted(10 * [f'counted {name(*mc)}'
                                                           for mc in rises]):
                bad.append(f'census of a failed cell resumed: exit {r}, counted {counted}')
            # A rise failing alone in one state fails the census, its line
            # that count's; a census run again counts it again in that state.
            out = f'{d}/l.tsv'
            cargv[-1] = out
            os.environ['FAKEFAILALONE'] = 'binb Dynamic/fold/large/dense/Unboxed'
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            failed = [x for x in rows_of(out) if x.split('\t')[3] == '-']
            if r != 2 or failed != ['\t'.join(['forced', 'Dynamic/fold/large/dense/Unboxed',
                                               str(n[census_cells[4]]), '-', '-', '-', '2',
                                               '10.0', '-', 'A status 0, B status 2'])]:
                bad.append(f'census with a rise failing alone: exit {r}, wrote {rows_of(out)}')
            del os.environ['FAKEFAILALONE']
            open(log, 'w').close()
            r = main(['census', '--meminfo', f'{d}/meminfo', *cargv])
            outs = {run_of(x) for x in logged() if ' --count ' in x}
            counted = [x for x in logged() if x.startswith('counted ')]
            if r or rows_of(out) != exp or outs != {f'{out}.Balone222'} \
                    or counted != ['counted Dynamic/fold/large/dense/Unboxed']:
                bad.append(f'census of a rise failed alone resumed: exit {r}, ran {outs},'
                           f' counted {counted}')
            # At three repetitions nothing is counted again but the large
            # rises, alone.
            out = f'{d}/r3.tsv'
            cargv[-1] = out
            open(log, 'w').close()
            r = main(['census', '--reps', '3', '--meminfo', f'{d}/meminfo', *cargv])
            outs = {run_of(x) for x in logged() if ' --count ' in x}
            if r or outs != {f'{out}.A', f'{out}.B', *lone_runs(out)} \
                    or os.path.exists(f'{out}.rep1') \
                    or rows_of(out)[1].split('\t')[3:5] != ['30.0', '30.0']:
                bad.append(f'census at three: exit {r}, ran {outs}, wrote {rows_of(out)}')
        finally:
            for v in ('FAKEFAIL', 'FAKEFAIL1', 'FAKEFAILALONE', 'FAKELISTBAD', 'FAKEFIG',
                      'FAKEFIG3', 'FAKEFIGALONE', 'FAKEBYTES'):
                os.environ.pop(v, None)
        # read: a cell by its last line, groups of a slashed operation by
        # their views, the few-call cells of groups not wholly moving.
        with open(f'{d}/rcounts', 'w') as fh:
            fh.write(READ_COUNTS)
        got, r = read([f'{d}/rcounts'])
        if r != 1 or got[:2] != ['6 cells, 1 failed, 1 spread; 3 move by 0.2%: 1 fewer, 2 more',
                                 'failed forced Dynamic/fold/small/runs/boxed 100'
                                 ' A status 2, B status 2'] \
                or [x.split()[:6] for x in got[2:5]] != [
                    ['/=', 'boxed', '[3,3]', 'DR', 'forced', '1/2'],
                    ['fold', 'Storable', '[400,500]', 'Sh', 'summed', '1/1'],
                    ['fold', 'Unboxed', '[3,3]', 'DR', 'forced', '1/1']] \
                or not all(x.endswith('  dense') for x in got[2:5]) \
                or got[5:] != ['moving, counted over fewer than 200 calls:',
                               '  forced\tDynamic//=/small/dense/boxed\t100\t100.0\t101.0'
                               '\t1.0100\t0']:
            bad.append('read:\n  ' + '\n  '.join(got))
        # read of lines with the bytes: a ratio at 0.2% moving, the cells with
        # figures whose bytes differ listed apart, the failure's text after
        # its bytes; bytes that differ leaving the exit at 0.
        with open(f'{d}/rbytes', 'w') as fh:
            fh.write(READ_BYTES)
        with open(f'{d}/rbytes-ok', 'w') as fh:
            fh.write(''.join(READ_BYTES.splitlines(True)[:3]))
        got, r = read([f'{d}/rbytes'])
        differ = ['bytes a call differing, A then B:',
                  '  forced\tDynamic/fold/small/runs/boxed\t300\t48.0\t56.0',
                  '  summed\tDynamic/fold/small/dense/boxed\t100\t16.0\t-']
        if r != 1 or got[:2] != ['4 cells, 1 failed, 0 spread; 1 move by 0.2%: 0 fewer, 1 more',
                                 'failed forced Dynamic/fold/small/window/boxed 100'
                                 ' A status 0, B status 2'] \
                or [x.split()[:6] for x in got[2:3]] != [
                    ['fold', 'boxed', '[3,3]', 'DR', 'forced', '1/2']] or got[3:] != differ:
            bad.append('read with the bytes:\n  ' + '\n  '.join(got))
        got, r = read([f'{d}/rbytes-ok'])
        if r or got[2:] != differ:
            bad.append(f'read of bytes differing: exit {r}, ' + '\n  '.join(got))
        # A line with figures of eight fields, or bytes that are no figure,
        # is no count line.
        for f, t in (('r8', READ_BYTES.splitlines()[1].rsplit('\t', 1)[0]),
                     ('rx', READ_BYTES.splitlines()[1].replace('56.0', 'x'))):
            with open(f'{d}/{f}', 'w') as fh:
                fh.write(t + '\n')
            r = main(['read', f'{d}/{f}'])
            if r != 2:
                bad.append(f'read of {t!r}: exit {r}')
        # The memory floor: a lane waits while MemAvailable is under it.
        with open(f'{d}/meminfo', 'w') as fh:
            fh.write('MemAvailable:   100 kB\n')

        # Freed once the lane has read that there is too little, or has counted
        # all the same, so that a busy machine changes no verdict.
        real, early, low = mem_available_kb, [], threading.Event()

        def polled(path):
            low.set()
            return real(path)

        def free():
            until = time.time() + 60
            while not low.is_set() and ' --count ' not in open(log).read() and time.time() < until:
                time.sleep(0.02)
            early.append(open(log).read())
            with open(f'{d}/meminfo2', 'w') as fh:
                fh.write('MemAvailable:   9000000 kB\n')
            os.replace(f'{d}/meminfo2', f'{d}/meminfo')
        open(log, 'w').close()
        globals()['mem_available_kb'] = polled
        th = threading.Thread(target=free)
        th.start()
        r = count(['3'], f'{d}/bin', f'{d}/forced', f'{d}/summed', f'{d}/out.tsv', shards=1,
                  meminfo=f'{d}/meminfo', poll=0.05)
        th.join()
        globals()['mem_available_kb'] = real
        if r or len(early) != 1 or ' --count ' in early[0] or ' --list ' not in early[0]:
            bad.append(f'counted under the memory floor: exit {r}, {early}')
        # lanes: a cell that raises fails the run and its lane goes on.
        seen = []

        def raising(x, cpu):
            seen.append(x)
            if x == 1:
                raise ValueError('planted')
            return True
        if lanes([0, 1, 2], ['0'], raising) or seen != [0, 1, 2]:
            bad.append(f'a raising cell ended its lane or passed: {seen}')
    for x in bad:
        print('FAIL', x)
    print('ok   a2tcells.py self-test' if not bad else f'{len(bad)} failed')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
