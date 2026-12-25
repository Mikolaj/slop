#!/usr/bin/env python3
"""Hold the processes of a Claude Code session, its agents' among them, to a
set of CPUs and to a limit of memory each, and report when memory runs short.

    session-limits.py [--cpus C,...] [--data MIB] [--process MIB] [--all MIB]
                      [--tmp MIB]

Run it unsandboxed (a sandboxed call sees no process but its own, and exits
2), in the harness's background mode, once in a session: it runs until the
harness is gone, exit 1. What is not given is not enforced. Every second,

--cpus     each thread that may run on another CPU is put back on these, with
           a line for the first of each program that had chosen others itself;
--data     each process without a limit of data (RLIMIT_DATA) gets this one,
           which its children inherit;
--process  a line names each process with more resident memory, once;
--all      a line says when all of them together have more, and
--tmp      when the file system of /tmp has more in use, which is memory too
           where that is a tmpfs, either at most every five minutes;

and, whatever is given, a line says when the kernel has killed a process of the
machine for want of memory, with the largest of the session's gone since.

The session's processes are those that the harness started and those whose
starter is gone, known by the session's id in their environment; the parts of
the harness and of its sandbox (PARTS) are left as they are. It stops nothing:
memguard.sh is what stops a chain while memory is short and lets it go on.
"""

import atexit
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import args_of, chain, harness, read, table  # noqa: E402

AGAIN = 300
ID = 'CLAUDE_CODE_SESSION_ID'
# The sandbox's wrapper, its proxies, and its helper, started by descriptor.
PARTS = {'bwrap', 'socat', '3'}


def members(tab, top, session):
    """The processes that TOP started, and those whose starter is gone, the
    parts and this one left out."""
    above, mark = set(chain(tab, top)), f'{ID}={session}'
    return [p for p in tab
            if p not in above and p != os.getpid()
            and tab[p][1] not in PARTS | {tab[top][1]}
            and (top in chain(tab, p) or session
                 and mark in read(f'/proc/{p}/environ').split('\0'))]


def largest(sizes):
    return ', '.join(f'{p} ({name}) {rss >> 20} MiB' for rss, p, name in
                     sorted(sizes, reverse=True)[:5]) or 'none'


def looks(top, limits, session, kind=resource.RLIMIT_DATA,
          vmstat='/proc/vmstat'):
    """Hold every process of the session once and yield the lines to print,
    again and again until the harness, TOP, is gone. LIMITS has the options
    by name, the CPUs as a set and the rest in bytes."""
    said, told, last, killed = set(), -AGAIN, [], float('inf')

    def over(name, size):
        return name in limits and size > limits[name]
    while top in (tab := table()):
        ours, news = members(tab, top, session), []
        # By what the harness may use, a choice is told from an inheritance.
        usual, cpus = os.sched_getaffinity(top), limits.get('cpus')
        for p in ours:
            name, start, _, rss = tab[p][1:]
            if over('process', rss):
                news.append(((p, start), 'TOO LARGE', p))
            try:
                for t in map(int, os.listdir(f'/proc/{p}/task') * bool(cpus)):
                    at = os.sched_getaffinity(t)
                    if at - cpus:
                        os.sched_setaffinity(t, at & cpus or cpus)
                        if at != usual:
                            news.append((name, 'put back from the CPUs '
                                         f'{sorted(at)}', p))
                soft, hard = resource.prlimit(p, kind)
                if soft == resource.RLIM_INFINITY and 'data' in limits:
                    resource.prlimit(p, kind, (limits['data'], hard))
            except (FileNotFoundError, ProcessLookupError):
                pass  # it, or a thread, has ended meanwhile
            except PermissionError as e:
                news.append(((name, e.errno), f'NOT HELD, {e.strerror}', p))
        out = [f'{what}: {p} ({tab[p][1]}), {tab[p][4] >> 20} MiB: '
               + args_of(p)[:200] for key, what, p in news
               if not (key in said or said.add(key))]
        sizes = [(tab[p][4], p, tab[p][1]) for p in ours]
        total, fs = sum(s[0] for s in sizes), os.statvfs('/tmp')
        tmp = (fs.f_blocks - fs.f_bfree) * fs.f_frsize
        if ((over('all', total) or over('tmp', tmp))
                and time.monotonic() >= told + AGAIN):
            told = time.monotonic()
            out.append(f'TOO MUCH: {total >> 20} MiB in {len(ours)} processes,'
                       f' {tmp >> 20} MiB in /tmp; the largest: '
                       + largest(sizes))
        kills = int(re.search(r'^oom_kill (\d+)', read(vmstat), re.M)[1])
        if kills > killed:
            out.append(f'KILLED FOR MEMORY by the kernel: {kills - killed}; of '
                       "the session's gone since: "
                       + largest(s for s in last if s[1] not in tab))
        killed, last = kills, sizes
        yield out


def self_test():
    """Real processes under this one in the harness's place: a thread on
    another CPU, limits of data given and kept, a large one whose name and
    argument are no UTF-8, one whose starter is gone and a stranger, a sum and
    /tmp too large, and a kill that a file in /proc/vmstat's place tells. The
    limit is RLIMIT_RSS, which the kernel does not use: a queue, or another of
    these, may have set that of data."""
    bad = []

    def check(what, want, got):
        if want != got:
            bad.append(what)
            print(f'FAIL {what}: expected {want!r}, got {got!r}')
    two = sorted(os.sched_getaffinity(0))[:2]
    if len(two) < 2:
        print('session-limits self-test: needs two CPUs, not run')
        return 2
    here, there = two
    me, pids = f'the-test-{os.getpid()}', []  # another may run beside it
    atexit.register(lambda: [os.kill(p, 9) for p in pids])
    with tempfile.TemporaryDirectory() as d:
        def job(name, code='', arg=b'', gone=False, session=None):
            """The pid of a process of this name that has run CODE."""
            code = ('import os, resource, sys, threading, time\n'
                    'open("/proc/self/comm", "wb").write(os.fsencode('
                    'sys.argv[1]))\n' + code + '\nopen(sys.argv[2] + ".new", '
                    '"w").write(str(os.getpid()))\nos.rename(sys.argv[2] + '
                    '".new", sys.argv[2])\ntime.sleep(60)')
            at, env = f'{d}/{len(pids)}', dict(os.environ)
            env.pop(ID, None)
            env.update({ID: session} if session else {})
            argv = [sys.executable, '-c', code, name, at, arg]
            p = subprocess.Popen((['sh', '-c', 'setsid "$@" &', 'sh'] if gone
                                  else []) + argv, env=env)
            while not os.path.exists(at):
                if p.poll():
                    raise RuntimeError(f'the job {name} did not start')
                time.sleep(0.02)
            pids.append(int(open(at).read()))
            return pids[-1]
        cut = b'job-of-a-name\xc5'
        threads = job('threads', 'threading.Thread(daemon=True, target=lambda: '
                      f'(os.sched_setaffinity(0, {{{there}}}), time.sleep(60))'
                      ').start()\ntime.sleep(.2)')
        keeps = job('keeps', 'resource.setrlimit(resource.RLIMIT_RSS, '
                    '(3 << 30, 3 << 30))')
        large = job(cut, 'x = bytearray(b"1") * (90 << 20)', cut)
        gone = job('gone', gone=True, session=me)
        other = job('other', gone=True, session='another')
        with open(f'{d}/vmstat', 'w') as f:
            f.write('pgfault 9\noom_kill 3\n')

        def data(p):
            return resource.prlimit(p, resource.RLIMIT_RSS)[0]

        def look(limits):
            return looks(os.getpid(), limits, me,
                         resource.RLIMIT_RSS, f'{d}/vmstat')
        check('the kind of limit', resource.RLIMIT_DATA, looks.__defaults__[0])
        held = look({'cpus': {here}, 'data': 2 << 30, 'process': 80 << 20})
        says = next(held)
        check('each thread on the CPUs', [{here}] * 2, [
            os.sched_getaffinity(int(t))
            for t in os.listdir(f'/proc/{threads}/task')])
        check('who had chosen others', [True], [
            f': {threads} (threads), ' in x for x in says if 'back from' in x])
        check('who is too large', [True], [
            f': {large} (job-of-a-name\ufffd), ' in x
            for x in says if 'TOO LARGE' in x])
        check('a limit where there was none', 2 << 30, data(large))
        check('a limit that was there', 3 << 30, data(keeps))
        check('one whose starter is gone', ({here}, 2 << 30),
              (os.sched_getaffinity(gone), data(gone)))
        check('a stranger', (set(two), resource.RLIM_INFINITY),
              (os.sched_getaffinity(other) & set(two), data(other)))
        check('nothing said twice', [], next(held))
        free = job('free')
        check('no limit, nothing done', ([], set(two)),
              (next(look({})), os.sched_getaffinity(free) & set(two)))
        for key, size in ('all', 50 << 20), ('tmp', -1):
            held = look({key: size})
            says = [' '.join(next(held)) for _ in range(2)]
            check(f'--{key}', (True, True, ''), (
                says[0].startswith('TOO MUCH: '),
                f'the largest: {large} (job' in says[0], says[1]))
        pids.remove(large)
        os.kill(large, 9)
        os.waitpid(large, 0)
        with open(f'{d}/vmstat', 'w') as f:
            f.write('pgfault 9\noom_kill 4\n')
        check('a kill', (True, []), (
            f'kernel: 1; of the session\'s gone since: {large} (job'
            in ' '.join(next(held)), next(held)))
        check('the harness gone', [], list(looks(large, {}, None)))
    check('the arguments', {'cpus': {0, 1}, 'data': 4 << 30, 'tmp': 0},
          parse(['--cpus', '0,1', '--data', '4096', '--tmp', '0']))
    for argv in (['--cpus'], ['--cpus', '99999'], ['--rss', '5'],
                 ['--data', '-1'], ['--cpus', '']):
        try:
            check(f'refused: {argv}', 'a ValueError', parse(argv))
        except ValueError:
            pass
    print('session-limits self-test:', 'FAILED' if bad else 'ok')
    return 1 if bad else 0


def parse(argv):
    """The limits by name, those of memory in bytes; a ValueError on a wrong
    argument."""
    out = {}
    for k, v in zip(argv[::2], argv[1::2]):
        if k == '--cpus':
            out['cpus'] = {int(c) for c in v.split(',')}
        elif k in ('--data', '--process', '--all', '--tmp') and v.isdigit():
            out[k[2:]] = int(v) << 20
        else:
            raise ValueError
    if len(argv) % 2 or not out.get('cpus', set()) <= {*range(os.cpu_count())}:
        raise ValueError
    return out


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    try:
        limits = parse(argv)
    except ValueError:
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    top = harness(table(), os.getpid())
    if top is None:
        print('session-limits: no harness above this process: run it'
              ' unsandboxed, from a session', file=sys.stderr)
        return 2
    for lines in looks(top, limits, os.environ.get(ID)):
        for line in lines:
            print(time.strftime('%H:%M:%S'), line, flush=True)
        time.sleep(1)
    print('session-limits: the harness is gone', flush=True)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
