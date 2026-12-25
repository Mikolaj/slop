#!/usr/bin/env python3
"""Check a register of rulings: references that resolve, amendments readable
from both sides, quotes that are the user's own words, and the size of what
a session reads after a compaction. And, for the state files of the method
~/.claude/main-session-2.md describes, write the index of the register's
second tier, print a chat item of the session's, and print the next finding
and chat item numbers.

Usage: python3 tools/plan-check.py RULINGS [OTHER ...] [--transcript JSONL]
                                   [--read FILE]... [--budget CHARS]
       python3 tools/plan-check.py index [DIR] [--register FILE]...
                                   [--split LIST INDEX AFTER]...
       python3 tools/plan-check.py item --transcript JSONL... N...
       python3 tools/plan-check.py next --transcript JSONL... [--findings FILE]
       python3 tools/plan-check.py --self-test

A register is a Markdown document holding entries "N. text", or "N, M. text"
for a merged entry, at line starts after its first "## " heading, and, before
that heading, a sentence beginning "Retired:" that lists the numbers dropped
("8, 16 and 50", "74 to 77"). An entry, and any OTHER document, cites entries
as "ruling N" or "rulings N, M and K to L". It prints, and exits 1 where 1, 2,
3 or 6 finds anything:

1. a reference, in RULINGS or an OTHER document, to a number that is neither
   an entry nor retired;
2. an amendment the other side does not cite: an entry that "amends" or is
   "amending" ruling N, or is "amended by" ruling N, the verb's first letter
   in either case, where entry N does not cite it; the clause is read to its
   semicolon, colon or full stop. The amended entry read alone would give
   the old rule. A pointer that amends nothing may be one-way;
3. an entry number used twice;
4. (information) a reference to a retired number.

With --transcript, a Claude Code session's transcript, it also prints:

5. each double-quoted string of 12 characters or more in RULINGS, the quotes
   paired paragraph by paragraph, that occurs in none of the user's words:
   the messages typed at the prompt, those sent while the session worked, and
   the question dialog's answers with their questions, compaction summaries
   left out; whitespace collapsed, and " ... " splitting a quote into parts
   each of which must occur. For eyeballing: a quote of a commit subject or
   of a file's text is legitimate.

With --read, given once for each file a session reads after a compaction
(the state file, the register, the open items), it also prints their size
together and:

6. that they hold more than --budget characters (200000 where none is
   given), with the largest of them: files that grow by accretion are
   caught when they are checked, not when a session has read them.

index, run in DIR (the working directory where none is given) after
an entry moves between the tiers, writes plan-rulings-index.md: a line
an entry of plan-rulings-done.md, under the entry's heading, its gist from
plan-src/gists.txt (`N: gist`, a line an entry, written by hand when the entry
moves; the file may be absent) or else its head, its text to its Words or its
Status. Each --register FILE is a register read beside plan-rulings.md; each
--split LIST INDEX AFTER writes the second tier's entries LIST names, a number
a line, to INDEX in place of plan-rulings-index.md, for reading after AFTER.
It writes plan-src/all-rulings.md too, the registers and the second tier
joined, which is the RULINGS a check is given. It refuses, exit 1,
a number standing in two of the files, a LIST naming a number the second tier
lacks or another LIST names, and an entry given two gists.

item prints chat item N of the session's replies whole, from the line that
opens it ("N.", "N.1." or "**N.**" at a line's start) to the next line opening
a top-level item or the reply's end, its last two occurrences with their times,
the newer last when a session's predecessors' transcripts are given before its
own; exit 1 where an item is found nowhere. next prints the next chat item
number, one past the highest top-level number that the last LAST replies with
one open a line with, and, given --findings, the next finding number, one past
the highest "N. YYYY-MM-DD" opening a line of FILE, or, where FILE numbers its
findings within sections, "S.N. YYYY-MM-DD", S.N with N one past the highest
of the highest section; opening a new section is the caller's. Both read the
transcripts from the end, one can be gigabytes long: next as far as those
replies, and item until it has two occurrences, or one and then LAST replies in
a row that number lower. An old item costs seconds, and one found nowhere the
whole of them.

Exit 2: a usage error or a document that cannot be read. That the self-test
bites is mutants.py's to show.
"""
import itertools
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

REF = re.compile(r'\b[Rr]ulings? (\d+(?:(?:, and |, | and | to )\d+)*)\b')
AMEND = re.compile(r'\b([Aa]mends|[Aa]mending|[Aa]mended by)\b([^;:]*?)(?=[;:]|\.\s|\.$|$)')


def flat(s):
    return ' '.join(s.split())


def refs(text):
    """The numbers a text cites as rulings: "rulings 1, 3 and 5 to 7"."""
    out = set()
    for lst in REF.findall(text):
        for a, b in re.findall(r'(\d+)(?: to (\d+))?', lst):
            out |= set(range(int(a), int(b or a) + 1))
    return out


def amendments(text):
    """The numbers a text says it amends, and those it says amend it."""
    amends, by = set(), set()
    for verb, clause in AMEND.findall(text):
        (by if verb.lower() == 'amended by' else amends).update(refs(clause))
    return amends, by


def register(text):
    """A register's entries (number to flattened text), its retired numbers
    and the numbers used twice."""
    head, _, body = text.partition('\n## ')
    retired = set()
    m = re.search(r'Retired:(.*?)(?:\.\s|\.$|$)', flat(head))
    if m:
        lst = re.sub(r'\d{4}-\d\d-\d\d|\d+\.\d+', '', m.group(1))
        for a, b in re.findall(r'(\d+) to (\d+)', lst):
            retired |= set(range(int(a), int(b) + 1))
        retired |= {int(x) for x in re.findall(r'\d+', lst)}
    ents, dup = {}, []
    for mm in re.finditer(r'(?m)^(\d+(?:, \d+)*)\. (.*?)(?=^\d+(?:, \d+)*\. |^## |\Z)',
                          body, re.S):
        for n in map(int, mm.group(1).split(', ')):
            if n in ents:
                dup.append(n)
            ents[n] = flat(mm.group(2))
    return ents, retired, dup


def findings(docs):
    """Checks 1 to 4 over [(name, text)], the register first: their lines,
    and whether 1 or 3 found anything."""
    ents, retired, dup = register(docs[0][1])
    out, bad = [], False
    for name, text in docs:
        for n in sorted(refs(flat(text))):
            if n not in ents and n not in retired:
                out.append(f'1. {name}: ruling {n} is neither an entry nor retired')
                bad = True
    for n in sorted(set(dup)):
        out.append(f'3. entry {n} is numbered twice')
        bad = True
    for n, t in sorted(ents.items()):
        amends, by = amendments(t)
        for verb, rs in (('amends', amends), ('is amended by', by)):
            for r in sorted(rs - {n}):
                if r in ents and n not in refs(ents[r]):
                    out.append(f'2. {n} {verb} {r}, which does not cite {n} back')
                    bad = True
        for r in sorted(refs(t) - {n}):
            if r in retired:
                out.append(f'4. {n} cites retired {r}')
    out.append(f'{len(ents)} entries, {len(retired)} retired numbers')
    return out, bad


def said(path):
    """The user's words in a transcript, whitespace collapsed."""
    words = []
    for line in open(path, encoding='utf-8', errors='replace'):
        if '"user"' not in line and '"queued_command"' not in line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get('isCompactSummary'):
            continue
        if o.get('type') == 'attachment':
            a = o.get('attachment') or {}
            if (a.get('type') == 'queued_command'
                    and (a.get('origin') or {}).get('kind') == 'human'
                    and isinstance(a.get('prompt'), str)):
                words.append(a['prompt'])
            continue
        if o.get('type') != 'user':
            continue
        c = (o.get('message') or {}).get('content')
        if isinstance(c, str):
            words.append(c)
            continue
        for b in c if isinstance(c, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get('type') == 'text':
                words.append(b.get('text', ''))
            elif b.get('type') == 'tool_result':
                x = b.get('content')
                if not isinstance(x, str):
                    x = ' '.join(i.get('text', '') for i in x or []
                                 if isinstance(i, dict))
                if ('questions have been answered' in x
                        or x.startswith('The user answered')):
                    words.append(x)
    return flat('\n'.join(words))


def quotes(text, hay):
    """The register's quotes of 12 characters or more, and those not found."""
    qs = [q for para in re.split(r'\n\s*\n', text)
          for q in re.findall(r'"([^"]*)"', flat(para)) if len(q) >= 12]
    miss = [q for q in qs
            if not all(p.strip() in hay for p in q.split(' ... ') if p.strip())]
    return qs, miss


def read_set(sizes, budget):
    """Check 6 over [(name, characters)]: its lines, and whether it fired."""
    total = sum(n for _, n in sizes)
    out = [f'read after a compaction: {total} characters, budget {budget}']
    if total > budget:
        name, n = max(sizes, key=lambda s: s[1])
        out.append(f'6. the files read after a compaction pass the budget by'
                   f' {total - budget} characters; the largest is {name}, {n}')
    return out, total > budget


# index: the register's second tier, one line an entry.

ENTRY = re.compile(r' ?(\d+(?:, \d+)*)\. ')
GIST_WIDTH = 260


class Refused(Exception):
    """A usage error: exit 2."""


class Inconsistent(Exception):
    """Registers index refuses to write: exit 1."""


def tier(text):
    """The text before the first heading, and [(heading, [(numbers, text)])]
    of an unwrapped register."""
    lines = text.split('\n')
    first = next((i for i, ln in enumerate(lines) if ln.startswith('## ')),
                 len(lines))
    sections, cur = [], None
    for ln in lines[first:]:
        if ln.startswith('## '):
            sections.append((ln, []))
            cur = None
            continue
        m = ENTRY.match(ln)
        if m:
            cur = [tuple(int(x) for x in m.group(1).split(', ')), ln]
            sections[-1][1].append(cur)
        elif cur is not None:
            cur[1] += '\n' + ln
    return '\n'.join(lines[:first]), sections


def numbers(sections):
    return [n for _, es in sections for ns, _ in es for n in ns]


def gist_of(text):
    """An entry's head: its text to its Words or Status, cut at GIST_WIDTH."""
    t = ENTRY.sub('', flat(text), count=1)
    for stop in (' Words:', ' Status:'):
        i = t.find(stop)
        if i > 0:
            t = t[:i]
    if len(t) > GIST_WIDTH:
        t = t[:GIST_WIDTH].rsplit(' ', 1)[0] + ' ...'
    return t


def read_gists(path):
    """`N: gist`, a line an entry, written by hand; none where PATH is
    absent."""
    out = {}
    if not os.path.exists(path):
        return out
    for ln in open(path, encoding='utf-8'):
        if ln.strip():
            n, g = ln.rstrip('\n').split(': ', 1)
            if int(n) in out:
                raise Inconsistent(f'{path}: {n} has two gists')
            out[int(n)] = g
    return out


def index(root, registers, splits):
    """Write ROOT's index of plan-rulings-done.md, one per split, and
    plan-src/all-rulings.md; their lines of report."""
    def read(name):
        text = open(os.path.join(root, name), encoding='utf-8').read()
        return common.unwrapped(text)[0]
    names = ['plan-rulings.md'] + registers
    texts = [read(n) for n in names]
    done = read('plan-rulings-done.md')
    tiers = [tier(t)[1] for t in texts] + [tier(done)[1]]
    owners = {}
    for name, secs in zip(names + ['plan-rulings-done.md'], tiers):
        for n in numbers(secs):
            if n in owners:
                raise Inconsistent(f'{n} stands in {owners[n]} and {name}')
            owners[n] = name
    ds = tiers[-1]
    dn = set(numbers(ds))
    picked = []
    for lst, _, _ in splits:
        ns = {int(x) for x in open(os.path.join(root, lst), encoding='utf-8')
              if x.strip()}
        if ns - dn:
            raise Inconsistent(f'{lst} lists {sorted(ns - dn)}, not in'
                               ' the second tier')
        for other, prev in picked:
            if ns & prev:
                raise Inconsistent(f'{lst} and {other} both list '
                              f'{sorted(ns & prev)}')
        picked.append((lst, ns))
    gists = read_gists(os.path.join(root, 'plan-src', 'gists.txt'))
    out = []
    lack = [ns for _, es in ds for ns, _ in es if ns[0] not in gists]
    stale = sorted(set(gists) - dn)
    if stale:
        out.append(f'gists of entries not in the second tier: {stale}')

    def write(path, title, after, pick):
        lines = ['# ' + title, '',
                 "One line an entry of the register's second tier, written by"
                 " ~/slop/tools/plan-check.py's index: read whole"
                 f' after `{after}`; open the entry in `plan-rulings-done.md`'
                 ' by its number before acting on what a line touches. Not'
                 ' edited by hand and not given to wrap80.']
        for h, es in ds:
            es = [(ns, t) for ns, t in es if pick(ns[0])]
            if es:
                lines += ['', h, '']
                lines += ['%s. %s' % (', '.join(map(str, ns)),
                                      gists.get(ns[0]) or gist_of(t))
                          for ns, t in sorted(es)]
        text = '\n'.join(lines) + '\n'
        with open(os.path.join(root, path), 'w', encoding='utf-8') as f:
            f.write(text)
        return len(text)

    apart = set().union(*(ns for _, ns in picked)) if picked else set()
    sizes = [write('plan-rulings-index.md', 'Index of plan-rulings-done.md',
                   'plan-rulings.md', lambda n: n not in apart)]
    for (lst, idx, after), (_, ns) in zip(splits, picked):
        sizes.append(write(idx, 'Index of plan-rulings-done.md: the entries'
                           f' read with {after}', after,
                           lambda n, ns=ns: n in ns))

    def body(text):
        ls = text.split('\n')
        first = next((i for i, ln in enumerate(ls) if ln.startswith('## ')),
                     len(ls))
        return '\n'.join(ls[first:]).rstrip('\n')
    joined = '\n\n'.join([texts[0].rstrip('\n')] + [body(t) for t in texts[1:]]
                         + [body(done)]) + '\n'
    os.makedirs(os.path.join(root, 'plan-src'), exist_ok=True)
    with open(os.path.join(root, 'plan-src', 'all-rulings.md'), 'w',
              encoding='utf-8') as f:
        f.write(joined)
    out.append(', '.join(f'{n} {len(numbers(s))}'
                         for n, s in zip(names + ['plan-rulings-done.md'],
                                         tiers))
               + f'; {len(lack)} without a gist, indexed by their heads;'
               f' {len(sizes)} index{"es" if len(sizes) > 1 else ""} written')
    return out


# item and next: the session's own replies.

# plan-check-02: the closing ** of "**N.**" stood between the dot and the
# space, so that form opened no item.
ITEM = r'(?m)^[ \t]*(?:\*\*)?%s\.(?:\d+\.)*(?:\*\*)?\s'
# plan-check-04: only "N." was read, so a log numbering its findings S.N gave
# next finding 1.
FINDING = re.compile(r'(?m)^(\d+)(?:\.(\d+))?\. 20\d\d-\d\d-\d\d\b')
# The replies that say where the numbering stands: more than one, since
# a reply can lapse and start again from 1.
LAST = 20


def replies(paths):
    """(timestamp, text) of every text block of the session's replies, the
    newest first, the transcripts read from the end (plan-check-05)."""
    for p in reversed(paths):
        for line in common.lines_backwards(p):
            if b'"assistant"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get('type') != 'assistant' or o.get('isSidechain'):
                continue
            for b in reversed((o.get('message') or {}).get('content') or []):
                if isinstance(b, dict) and b.get('type') == 'text':
                    yield o.get('timestamp') or '', b.get('text', '')


TOP = re.compile(r'(?m)^(?:\*\*)?\d+\.(?:\*\*)?\s')
ANY = re.compile(ITEM % r'(\d+)')


def highest(text):
    """The highest top-level number that TEXT opens a line with, or None."""
    return max((int(m.group(1)) for m in ANY.finditer(text)), default=None)


def items(paths, nums):
    """{N: [item N whole, from its first line to the next line opening
    a top-level item or the reply's end, the last two replies that open it,
    the newer last]}."""
    pats = {n: re.compile(ITEM % re.escape(n)) for n in nums}
    hits = {n: [] for n in nums}
    lower = 0
    for ts, text in replies(paths):
        want = [n for n in nums if len(hits[n]) < 2]
        if not want or lower >= LAST and all(hits.values()):
            break
        top = highest(text)
        if top is not None:
            lower = lower + 1 if top < min(map(int, want)) else 0
        for n in want:
            m = pats[n].search(text)
            if m:
                stamp = ts[:16].replace('T', ' ')
                first = text.find('\n', m.start())
                e = TOP.search(text, first) if first >= 0 else None
                hits[n].append(f'--- item {n}, reply at {stamp} UTC\n'
                               + text[m.start():e.start() if e else None]
                               .rstrip())
    return {n: h[::-1] for n, h in hits.items()}


def next_numbers(paths, findings_path=None):
    """(the next finding number or None, the next chat item number)."""
    tops = (t for t in map(highest, (text for _, text in replies(paths)))
            if t is not None)
    item = max(itertools.islice(tops, LAST), default=0)
    fin = None
    if findings_path:
        got = FINDING.findall(open(findings_path, encoding='utf-8').read())
        sub = [(int(s), int(n)) for s, n in got if n]
        if sub:
            s, n = max(sub)
            fin = f'{s}.{n + 1}'
        else:
            fin = max((int(s) for s, _ in got), default=0) + 1
    return fin, item + 1


def options(argv, flags):
    """argv without FLAGS' pairs, and {flag: [values]}."""
    got = {f: [] for f in flags}
    rest, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a in flags:
            k = flags[a]
            vals = argv[i + 1:i + 1 + k]
            if len(vals) != k:
                raise Refused(f'{a} wants {k} argument{"s" if k > 1 else ""}')
            got[a].append(vals if k > 1 else vals[0])
            i += 1 + k
        else:
            rest.append(a)
            i += 1
    return rest, got


def subcommand(argv):
    """Run index, item or next; their exit status."""
    cmd, argv = argv[0], argv[1:]
    if cmd == 'index':
        rest, o = options(argv, {'--register': 1, '--split': 3})
        if len(rest) > 1:
            raise Refused('index wants at most one directory')
        print('\n'.join(index(rest[0] if rest else '.', o['--register'],
                              o['--split'])))
        return 0
    rest, o = options(argv, {'--transcript': 1, '--findings': 1})
    if not o['--transcript']:
        raise Refused(f'{cmd} wants --transcript')
    common.require_there(o['--transcript'])
    common.require_readable(o['--findings'])
    if cmd == 'item':
        if not rest or not all(x.isdigit() for x in rest):
            raise Refused('item wants chat item numbers')
        hits = items(o['--transcript'], rest)
        for n in rest:
            print('\n'.join(hits[n]) if hits[n]
                  else f'--- item {n}: not found')
        return 0 if all(hits.values()) else 1
    if rest or len(o['--findings']) > 1:
        raise Refused('next wants --transcript and at most one --findings')
    fin, item = next_numbers(o['--transcript'],
                             o['--findings'][0] if o['--findings'] else None)
    print((f'next finding {fin}, ' if fin else '') + f'next chat item {item}')
    return 0


def self_test():
    """A scratch register, a document citing it and a transcript holding each
    form of the user's words, with every finding and missing quote required."""
    reg = ('# Rulings\n\nRetired: 7 and 9 to 11, their texts elsewhere. Run'
           ' python3 to check; next number 12.\n\n## Topic\n\n'
           '1. Use four CPUs. Words: "four" (M0, 2026-10-20 14:33); "use four'
           ' CPUs from now on" (M1). Status: amended by ruling 4.\n\n'
           '2. Never push. Words: "never push without my word" (D1); "never\n'
           'push ... my word" (M2). Status: in force; see ruling 6.\n\n'
           '3. A pointer to rulings 1 and 2. Status: in force.\n\n'
           '4. Six CPUs. Words: "you have six CPUs now" (Q1). Status: amends'
           ' ruling 1; rulings 2 to 3 stand.\n\n'
           '5. A first entry numbered 5.\n\n'
           '5. Cites ruling 9, retired, and ruling 1. Words: "this was only in'
           ' a summary" (M3). Status: in force.\n\n'
           '13. Eight CPUs. Status: amends ruling 2. Ruling 1 stands.\n\n'
           '14. A rule. Status: in force. Amended by ruling 3: see ruling 1.\n')
    other = ('See rulings 1, 2 and 8, ruling 7, ruling 10, ruling 12'
             ' and rulings 15 to 16.\n')
    want = {
        '1. plan.md: ruling 6 is neither an entry nor retired',
        '1. state.md: ruling 8 is neither an entry nor retired',
        '1. state.md: ruling 12 is neither an entry nor retired',
        '1. state.md: ruling 15 is neither an entry nor retired',
        '1. state.md: ruling 16 is neither an entry nor retired',
        '3. entry 5 is numbered twice',
        '2. 13 amends 2, which does not cite 13 back',
        '2. 14 is amended by 3, which does not cite 14 back',
        '4. 5 cites retired 9',
        '7 entries, 4 retired numbers',
    }
    lines = [
        {'type': 'user', 'message': {'role': 'user',
                                     'content': 'use four CPUs from now on'}},
        {'type': 'attachment', 'attachment': {
            'type': 'queued_command', 'prompt': 'you have six CPUs now',
            'origin': {'kind': 'human'}}},
        {'type': 'user', 'message': {'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': 'x',
             'content': 'The user answered: "Push?"="never push without my word"'}]}},
        {'type': 'user', 'isCompactSummary': True, 'message': {
            'role': 'user', 'content': 'this was only in a summary'}},
    ]
    bad = []
    got, fired = findings([('plan.md', reg), ('state.md', other)])
    if set(got) != want or not fired:
        bad.append(f'FAIL: findings {sorted(set(got) ^ want)} differ, fired {fired}')
    for tail, fire in (('see ruling 1', False), ('amends ruling 1', True)):
        got, fired = findings([('r.md', f'# R\n\n## T\n\n1. A rule.\n\n2. {tail}.\n')])
        if fired != fire:
            bad.append(f'FAIL: an entry that says "{tail}" alone gave {got}, fired {fired}')
    with tempfile.TemporaryDirectory() as t:
        tr = os.path.join(t, 'session.jsonl')
        with open(tr, 'w') as f:
            f.write(''.join(json.dumps(x) + '\n' for x in lines))
        qs, miss = quotes(reg, said(tr))
    if len(qs) != 5 or miss != ['this was only in a summary']:
        bad.append(f'FAIL: {len(qs)} quotes, missing {miss}; expected 5,'
                   ' missing only the summary\'s')
    over = read_set([('state.md', 60), ('plan.md', 50)], 100)
    if over != (['read after a compaction: 110 characters, budget 100',
                 '6. the files read after a compaction pass the budget by 10'
                 ' characters; the largest is state.md, 60'], True):
        bad.append(f'FAIL: a read set past its budget gave {over}')
    at = read_set([('state.md', 60), ('plan.md', 40)], 100)
    if at != (['read after a compaction: 100 characters, budget 100'], False):
        bad.append(f'FAIL: a read set at its budget gave {at}')
    bad += self_test_subcommands()
    for b in bad:
        print(b)
    if not bad:
        print('ok:   every finding and missing quote of the scratch register,'
              ' the read set\'s budget, and index, item and next')
    return 1 if bad else 0


def self_test_subcommands():
    """index over scratch tiers with a split, a merged entry, a gist and
    an entry without one; its refusals; item and next over a scratch
    transcript and findings log."""
    bad = []
    files = {
        'plan-rulings.md': '# R\n\nRetired: none.\n\n## Topic\n\n1. Rule one.\n',
        'plan-rulings-series.md': '# S\n\n## Topic\n\n2. Series rule.\n',
        'plan-rulings-done.md': (
            '# D\n\n## Topic\n\n3. Done three.\n   Words: "x". Status: done.\n'
            '\n4. Done four, the series\'.\n\n## Other\n\n5, 6. Merged five'
            ' and six. Status: done.\n\n7. Done seven, a long text\nwrapped'
            ' over two lines. Words: "y".\n'),
        'plan-src/gists.txt': '3: gist of three\n',
        'series.txt': '4\n',
    }
    want = {
        'plan-rulings-index.md': [
            '## Topic', '', '3. gist of three', '', '## Other', '',
            '5, 6. Merged five and six.',
            '7. Done seven, a long text wrapped over two lines.'],
        'series-index.md': ['## Topic', '', "4. Done four, the series'."],
    }
    split = ['--split', 'series.txt', 'series-index.md',
             'plan-rulings-series.md']
    with tempfile.TemporaryDirectory() as t:
        def put(fs):
            for p, text in fs.items():
                os.makedirs(os.path.dirname(os.path.join(t, p)), exist_ok=True)
                with open(os.path.join(t, p), 'w') as f:
                    f.write(text)
        put(files)
        try:
            out = index(t, ['plan-rulings-series.md'], [split[1:]])
        except (Refused, Inconsistent) as e:
            out = [f'refused: {e}']
        for p, lines in want.items():
            got = open(os.path.join(t, p)).read().split('\n')[4:-1]
            if got != lines:
                bad.append(f'FAIL: index wrote {p} as {got}, want {lines}')
        joined = open(os.path.join(t, 'plan-src', 'all-rulings.md')).read()
        if [n for n in '1234567' if f'\n{n}' not in joined] != ['6']:
            bad.append(f'FAIL: all-rulings.md lacks entries: {joined!r}')
        if not out[-1].startswith('plan-rulings.md 1, plan-rulings-series.md'
                                  ' 1, plan-rulings-done.md 5; 3 without'):
            bad.append(f'FAIL: index reported {out}')
        for change, why in (
                ({'plan-rulings.md': files['plan-rulings.md'] + '\n3. Again.\n'},
                 '3 stands in plan-rulings.md and plan-rulings-done.md'),
                ({'series.txt': '4\n9\n'}, 'series.txt lists [9]'),
                ({'plan-src/gists.txt': '3: a\n3: b\n'}, 'has two gists')):
            put(change)
            try:
                index(t, ['plan-rulings-series.md'], [split[1:]])
                bad.append(f'FAIL: index wrote despite "{why}"')
            except Inconsistent as e:
                if why not in str(e):
                    bad.append(f'FAIL: index refused "{e}", want "{why}"')
            put(files)
        tr = os.path.join(t, 's.jsonl')
        replies_ = ['12. **First.**\n   12.1. Sub.', 'Prose 99. not an item.',
                    '**14.** Bold.\n\n13. Late thirteen.']
        with open(tr, 'w') as f:
            for k, text in enumerate(replies_):
                f.write(json.dumps({
                    'type': 'assistant', 'timestamp': f'2026-12-01T10:0{k}:00Z',
                    'message': {'content': [{'type': 'text', 'text': text}]}})
                    + '\n')
            f.write(json.dumps({'type': 'user', 'message': {
                'content': '100. a user line is no item'}}) + '\n')
        fl = os.path.join(t, 'findings.md')
        with open(fl, 'w') as f:
            f.write('1. 2026-11-20 10:1x. Subject: a space after the date.\n\n'
                    '2. 2026-11-21, a comma.\n')
        got = next_numbers([tr], fl)
        if got != (3, 15):
            bad.append(f'FAIL: next gave {got}, want (3, 15)')
        # plan-check-04: findings numbered within sections, the highest
        # section's not the last written and 9 below 10.
        with open(fl, 'w') as f:
            f.write('1517.9. 2026-12-09, 12:00. Late.\n\n'
                    '1517.10. 2026-12-09, 12:05. Later.\n\n'
                    '1516.549. 2026-11-20, 18:1x. Earlier section.\n')
        got = next_numbers([tr], fl)
        if got != ('1517.11', 15):
            bad.append(f"FAIL: next gave {got}, want ('1517.11', 15)")
        hits = items([tr], ['12', '13', '99'])
        if (len(hits['12']) != 1 or not hits['12'][0].startswith(
                '--- item 12, reply at 2026-12-01 10:00 UTC\n12. **First.**')
                or not hits['13'] or hits['13'][0].split('\n')[1]
                != '13. Late thirteen.' or hits['99']):
            bad.append(f'FAIL: item gave {hits}')
        # plan-check-03: an item was cut at 1200 characters, and a long one
        # read as whole lost its later sub-items.
        tr2 = os.path.join(t, 'long.jsonl')
        long_ = ('20. **Long.**\n   20.1. ' + 'word ' * 300 + '\n```\nat column'
                 ' zero\n```\n   20.2. The last of twenty.\n21. Next.\n')
        with open(tr2, 'w') as f:
            f.write(json.dumps({
                'type': 'assistant', 'timestamp': '2026-12-01T11:00:00Z',
                'message': {'content': [{'type': 'text', 'text': long_}]}})
                + '\n')
        got = items([tr2], ['20'])['20']
        if len(got) != 1 or not got[0].endswith(
                '20.2. The last of twenty.') or '21.' in got[0]:
            bad.append(f'FAIL: item 20 printed as {got!r:.200}...'
                       f'{got[0][-80:] if got else ""!r}')
        # plan-check-05: the transcripts are read from the end and no further
        # than the answer needs, a subagent's replies among them no session's.
        old, new = (os.path.join(t, f'{x}.jsonl') for x in ('old', 'new'))
        for path, rows in (
                (old, ['900. A lapse.', '29. Early.', '30. First.']
                 + ['5. Low.'] * 500),
                (new, ['30. Second.\n31. Once.', 'No number.', '1. A lapse.',
                       '40. ' + 'long ' * 300000, '30. Third.'])):
            with open(path, 'w') as f:
                f.write(''.join(json.dumps(
                    {'type': 'assistant', 'isSidechain': side, 'message': {
                        'content': [{'type': 'text', 'text': text}]}}) + '\n'
                    for text in rows for side in (True, False)))
        got = {n: [h.split('\n')[1] for h in hs] for n, hs in
               items([old, new], ['30', '31', '29', '900', '77']).items()}
        if got != {'30': ['30. Second.', '30. Third.'], '31': ['31. Once.'],
                   '29': ['29. Early.'], '900': ['900. A lapse.'], '77': []}:
            bad.append(f'FAIL: items over two transcripts gave {got}')
        read, lines = common.lines_backwards, []
        common.lines_backwards = lambda p: (
            lines.append(x) or x for x in read(p))
        try:
            for what, run, want in (
                    ('next', lambda: next_numbers([old, new])[1], 41),
                    ('item', lambda: len(items([old, new], ['31'])['31']), 1)):
                lines.clear()
                got = run()
                if got != want or len(lines) > 100:
                    bad.append(f'FAIL: {what} over two transcripts gave {got},'
                               f' {len(lines)} lines read')
        finally:
            common.lines_backwards = read
    return bad


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    if argv and argv[0] in ('index', 'item', 'next'):
        try:
            return subcommand(argv)
        except Refused as e:
            print(f'plan-check {argv[0]}: {e}', file=sys.stderr)
            return 2
        except Inconsistent as e:
            print(f'plan-check {argv[0]}: refused: {e}', file=sys.stderr)
            return 1
    tr = None
    if '--transcript' in argv:
        i = argv.index('--transcript')
        tr = argv[i + 1:i + 2]
        if not tr:
            print('--transcript wants a file', file=sys.stderr)
            return 2
        tr = tr[0]
        argv = argv[:i] + argv[i + 2:]
    reads, budget = [], 200000
    for flag in ('--read', '--budget'):
        while flag in argv:
            i = argv.index(flag)
            val = argv[i + 1:i + 2]
            if not val or (flag == '--budget' and not val[0].isdigit()):
                want = 'file' if flag == '--read' else 'number'
                print(f'{flag} wants a {want}', file=sys.stderr)
                return 2
            if flag == '--read':
                reads.append(val[0])
            else:
                budget = int(val[0])
            argv = argv[:i] + argv[i + 2:]
    if not argv:
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    common.require_there([tr] if tr else [])
    common.require_readable(argv + reads)
    docs = [(p, open(p, encoding='utf-8').read()) for p in argv]
    out, bad = findings(docs)
    print('\n'.join(out))
    if tr:
        qs, miss = quotes(docs[0][1], said(tr))
        for q in miss:
            print(f'5. quote not in the user\'s words: "{q[:100]}"')
        print(f'{len(qs)} quotes, {len(miss)} not found')
    if reads:
        sizes = [(p, len(open(p, encoding='utf-8').read())) for p in reads]
        lines, over = read_set(sizes, budget)
        print('\n'.join(lines))
        bad = bad or over
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
