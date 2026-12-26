#!/usr/bin/env python3
"""Print the context, in tokens, of the conversation whose Bash call runs this,
a main session's or a subagent's; or, with --agents, of each agent of the
session.

    ctx-size.py [--cap N] WORD
    ctx-size.py [--cap N] --agents [--minutes M]

WORD is a word fresh to the call, typed literally in its command line, not
a shell expansion, which the transcript records unexpanded. The harness
writes the call's tool_use, WORD in it, into its conversation's transcript
under ~/.claude/projects as the command starts, for an unsandboxed command
as late as 0.09 s after (measured 2026-11-20), and its tool_result only when
the call returns. So the tool waits SETTLE seconds and takes the transcript
whose tail holds a Bash call with WORD in its command and no result yet (a
parent's brief naming WORD is not one, nor a finished call whose command
holds WORD too, another agent's or the caller's own), re-reading every
POLL seconds for up to RETRY more while it finds none. A call run in the
harness's background mode returns at once with a STUB, its only result, and
counts as running for good. The tool prints the input of the request that
made the call: its input, cache creation and cache read tokens together,
which is what each later call of that conversation re-reads.
With --cap, a context over N tokens adds "over the cap" and exits 3, else 0;
such a call in no transcript, or in more than one, exits 2.

--agents lists the session's agents, a workflow's too, the largest first: the
input of each one's last request, its requests, its name and its first words.
One that has written nothing for M minutes is left out, 70 by default, since
one that waits for a job can be silent for an hour; the first line counts those
and names the largest. With --cap, one listed with more than N tokens is marked
OVER and the exit is 3, else 0; none to list exits 2.

Only the transcripts of CLAUDE_CODE_SESSION_ID's session are searched where it
is set, a subagent's Bash carrying its parent session's: those written in the
last RECENT seconds, a call in the foreground lasting ten minutes at most, and
of each only its last TAIL bytes, the call being its newest entry. A session
can have thousands of agents behind it. --agents reads the whole of those that
it lists, and of the others the end, back to the last request.
"""

import contextlib
import glob
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

ROOT = os.path.expanduser('~/.claude/projects')
TAIL = 8 << 20
RECENT = 900
STUB = 'Command running in background with ID: '
SETTLE, RETRY, POLL = 0.5, 3.0, 0.15


def text_of(c):
    """The text of the content of C, a tool_result or a message: a string or
    a list of blocks."""
    r = c.get('content')
    if isinstance(r, list):
        return ''.join(b.get('text', '') for b in r if isinstance(b, dict))
    return r if isinstance(r, str) else ''


def transcripts(root, session):
    """The session's transcript and its agents', those of a workflow a
    directory further down; every session's where SESSION is not known."""
    s = session or '*'
    return (glob.glob(os.path.join(root, '*', s + '.jsonl'))
            + glob.glob(os.path.join(root, '*', s, 'subagents', '**',
                                     'agent-*.jsonl'), recursive=True))


def silence(path):
    """The seconds since the transcript at PATH was last written."""
    return time.time() - os.path.getmtime(path)


def text_from(path, size=None):
    """The text of the transcript at PATH, or of its last SIZE bytes."""
    with open(path, 'rb') as f:
        f.seek(max(0, os.path.getsize(path) - size) if size else 0)
        return f.read().decode('utf-8', 'replace')


def entries(text, *marks):
    """The entries with a message of the transcript lines TEXT that hold one
    of MARKS. A line that is no JSON is passed over: the last can be half
    written, and the first of a tail is cut."""
    for line in text.split('\n'):
        if any(m in line for m in marks):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict) and isinstance(d.get('message'), dict):
                yield d


def input_of(d):
    """The input tokens of the request that made entry D, 0 where none did."""
    u = d['message'].get('usage') or {}
    return sum(u.get(k) or 0 for k in ('input_tokens',
                                       'cache_creation_input_tokens',
                                       'cache_read_input_tokens'))


def runs_word(d, word):
    """The ids of entry D's Bash calls whose command holds WORD, D being an
    assistant's: a parent's brief or a reply quoting the word is no call."""
    content = d['message'].get('content')
    if d.get('type') != 'assistant' or not isinstance(content, list):
        return []
    return [c.get('id') for c in content if isinstance(c, dict) and (
        c.get('type') == 'tool_use' and c.get('name') == 'Bash'
        and word in str((c.get('input') or {}).get('command', '')))]


def context_of(path, word):
    """The input tokens of the last Bash call in PATH's tail whose command
    holds WORD and which has no tool_result there but a STUB, or None."""
    calls, done = [], set()
    for d in entries(text_from(path, TAIL), word, 'tool_result'):
        content = d['message'].get('content')
        if isinstance(content, list):
            done.update(c.get('tool_use_id') for c in content
                        if isinstance(c, dict)
                        and c.get('type') == 'tool_result'
                        and not text_of(c).startswith(STUB))
        if d['message'].get('usage'):
            calls += [(i, input_of(d)) for i in runs_word(d, word)]
    pending = [n for i, n in calls if i not in done]
    return pending[-1] if pending else None


def run(word, cap, root, session, out, settle=SETTLE, retry=RETRY):
    time.sleep(settle)
    deadline = time.monotonic() + retry
    while True:
        hits = [(p, n) for p in transcripts(root, session)
                if silence(p) < RECENT for n in [context_of(p, word)]
                if n is not None]
        if hits or time.monotonic() >= deadline:
            break
        time.sleep(POLL)
    if len(hits) != 1:
        print(f'ctx-size: {word!r} in {len(hits)} transcripts, not one'
              + ''.join(f'\n  {p}' for p, _ in hits)
              + ('' if hits else '; type it literally, a fresh word'),
              file=out)
        return 2
    path, n = hits[0]
    over = cap is not None and n > cap
    print(f'context {n} tokens ({os.path.basename(path)})'
          + (f', over the cap of {cap}' if over else ''), file=out)
    return 3 if over else 0


def last_input(path):
    """The input tokens of the last request in the transcript at PATH, read
    from its end; 0 where it has none."""
    for line in common.lines_backwards(path, 1 << 16):
        for d in entries(line.decode('utf-8', 'replace'), '"usage"'):
            if input_of(d):
                return input_of(d)
    return 0


def agent(path):
    """(input tokens of its last request, its requests, its first words) of
    the agent whose transcript is at PATH; a request has an entry for each
    block of its reply, all with one id."""
    text = text_from(path)
    sizes = {d['message'].get('id'): input_of(d)
             for d in entries(text, '"usage"') if input_of(d)}
    first = next((text_of(d['message']) for d in entries(text, '"user"')), '')
    return ([*sizes.values()] or [0])[-1], len(sizes), ' '.join(
        first.split())[:70]


def agents(cap, minutes, root, session, out):
    """List the agents as the usage says; the exit code."""
    rows, silent = [], []
    for path in transcripts(root, session):
        name = os.path.basename(path)[:-len('.jsonl')]
        if not name.startswith('agent-'):
            continue
        idle = silence(path) / 60
        if idle <= minutes:
            rows.append((*agent(path), name))
        else:
            silent.append((last_input(path), idle, name[6:]))
    print(f'{len(rows)} agents wrote in the last {minutes:g} minutes; '
          f'left out: {len(silent)}'
          + (', the largest with {} tokens, silent for {:.0f} minutes, {}'
             .format(*max(silent)) if silent else ''), file=out)
    over = 0
    for size, requests, first, name in sorted(rows, reverse=True):
        past = cap is not None and size > cap
        over += past
        print(f'{"OVER" * past:5}{size:7} tokens {requests:4} requests  '
              f'{name[6:]}  {first}', file=out)
    return 2 if not rows else 3 if over else 0


def self_test():
    """A session's main transcript and six subagents', the word in one
    subagent's running Bash call, in another's finished one and in the main
    transcript's brief and Monitor command: the running call's sum
    is printed, the cap judged both ways, and an absent word or one in two
    transcripts' running calls refused; a call whose only result is a STUB,
    as a string or as a text block, is running. Those read with no wait;
    a caller's entry appended after the tool started is waited for, by the
    re-reads where no other running call holds its word and by the first
    wait where one does. An agent of a workflow is found, and a result with
    a line separator in it read. Then --agents over a second session's."""
    import io
    import threading
    with tempfile.TemporaryDirectory() as root:
        sess = os.path.join(root, 'proj', 'S1')
        os.makedirs(os.path.join(sess, 'subagents'))

        def entry(word, i, c, r, tool='Bash', key='command'):
            return json.dumps({'type': 'assistant', 'message': {
                'usage': {'input_tokens': i, 'cache_creation_input_tokens': c,
                          'cache_read_input_tokens': r},
                'content': [{'type': 'tool_use', 'name': tool,
                             'id': f'{word}-{i}-{c}-{r}-{tool}',
                             'input': {key: 'ctx-size.py ' + word}}]}})
        with open(sess + '.jsonl', 'w') as f:
            f.write(entry('w0', 1, 2, 300000) + '\n'
                    + entry('w1', 5, 5, 5, 'Agent', 'prompt') + '\n'
                    + entry('w1', 6, 6, 6, 'Monitor') + '\n')
        with open(os.path.join(sess, 'subagents', 'agent-a.jsonl'), 'w') as f:
            f.write(entry('w1', 1, 10, 100) + '\n'
                    + json.dumps({'type': 'user', 'message': {'content': 'w1'}}) + '\n'
                    + entry('w1', 3, 2000, 250000) + '\n')
        with open(os.path.join(sess, 'subagents', 'agent-b.jsonl'), 'w') as f:
            f.write(entry('w2', 1, 1, 1) + '\n' + entry('w0', 1, 1, 1) + '\n')
        def result(tid, content):
            return json.dumps({'type': 'user', 'message': {'content': [
                {'type': 'tool_result', 'tool_use_id': tid,
                 'content': content}]}})
        with open(os.path.join(sess, 'subagents', 'agent-c.jsonl'), 'w') as f:
            f.write(entry('w1', 7, 7, 7) + '\n'
                    + result('w1-7-7-7-Bash', 'context 21 tokens') + '\n')
        with open(os.path.join(sess, 'subagents', 'agent-d.jsonl'), 'w') as f:
            f.write(entry('w3', 8, 8, 8) + '\n'
                    + result('w3-8-8-8-Bash', STUB + 'b1.') + '\n'
                    + entry('w4', 9, 9, 9) + '\n'
                    + result('w4-9-9-9-Bash',
                             [{'type': 'text', 'text': STUB + 'b2.'}]) + '\n')
        with open(os.path.join(sess, 'subagents', 'agent-e.jsonl'), 'w') as f:
            f.write(entry('w4', 4, 4, 4) + '\n')
        # ctx-size-07: one that has been silent for longer than a call lasts.
        long_ago = os.path.join(sess, 'subagents', 'agent-j.jsonl')
        with open(long_ago, 'w') as f:
            f.write(entry('w1', 9, 9, 9) + '\n')
        os.utime(long_ago, (time.time() - 3600,) * 2)
        flow = os.path.join(sess, 'subagents', 'workflows', 'wf_1')
        os.makedirs(flow)
        with open(os.path.join(flow, 'agent-i.jsonl'), 'w') as f:
            f.write(entry('w7', 1, 1, 5) + '\n' + entry('w8', 1, 1, 6) + '\n'
                    + result('w8-1-1-6-Bash', 'a\u2028b').replace(
                        '\\u2028', '\u2028') + '\n')
        checks = [
            (('w1', None), 0, 'context 252003 tokens (agent-a.jsonl)'),
            (('w1', 250000), 3, 'context 252003 tokens (agent-a.jsonl), over the cap of 250000'),
            (('w1', 252003), 0, 'context 252003 tokens (agent-a.jsonl)'),
            (('w9', None), 2, "ctx-size: 'w9' in 0 transcripts"),
            (('w0', None), 2, "ctx-size: 'w0' in 2 transcripts"),
            (('w3', None), 0, 'context 24 tokens (agent-d.jsonl)'),
            (('w4', None), 2, "ctx-size: 'w4' in 2 transcripts"),
            (('w7', None), 0, 'context 7 tokens (agent-i.jsonl)'),
            (('w8', None), 2, "ctx-size: 'w8' in 0 transcripts"),
        ]
        bad = 0
        for (word, cap), rc, want in checks:
            out = io.StringIO()
            got = run(word, cap, root, 'S1', out, 0, 0)
            if got != rc or not out.getvalue().startswith(want):
                print(f'FAIL {word} cap={cap}: exit {got}, {out.getvalue()!r}')
                bad += 1

        def late(name, line, after):
            def append():
                with open(os.path.join(sess, 'subagents', name), 'a') as f:
                    f.write(line + '\n')
            t = threading.Timer(after, append)
            t.start()
            return t
        with open(os.path.join(sess, 'subagents', 'agent-g.jsonl'), 'w') as f:
            f.write(entry('w6', 6, 6, 6) + '\n')
        for word, line, name, settle, retry, rc, want in [
                ('w5', entry('w5', 5, 5, 50), 'agent-f.jsonl', 0, 1.0, 0,
                 'context 60 tokens (agent-f.jsonl)'),
                ('w6', entry('w6', 1, 1, 1), 'agent-h.jsonl', 0.3, 0, 2,
                 "ctx-size: 'w6' in 2 transcripts")]:
            t = late(name, line, 0.1)
            out = io.StringIO()
            got = run(word, None, root, 'S1', out, settle, retry)
            t.join()
            if got != rc or not out.getvalue().startswith(want):
                print(f'FAIL late {word}: exit {got}, {out.getvalue()!r}')
                bad += 1
        out = io.StringIO()
        if run('w2', None, root, 'S2', out, 0, 0) != 2:
            print('FAIL: another session searched')
            bad += 1

        def write(name, requests, size, minutes, big=0):
            path = os.path.join(root, 'proj', 'S3', 'subagents',
                                f'{name}.jsonl')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            lines = [{'type': 'user', 'message': {'content': [
                {'type': 'text', 'text': f'You are\n{name[-4:]}'}]}}] + [
                {'type': 'assistant', 'message': {'id': f'm{i}', 'usage': {
                    'input_tokens': 1, 'cache_read_input_tokens':
                    size - requests + i}}}
                for i in range(requests) for _ in range(3)] + [
                result('t', 'x' * big)] * bool(big)
            with open(path, 'wb') as f:  # the last line cut inside a letter
                f.write(b''.join((d if isinstance(d, str) else json.dumps(d))
                                 .encode() + b'\n' for d in lines)
                        + b'{"type":"user","message":{"content":"\xc5')
            os.utime(path, (time.time() - 60 * minutes,) * 2)
        write('../../S3', 9, 700000, 0)
        write('agent-busy', 22, 100000, 0)
        write('agent-wait', 5, 513000, 40)
        write('agent-done', 4, 520000, 200, 300000)
        write('agent-tiny', 2, 1000, 300)
        write('workflows/wf_1/agent-flow', 1, 100001, 10)
        write('workflows/wf_1/journal', 1, 900000, 10)
        left = (', the largest with 520000 tokens, silent for 200 minutes,'
                ' done\n')
        wait = ' 513000 tokens    5 requests  wait  You are wait\n'
        rest = ('      100001 tokens    1 requests  flow  You are flow\n'
                '      100000 tokens   22 requests  busy  You are busy\n')
        three = '3 agents wrote in the last 70 minutes; left out: 2' + left
        for sess, cap, minutes, rc, want in (
                ('S3', 450000, 70, 3, three + 'OVER ' + wait + rest),
                ('S3', 513000, 70, 0, three + '     ' + wait + rest),
                ('S3', None, 70, 0, three + '     ' + wait + rest),
                ('S3', 450000, 30, 0, '2 agents wrote in the last 30 minutes;'
                 ' left out: 3' + left + rest),
                ('S4', None, 70, 2, '0 agents wrote in the last 70 minutes;'
                 ' left out: 0\n')):
            out = io.StringIO()
            got = agents(cap, minutes, root, sess, out)
            if (got, out.getvalue()) != (rc, want):
                print(f'FAIL agents of {sess}, {cap}, {minutes}: exit {got},\n'
                      + out.getvalue())
                bad += 1
    for argv in (['--agents', 'w1'], ['--agents', '--minutes'],
                 ['--agents', '--limit', '5'], ['w1', '--agents'], []):
        out = io.StringIO()  # a list without agents ends in 2 as well
        with contextlib.redirect_stderr(io.StringIO()):
            with contextlib.redirect_stdout(out):
                got = main(argv)
        if (got, out.getvalue()) != (2, ''):
            print(f'FAIL: {argv} taken')
            bad += 1
    print('ctx-size self-test:', 'FAILED' if bad else 'ok')
    return 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    cap, session = None, os.environ.get('CLAUDE_CODE_SESSION_ID')
    if len(argv) >= 3 and argv[0] == '--cap' and argv[1].isdigit():
        cap, argv = int(argv[1]), argv[2:]
    if argv[:1] == ['--agents'] and (len(argv) == 1 or len(argv) == 3 and (
            argv[1] == '--minutes' and argv[2].isdigit())):
        minutes = int(argv[2]) if argv[1:] else 70
        return agents(cap, minutes, ROOT, session, sys.stdout)
    if len(argv) != 1 or argv[0].startswith('-'):
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    return run(argv[0], cap, ROOT, session, sys.stdout)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
