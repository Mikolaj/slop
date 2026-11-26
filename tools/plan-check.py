#!/usr/bin/env python3
"""Check a register of rulings: references that resolve, amendments readable
from both sides, quotes that are the user's own words, and the size of what
a session reads after a compaction.

Usage: python3 tools/plan-check.py RULINGS [OTHER ...] [--transcript JSONL]
                                   [--read FILE]... [--budget CHARS]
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

Exit 2: a usage error or a document that cannot be read. That the self-test
bites is mutants.py's to show.
"""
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
    for line in open(path, encoding='utf-8'):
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
    for b in bad:
        print(b)
    if not bad:
        print('ok:   every finding and missing quote of the scratch register,'
              ' and the read set\'s budget')
    return 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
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
    common.require_readable(argv + reads + ([tr] if tr else []))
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
