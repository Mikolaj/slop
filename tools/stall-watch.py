#!/usr/bin/env python3
"""Watch the jobs a Claude Code session has running, its agents' among them,
and exit as soon as one stops making progress, which wakes the session.

    stall-watch.py [--minutes M] [--limit L] [--ghc G] [--but PID,...]
                   [--slots GLOB]
    stall-watch.py --now [the same]

Run it unsandboxed (a sandboxed call sees no process but its own, and exits
2), in the harness's background mode, wherever a session waits on jobs or
agents, and start it again when it ends while work goes on. It takes the place
of a heartbeat that only sleeps.

Every POLL seconds it reads the working processes: those started from a shell
of the harness that have no children, waiters (SKIP) aside. A process is
silent while the count of bytes it has written, to files and pipes alike
(wchar of /proc/PID/io), does not grow. The watcher exits 1, names the
culprits and then the other processes, once

- a process has been silent for L minutes, 10 by default, or for G, 40 by
  default, where it is GHC or a linker, which write nothing while they work on
  one large module; it says whether the process used the CPU meanwhile, which
  tells a loop, or a measurement sized for days, from a process asleep;
- nothing has run for L minutes, no agent of the session having written to its
  transcript either: every job waits for another, or all have ended;
- given --slots, no process pinned to a slot's CPU has used it for L minutes.
  A slot is a file GLOB matches that holds one CPU's number, as the queue of a
  plan that reserves CPUs for builds may keep; most sessions have none.

Else it exits 0 after M minutes, 55 by default, inside the hour for which the
prompt cache is kept, with a line for each process. --now looks once, in well
under a second, prints how long each process has been silent and exits the same
way: for a wake of the session, or before saying that a job is running. The
times of silence go on from the last watcher's, by a file, so --now has them
from the watcher that runs; with no watcher before it every silence is 0.

A silence that is right, a server's, is passed over by --but at the next start,
and by a --now that is given the same. What it cannot see: a job that writes
and gets nowhere, and an agent that calls tools to no end. Exit 2: a wrong
argument, or the harness is no ancestor.
"""

import glob
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

POLL = 30
HARNESS = {'claude', 'node'}
SHELLS = {'bash', 'sh', 'zsh', 'dash'}
SKIP = SHELLS | HARNESS | {'sleep', 'flock', 'bwrap', 'timeout', 'tail',
                           'socat', 'ps'}
SLOW = {'ghc', 'ld', 'ld.lld', 'ld.gold', 'ld.bfd', 'collect2', 'as', 'cc1',
        'opt', 'llc'}
TICK = os.sysconf('SC_CLK_TCK')
SESSION = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
AGENTS = os.path.expanduser('~/.claude/projects/*/%s/subagents/agent-*.jsonl'
                            % (SESSION or '*'))
STATE = '/tmp/claude-1000/stall-watch-%s.json' % (SESSION or 'any')


def read(path):
    """The file's text, '' where it cannot be read, as of a process gone."""
    try:
        with open(path, errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


def table():
    """pid -> (parent, name, start, CPU seconds) of every process but the
    zombies."""
    out = {}
    for d in glob.glob('/proc/[0-9]*'):
        s = read(d + '/stat')
        if s:
            f = s[s.rindex(')') + 2:].split()
            if f[0] != 'Z':
                out[int(d[6:])] = (int(f[1]), s[s.index('(') + 1:s.rindex(')')],
                                   int(f[19]), (int(f[11]) + int(f[12])) / TICK)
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


def working(tab, top, me=None):
    """The processes without children, waiters aside, that a shell which TOP
    started leads to, or whose chain ends below TOP's, their starter gone."""
    parents = {v[0] for v in tab.values()}
    above = set(chain(tab, top))
    out = []
    for p, v in tab.items():
        if p in parents or v[1] in SKIP or p == me or p in above:
            continue
        up = [q for q in chain(tab, p) if q not in above]
        last = up[-1]
        if (tab[last][0] == top and tab[last][1] in SHELLS
                or tab[last][0] != top):
            out.append(p)
    return out


def args_of(pid):
    return ' '.join(read(f'/proc/{pid}/cmdline').replace('\0', ' ').split())


def written(pid):
    """The bytes the process has written, None where that cannot be read."""
    s = read(f'/proc/{pid}/io')
    return int(s.split('wchar:')[1].split()[0]) if 'wchar:' in s else None


def pinned(cpu):
    """pid -> CPU seconds of each process pinned to this CPU alone."""
    tab = table()
    return {p: tab[p][3] for p in tab
            if f'\nCpus_allowed_list:\t{cpu}\n' in read(f'/proc/{p}/status')}


def watch(minutes, limit, ghc, find, slots=None, agents=AGENTS, state=STATE,
          every=POLL):
    """(exit code, lines) of the watch the usage describes, over the processes
    find gives as pid -> (name, start, CPU seconds)."""
    began = moved = time.time()
    held = {}
    try:
        seen = {int(p): tuple(v) for p, v in json.loads(read(state)).items()}
    except ValueError:
        seen = {}
    while True:
        now, bad, note = time.time(), [], []
        procs = find()
        for p in list(procs):
            w = written(p)
            if w is None:
                del procs[p]
                continue
            name, start, cpu = procs[p]
            old = seen.get(p)
            if old is None or old[0] != start or old[1] != w:
                old = seen[p] = (start, w, now, cpu)
            quiet, used = now - old[2], cpu - old[3]
            line = (f'process {p} ({name}) has written nothing for '
                    f'{quiet / 60:.0f} min'
                    + ('' if not old[2] < now else
                       f', using {used / 60:.1f} min of CPU'
                       if used > 0.05 * quiet else ', asleep')
                    + f': {args_of(p)[:300]}')
            slow = name.split('-')[0] in SLOW
            (bad if quiet >= 60 * (ghc if slow else limit) else note).append(
                line)
        seen = {p: v for p, v in seen.items() if p in procs}
        if minutes:  # --now leaves the file to the watcher
            os.makedirs(os.path.dirname(state), exist_ok=True)
            with open(state + '.new', 'w') as fh:
                json.dump(seen, fh)
            os.replace(state + '.new', state)
        files = {f: read(f).strip() for f in glob.glob(slots or '')}
        held = {f: v for f, v in held.items() if f in files}
        for f, c in files.items():
            if c.isdigit():
                use = pinned(int(c))
                since, was = held.setdefault(f, (now, use))
                if use.keys() - was.keys() or sum(
                        use[p] - was[p] for p in use if p in was) > 0.02 * (
                        now - since):
                    held[f] = (now, use)
                elif now - since >= 60 * limit:
                    bad.append(f'slot {f}: nothing has used CPU {c} for '
                               f'{(now - since) / 60:.0f} min')
        if procs:
            moved = now
        last = max([moved] + [os.path.getmtime(f) for f in glob.glob(agents)
                              if os.path.exists(f)])
        if now - last >= 60 * limit:
            bad.append('nothing has run and no agent has moved for '
                       f'{(now - last) / 60:.0f} min')
        if bad:
            return 1, ['STALL'] + bad + (['the others:'] + note if note else [])
        if now - began >= 60 * minutes:
            return 0, ['no stall'] + (note or ['no working process'])
        time.sleep(every)


def self_test():
    """The choice of processes over tables written by hand; then real ones, a
    case a thread: one that writes, one in a loop, one asleep, GHC's limit, a
    slot used and one not, nothing at all, and a silence kept over a
    restart."""
    bad = []

    def check(what, want, got):
        if want != got:
            bad.append(what)
            print(f'FAIL {what}: expected {want!r}, got {got!r}')
    # 2 the harness, 10 its shell with a job 12 under a script and a waiter 13,
    # 20 a server of the harness's own, 30 a job whose shell is gone.
    tab = {1: (0, 'bwrap'), 2: (1, 'claude'), 10: (2, 'bash'),
           11: (10, 'python3'), 12: (11, 'ghc'), 13: (10, 'sleep'),
           20: (2, 'hypha-mcp'), 30: (1, 'cabal'), 14: (10, 'python3')}
    tab = {p: (*v, 0, 0.0) for p, v in tab.items()}
    check('the working processes', [12, 14, 30], sorted(working(tab, 2)))
    check('the watcher left out', [12, 30], sorted(working(tab, 2, 14)))
    check('the harness found', 2, harness(tab, 12))
    check('no harness above', None, harness(tab, 30))
    check('--now with --but', ([0, 3, 40], {5, 6}, ''),
          parse(['--now', '--but', '5,6', '--limit', '3']))
    with tempfile.TemporaryDirectory() as d:
        writes = 'import time\nwhile 1: print(1, flush=True); time.sleep(.1)'
        loop, sleeps = 'while 1: pass', 'import time; time.sleep(60)'
        cpu = next(c for c in os.sched_getaffinity(0) if not pinned(c))

        def run(i, code, name=None, pin=False):
            p = subprocess.Popen(
                (['taskset', '-c', str(cpu)] if pin else [])
                + [sys.executable, '-c', code], stdout=open(f'{d}/out{i}', 'w'))
            time.sleep(0.4)
            return p, name

        def case(i, what, codes, want, says, minutes, slot=False, twice=False,
                 name=None, pin=False):
            ps = [run(i, c, name, pin) for c in codes]

            def find():
                t = table()
                return {p.pid: (n or t[p.pid][1], *t[p.pid][2:])
                        for p, n in ps if p.pid in t}
            if slot:
                open(f'{d}/slot{i}', 'w').write(str(cpu))
            kw = dict(slots=f'{d}/slot{i}' if slot else None, agents='',
                      state=f'{d}/state{i}', every=0.2)
            if twice:
                watch(0.005, 1, 1, find, **kw)
                time.sleep(2)
            got = watch(minutes, 0.03, 0.2, find, **kw)
            for p, _ in ps:
                p.kill()
                p.wait()
            check(what, (want, True), (got[0], says in ' '.join(got[1])))
        ts = [threading.Thread(target=case, args=(i, *c[:5]), kwargs=c[5])
              for i, c in enumerate([
                  ('a process that writes', [writes], 0, 'written', 0.06, {}),
                  ('a loop', [loop], 1, 'of CPU', 0.2, {}),
                  ('a sleeper', [sleeps], 1, 'asleep', 0.2, {}),
                  ("GHC's longer limit", [loop], 0, 'ghc-10', 0.06,
                   {'name': 'ghc-10.1'}),
                  ('nothing at all', [], 1, 'nothing has run', 0.2, {}),
                  ('the others beside a stall', [sleeps, writes], 1,
                   'the others: process', 0.2, {}),
                  ('a silence over a restart', [loop], 1, 'of CPU', 0,
                   {'twice': True}),
              ])]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        # One after the other, both on the one CPU.
        case(8, 'a slot not used', [writes], 1, 'nothing has used', 0.2,
             slot=True)
        case(9, 'a slot in use', [writes, 'import time\nwhile 1:\n'
             '  print(1, flush=True)\n  for i in range(10**6): pass'], 0,
             'no stall', 0.06, slot=True, pin=True)
    print('stall-watch self-test:', 'FAILED' if bad else 'ok')
    return 1 if bad else 0


def parse(argv):
    """(minutes, limit and GHC's limit; the pids of --but; the slots' glob),
    --now being --minutes 0; a ValueError on a wrong argument."""
    now = argv[:1] == ['--now']
    argv = argv[now:] + ['--minutes', '0'] * now
    o = {'--minutes': '55', '--limit': '10', '--ghc': '40', '--but': '',
         '--slots': ''}
    if len(argv) % 2 or any(k not in o for k in argv[::2]):
        raise ValueError
    o.update(zip(argv[::2], argv[1::2]))
    return ([float(o[k]) for k in ('--minutes', '--limit', '--ghc')],
            {int(p) for p in o['--but'].split(',') if p}, o['--slots'])


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    try:
        nums, but, slots = parse(argv)
    except ValueError:
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    me = os.getpid()
    top = harness(table(), me)
    if top is None:
        print('stall-watch: no harness above this process: run it unsandboxed,'
              ' from a session', file=sys.stderr)
        return 2

    def find():
        t = table()
        return {p: t[p][1:] for p in working(t, top, me)
                if p not in but and 'stall-watch.py' not in args_of(p)}
    code, lines = watch(*nums, find, slots)
    print(time.strftime('%H:%M:%S'), '\n  '.join(lines), flush=True)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
