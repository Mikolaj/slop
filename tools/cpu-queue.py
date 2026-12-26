#!/usr/bin/env python3
"""Run a command on one of the CPUs that several sessions or agents share, when
its turn comes: one command on a CPU at a time.

    cpu-queue.py FOLDER MIB SECONDS PROGRAM ARGS...
    cpu-queue.py FOLDER --used [HOURS]

The first form waits until the command is first in the queue and a CPU is free,
then runs it there for at most SECONDS, each of its processes with at most MIB
of data (the queue does not add them up), and tells it the CPU's number in
QUEUE_CPU. The exit is the program's, 124 when the time was over, 137 when it
took a KILL to end it, 143 when a signal to cpu-queue.py ended the wait or the
run, 2 when nothing was queued. A run that is cut gets a TERM, and what is left
of it 10 s later a KILL. --used adds up the runs of the last HOURS, 24
by default, which leave a line each in FOLDER/used.

All who share the CPUs name one FOLDER and write its files, of which only cpus
is needed; what says none of the following is reported and passed over:

    cpus     the numbers of the CPUs, read at each try: while there is none,
             all wait, and a run goes on when its CPU is taken out
    first    lines WORD SECONDS, for what others wait for: a command with WORD
             in its folder or words is served as if it came so much earlier
    limits   lines `mib M`, the most a command may ask for; `short S E`, one of
             at most S SECONDS is served as if it came E seconds earlier; and
             `available M`, beside a running command another starts only with M
             MiB of MemAvailable, before those just started have taken theirs
    who      a regular expression: the first group that matches a run's words,
             else its folder, names it in --used, where else its folder does

The order is that of arrival plus SECONDS, less what `first` and `short` give.

A waiting command holds a lock (flock) on its ticket in FOLDER/queue, a running
one on the file FOLDER/CPU, which its processes inherit: so a CPU is taken until
the last of them is gone, whatever became of cpu-queue.py, and a ticket without
a lock is one whose owner is gone. No pid is looked at, which would say nothing
across sandboxes.
"""

import collections
import contextlib
import datetime
import fcntl
import glob
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

POLL = 2
CUT = ('124', '137', '143')
SAID = set()


def rows(path, good, words=False):
    """The words of each line of the file at PATH that GOOD takes, or with
    WORDS each word as a line; none where there is no file. Another line is
    reported, once."""
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            lines = [r for r in map(str.split, f) if r]
    except FileNotFoundError:
        return []
    if words:
        lines = [[w] for r in lines for w in r]
    for r in lines:
        if not good(r) and (path, *r) not in SAID:
            SAID.add((path, *r))
            print(f'cpu-queue: {path}: passed over: {" ".join(r)}',
                  file=sys.stderr, flush=True)
    return [r for r in lines if good(r)]


def lock(path, how=fcntl.LOCK_EX, make=0):
    """A descriptor with the lock of the file at PATH, None where another
    process has the lock or there is no file."""
    try:
        fd = os.open(path, os.O_RDWR | make, 0o666)
    except FileNotFoundError:
        return None
    try:
        fcntl.flock(fd, how | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def first(queue, mine):
    """Whether every ticket before MINE is one whose owner is gone; those are
    removed."""
    for name in sorted(n for n in os.listdir(queue) if n[0].isdigit()):
        if name == mine:
            return True
        fd = lock(f'{queue}/{name}')
        if fd is None and os.path.exists(f'{queue}/{name}'):
            return False
        if fd is not None:
            remove(f'{queue}/{name}')
            os.close(fd)
    return True


def remove(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def free_mib():
    with open('/proc/meminfo') as f:
        return next(int(r.split()[1]) >> 10 for r in f
                    if r.startswith('MemAvailable:'))


def take(folder, available):
    """(a free CPU of the list, the descriptor with its lock); None where there
    is none, or a command runs and less than AVAILABLE MiB are."""
    for cpu in rows(f'{folder}/cpus', lambda r: r[0].isdigit()
                    and int(r[0]) < os.cpu_count(), words=True):
        cpu = str(int(cpu[0]))
        held = lock(f'{folder}/{cpu}', make=os.O_CREAT)
        if held is None:
            continue
        if available and free_mib() < available:
            for other in os.listdir(folder):
                if other.isdigit() and other != cpu:
                    fd = lock(f'{folder}/{other}', fcntl.LOCK_SH)
                    if fd is None:
                        os.close(held)
                        return None
                    os.close(fd)
        return cpu, held
    return None


def early(folder, seconds, words, short):
    """The seconds by which `first` and `short` put a command forward."""
    lines = rows(f'{folder}/first', lambda r: len(r) == 2 and r[1].isdigit())
    return (next((int(s) for w, s in lines if w in words), 0)
            + (short[1] if seconds <= short[0] else 0))


def holders(path):
    """The other processes that hold the lock on the file at PATH; one that only
    tries for it has the file open too, but not the lock."""
    found = set()
    for fd in glob.glob('/proc/[0-9]*/fd/*'):
        pid = int(fd.split('/')[2])
        try:
            if pid != os.getpid() and os.readlink(fd) == path:
                with open(fd.replace('/fd/', '/fdinfo/')) as f:
                    if 'FLOCK' in f.read():
                        found.add(pid)
        except OSError:
            pass
    return found


def end_rest(path):
    """End what a run that was cut has left on the CPU of PATH. `timeout` is
    done once the program has ended: a process of it that ignored the TERM, or
    that is in a group of its own, as one under another `timeout`, goes on."""
    for sig in signal.SIGTERM, signal.SIGKILL:
        for pid in holders(path):
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, sig)
        deadline = time.monotonic() + 10
        while holders(path) and time.monotonic() < deadline:
            time.sleep(0.2)


def run(folder, mib, seconds, argv):
    """Queue ARGV and run it, as the usage says; the exit code."""
    numbers = {'mib': 1, 'available': 1, 'short': 2}
    limits = {r[0]: [*map(int, r[1:])] for r in rows(
        f'{folder}/limits', lambda r: len(r) - 1 == numbers.get(r[0])
        and all(w.isdigit() for w in r[1:]))}
    if mib > limits.get('mib', [mib])[0]:
        print(f'cpu-queue: at most {limits["mib"][0]} MiB', file=sys.stderr)
        return 2
    where, words = os.getcwd(), ' '.join([str(mib), str(seconds), *argv])
    # From here the signals wait until they are asked for, so that none comes
    # between two steps; one that the caller ignores, as nohup does, stays so.
    stops = [s for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
             if signal.getsignal(s) != signal.SIG_IGN]
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, [*stops, signal.SIGCHLD])
    queue, now = f'{folder}/queue', time.time_ns()
    os.makedirs(queue, exist_ok=True)
    came = now // 10**9 + seconds - early(folder, seconds, f'{where} {words}',
                                          limits.get('short', (0, 0)))
    mine = f'{came:012d}.{now % 10**9:09d}.{os.getpid()}'
    # Seen by the others, a name with a digit first, only once it is locked.
    ticket = lock(f'{queue}/.{mine}', make=os.O_CREAT)
    os.rename(f'{queue}/.{mine}', f'{queue}/{mine}')
    while not (got := first(queue, mine)
               and take(folder, limits.get('available', [0])[0])):
        if signal.sigtimedwait(stops, POLL):
            remove(f'{queue}/{mine}')
            return 143
    cpu, held = got

    def limit():
        os.sched_setaffinity(0, {int(cpu)})
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        most = resource.getrlimit(resource.RLIMIT_DATA)[1]
        most = min(mib << 20, most if most >= 0 else mib << 20)
        resource.setrlimit(resource.RLIMIT_DATA, (most, most))
    began = time.monotonic()
    child = subprocess.Popen(
        ['timeout', '-k', '10', str(seconds), *argv], preexec_fn=limit,
        pass_fds=[held], env={**os.environ, 'QUEUE_CPU': cpu})
    remove(f'{queue}/{mine}')
    os.close(ticket)
    while child.poll() is None:
        if signal.sigwait([*stops, signal.SIGCHLD]) != signal.SIGCHLD:
            child.terminate()  # timeout hands it on, and KILL 10 s after
            child.wait()
            child.returncode = 143
    if child.returncode == 143 or time.monotonic() - began >= seconds:
        end_rest(os.path.realpath(f'{folder}/{cpu}'))
    os.close(held)  # kept so far, or what end_rest finds may be another's
    code = child.returncode if child.returncode >= 0 else 128 - child.returncode
    use = resource.getrusage(resource.RUSAGE_CHILDREN)
    line = [time.strftime('%Y-%m-%dT%H:%M'), cpu,
            int(time.monotonic() - began), int(use.ru_utime + use.ru_stime),
            code, where, words[:300]]
    try:
        with open(f'{folder}/used', 'a', errors='replace') as f:
            f.write('\t'.join(' '.join(str(x).split()) for x in line) + '\n')
    except OSError as e:
        print(f'cpu-queue: the run left no line: {e}', file=sys.stderr)
    return code


def used(folder, hours):
    """Print the runs of the last HOURS added up by who made them, the longest
    first. The CPU time is that of processes somebody waited for, so a run
    that was cut may have used more, which >= says."""
    who = [r[0] for r in rows(f'{folder}/who', lambda r: len(r) == 1)]
    since = (datetime.datetime.now() - datetime.timedelta(hours=hours)
             ).strftime('%Y-%m-%dT%H:%M')
    total = collections.defaultdict(lambda: [0] * 5)
    try:
        with open(f'{folder}/used', encoding='utf-8', errors='replace') as f:
            lines = [r.rstrip('\n').split('\t', 6) for r in f]
    except FileNotFoundError:
        lines = []
    for when, _, wall, cpu, code, where, words in (
            r for r in lines if len(r) == 7 and r[0] >= since):
        m = who and (re.search(who[0], words) or re.search(who[0], where))
        name = next(filter(None, m.groups()), '?') if m else (
            '?' if who else where)
        for i, x in enumerate((int(wall), int(cpu or 0), code != '0',
                               not cpu or code in CUT, 1)):
            total[name][i] += x
    print(' runs  minutes  of CPU  not 0  who')
    for name, (wall, cpu, bad, cut, n) in sorted(
            total.items(), key=lambda x: -x[1][0]):
        cpu = '>=' * bool(cut) + f'{cpu / 60:.0f}'
        print(f'{n:5} {wall / 60:8.0f} {cpu:>7} {bad:6}  {name}')
    return 0 if total else 2


def self_test():
    """Each case in a folder of its own and a thread, on the one CPU: the
    order, a CPU that is taken, the bar of memory, what a signal does to a
    command that waits or runs, the limits, the exits, the tickets and the
    table."""
    bad, cpu = [], str(min(os.sched_getaffinity(0)))
    other = '1' if cpu == '0' else '0'
    top, started = tempfile.mkdtemp(), []

    def check(what, want, got):
        if want != got:
            bad.append(what)
            print(f'FAIL {what}: expected {want!r}, got {got!r}')

    def folder(name, **files):
        os.mkdir(f'{top}/{name}')
        for f, text in {'cpus': cpu, **files}.items():
            write(f'{top}/{name}/{f}', text)
        return f'{top}/{name}'

    def write(path, text):
        with open(path, 'w') as f:
            f.write(text)

    def start(d, *argv, by=(), at='.', **kw):
        started.append(subprocess.Popen(
            [sys.executable, *by, os.path.abspath(__file__), d, *argv],
            cwd=f'{d}/{at}', text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, **kw))
        return started[-1]

    def end(d, *argv, **kw):
        p = start(d, *argv, **kw)
        out, err = p.communicate(timeout=40)
        return p.returncode, out, err

    def until(what, seconds=20):
        deadline = time.monotonic() + seconds
        while not what() and time.monotonic() < deadline:
            time.sleep(0.05)
        return bool(what())

    def is_free(d, c=cpu):
        fd = lock(f'{d}/{c}', make=os.O_CREAT)
        if fd is not None:
            os.close(fd)
        return fd is not None

    def tickets(d):
        return os.path.isdir(d + '/queue') and os.listdir(d + '/queue')

    def order():
        d = folder('order', cpus='', limits='short 120 3600',
                   first='forward 1800')
        ps = [start(d, '9', str(s), 'sh', '-c', f'echo {n} in >> spans; '
                    f'sleep .1; echo {n} out >> spans', n)
              for n, s in (('last', 900), ('third', 500), ('forward', 900),
                           ('short', 100))]
        until(lambda: len([t for t in tickets(d) or () if t[0] != '.']) == 4)
        time.sleep(0.3)
        check('none runs without a CPU', False, os.path.exists(d + '/spans'))
        write(d + '/cpus', cpu)
        check('the exits in the queue', [0] * 4, [p.wait(40) for p in ps])
        check('the order, one at a time', ' '.join(
            f'{n} in {n} out' for n in ('short', 'forward', 'third', 'last')),
            ' '.join(open(d + '/spans').read().split()))
        check('tickets left', [], tickets(d))

    def taken():
        d = folder('taken', cpus=f'{other} x {cpu}', limits='available 1')
        held = lock(f'{d}/{other}', make=os.O_CREAT)
        check('the CPU that is free', (0, f'{cpu} {{{cpu}}}\n'), end(
            d, '99', '5', 'python3', '-c', 'import os; print(os.environ['
            '"QUEUE_CPU"], os.sched_getaffinity(0))', preexec_fn=lambda:
            os.sched_setaffinity(0, range(os.cpu_count())))[:2])
        check('a word that is no CPU', True,
              'passed over: x' in end(d, '9', '5', 'true')[2])
        write(d + '/limits', f'available {1 << 40}')
        p = start(d, '9', '5', 'true')
        time.sleep(3)
        check('too little memory beside another', None, p.poll())
        os.close(held)
        check('too little memory, but none runs', 0, p.wait(9))

    def stopped():
        d = folder('stopped')
        p = start(d, '9', '9', 'sh', '-c', 'echo $$ > pid; sleep 3; > late')
        until(lambda: os.path.exists(d + '/pid') and tickets(d) == [])
        check('a CPU in use', False, is_free(d))
        w = start(d, '9', '5', 'touch', 'late')
        until(lambda: tickets(d))
        p.send_signal(signal.SIGHUP)
        w.terminate()
        check('a signal', (143, 143), (p.wait(), w.wait()))
        check('the CPU after a signal', (True, []), (is_free(d), tickets(d)))
        check('the line of a run that was cut', [cpu, '143'],
              open(d + '/used').read().split('\t')[1:5:3])
        time.sleep(3.5)
        check('the program after a signal', False, os.path.exists(d + '/late'))

    def killed():
        d = folder('killed')
        p = start(d, '9', '9', 'sh', '-c', '> on; sleep 1.5')
        until(lambda: os.path.exists(d + '/on') and tickets(d) == [])
        p.kill()
        p.wait()
        check('the CPU while the program runs on', False, is_free(d))
        check('the CPU once it has ended', True, until(lambda: is_free(d)))
        write(d + '/cpus', '')
        p = start(d, '9', '5', 'true', preexec_fn=lambda: signal.signal(
            signal.SIGHUP, signal.SIG_IGN))
        until(lambda: tickets(d))
        p.send_signal(signal.SIGHUP)
        time.sleep(0.5)
        check('a signal that is ignored', None, p.poll())
        p.kill()
        p.wait()
        write(d + '/cpus', cpu)
        check('a ticket whose owner is gone', (1, 0, []), (
            len(tickets(d)), end(d, '9', '5', 'true')[0], tickets(d)))

    def stubborn():
        d = folder('stubborn')
        check('a program that ignores TERM', 137, end(
            d, '9', '1', 'sh', '-c', 'trap "" TERM; sleep 14; > late')[0])
        check('what it did after', False, os.path.exists(d + '/late'))

    def left():
        ds = [folder(n) for n in ('left at a signal', 'left at the time')]
        ps = [start(d, '9', s, 'sh', '-c', words) for d, s, words in zip(
            ds, '91', ('> on; timeout 14 sleep 14; > late',
                       '(trap "" TERM; sleep 14) & wait'))]
        until(lambda: os.path.exists(ds[0] + '/on'))
        with open(f'{ds[0]}/{cpu}') as f:
            started.append(subprocess.Popen(['sleep', '20'],
                                            pass_fds=[f.fileno()]))
            tries = started[-1]
        ps[0].terminate()
        check('the exits of runs that leave a process', [143, 124],
              [p.wait(20) for p in ps])
        check('the CPU after runs that leave a process', [True, True],
              [until(lambda: is_free(d), 1) for d in ds])
        check('one that has the file open without its lock', None,
              tries.poll())

    def exits():
        d = folder('exits', limits='mib 200')
        for want, *argv in (
                (0, '9', '5', 'true'), (7, '9', '5', 'sh', '-c', 'exit 7'),
                (124, '9', '1', 'sleep', '9'), (127, '9', '5', './none'),
                (139, '9', '5', 'sh', '-c', 'kill -SEGV $$'),
                (2, '201', '5', 'true'), (2, '9', '5s', 'true'),
                (2, '9', '0', 'true'), (2, '0', '5', 'true'), (2, '9', '5')):
            check(f'the exit of {argv}', want, end(d, *argv)[0])
        check('no folder', 2, end(top, '--used', 'x')[0])
        check('the seconds of a short run', ['0', '0'],
              open(d + '/used').read().split('\t')[2:4])
        os.mkdir(d + '/gone')
        check('a run that removes its folder', (3, d + '/gone'), (
            end(d, '9', '5', 'sh', '-c', 'rmdir "$PWD"; exit 3', at='gone')[0],
            open(d + '/used').read().split('\n')[-2].split('\t')[5]))
        os.rename(d + '/used', d + '/kept')
        os.mkdir(d + '/used')
        check('a run that can leave no line', 5, end(
            d, '9', '5', 'sh', '-c', 'exit 5')[0])
        fill = 'import time; x = bytearray(b"1") * (60 << 20); time.sleep(.5)'
        two = f"python3 -c '{fill}' & python3 -c '{fill}' && wait $!"
        check('MIB is for each process', (0, 1), (
            end(d, '100', '9', 'sh', '-c', two)[0],
            end(d, '50', '9', 'python3', '-c', fill)[0]))

    def ticket():
        d = folder('ticket', cpus='')
        p = start(d, '9', '5', 'true', by=['-c', """
import fcntl, runpy, sys, time
real = fcntl.flock
fcntl.flock = lambda *a: (time.sleep(1.5), real(*a))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')"""])
        until(lambda: tickets(d))
        check('a ticket without its lock', ['.'], [t[0] for t in tickets(d)])
        check('a ticket with it', True, until(
            lambda: tickets(d)[0][0].isdigit()))
        p.terminate()
        p.wait()

    def table():
        d = folder('table', who=r'job/(\w+)|(end)', used=''.join(
            f'2099-01-01T00:00\t2\t{w}\t{c}\t{s}\t/{at}\t{words}\n'
            for w, c, s, at, words in (
                (600, 0, 124, 'x', 'sh job/one'), (60, 60, 0, 'job/two', 'a'),
                (30, 30, 1, 'job/two', 'a'), (60, '', 0, 'x', 'the end'),
                (6, 6, 0, 'x', 'b'))) + '2001-01-01T00:00\t2\t6\t0\t0\t/z\tc\n'
            '2099-01-01T00:00\t2\t60')
        check('the table', """\
 runs  minutes  of CPU  not 0  who
    1       10     >=0      1  one
    2        2       2      1  two
    1        1     >=0      0  end
    1        0       0      0  ?
""", end(d, '--used')[1])
        os.unlink(d + '/who')
        check('the table by folder', ['/x', '/job/two'], [
            r.split()[-1] for r in end(d, '--used', '1')[1].split('\n')[1:-1]])
        os.unlink(d + '/used')
        check('no table', 2, end(d, '--used')[0])
    ts = [threading.Thread(target=t) for t in (
        order, taken, stopped, killed, stubborn, left, exits, ticket, table)]
    hook, threading.excepthook = threading.excepthook, lambda e: (
        bad.append(e), hook(e))
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    for p in started:
        p.kill()
        p.wait()
    shutil.rmtree(top)
    print('cpu-queue self-test:', 'FAILED' if bad else 'ok')
    return 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    folder, *rest = argv or ['']
    folder = os.path.abspath(folder)
    hours = rest[1] if len(rest) == 2 else '24'
    if not argv or not os.path.isdir(folder):
        print(f'cpu-queue: no folder {folder}', file=sys.stderr)
    elif rest[:1] == ['--used'] and len(rest) < 3 and hours.isdigit():
        return used(folder, int(hours))
    elif len(rest) > 2 and all(w.isdigit() and int(w) for w in rest[:2]):
        return run(folder, int(rest[0]), int(rest[1]), rest[2:])
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
