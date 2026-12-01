#!/usr/bin/env python3
"""The object and assembly files of two builds by two compilers, compared
with what the compiler's identity puts into them masked.

Usage: python3 tools/obj-diff.py [--all] [--ext EXT]... [--procs] [--show REGEX]
           [--sections] DIR_A DIR_B
       python3 tools/obj-diff.py [--all] [--procs] [--show REGEX] [--sections]
           FILE_A FILE_B
       python3 tools/obj-diff.py --self-test

Every file ending in `.o`, `.dyn_o`, `.p_o` or `.s` under DIR_A is compared
with the file at the same relative path under DIR_B. Masked first, in both:
a GHC version whose third component is a date, as `10.1.20261030`, which
a development GHC takes from its commit's date and writes into an assembly
file's `.ident` and an object's `.comment`; and every run of 64 hex digits,
a cabal unit id's hash, which covers that version and stands in the symbols
of the packages a program links. So builds by compilers from commits
of different dates that generate the same code compare equal, where without
the masks every file differs. Prints the counts, identical, equal once
masked, differing, and the files one side has alone; then the differing
files and those, the first 20 of each, or with --all every one.

Two files are compared alone, under FILE_A's name. --ext EXT, repeatable,
compares the files ending in EXT in place of those four, as --ext .dump-asm
the assembly GHC writes under -ddump-asm -ddump-to-file, whose timestamp lines,
as `2026-11-07 19:16:49.189756588 UTC`, are masked too.

--procs follows each differing assembly file, one holding no NUL byte, with
its procedures that differ. The file, masked, is split at every line starting
`.section`; a unit is named by its first label, a line `NAME:` at column 0,
or else by its first line, a later unit of the same name primed; blank lines,
the dump's `====` headers and timestamps are dropped; and the labels a unit
defines, its name apart, are renumbered L0, L1, ... by first appearance,
so that a unit equal but for its own labels' uniques compares equal, while
a reference to a label defined in another unit is compared as written. Under
the file's line, each unit that differs is printed `  differs: NAME a -> b`,
a and b its instruction counts (the lines starting with a tab and no `.`),
one only a side holds `  only in A: NAME a` or `  only in B: NAME b`, the first
20 unless --all; where no unit differs, `  no procedure differs once local
labels are renumbered`. --show REGEX, implying --procs, keeps the units whose
name REGEX matches (re.search) and prints each one's unified diff of the units
as compared, A's normalised text against B's.

--sections follows each differing object, an ELF file, with its sections
that differ, read by objdump: the sections in order, paired by position, each
pair's size, bytes and relocations (offset, type, target, addend) compared,
the masks applied to bytes and targets. Two layouts whose section names differ
once local labels are masked print `  sections laid out apart:` with the first
disagreement, and nothing more. A pair whose names, bytes and relocations
agree but for local names (.L labels and the sections named by them) is
renamed where the object's map of such names, A's to B's, is one-to-one:
`  section renamed: A -> B`, and a count of the names renamed. The map takes
the pair of names of every section at each position whose names differ or
are local, and the local targets of every section's relocations, the
identical sections' too, so a jump moved to a label
of another section is a name the map pairs twice, and then every renamed pair
of the object prints `  section differs: NAME (renamed, the map not
one-to-one)` with the conflicting pairs. Any other difference prints
`  section differs: NAME (why)`, the size, the first differing bytes or the
first differing relocation; the first 20 lines unless --all. An object
whose sections all agree differs in its symbol table or its headers, which
are not compared.

Exit 0 when no file differs beyond the masks and both sides hold the same
files, 1 when one differs or one side holds a file the other lacks, 2 when
the run did not happen: a missing directory, a bad option, or no such file
under DIR_A.
"""

import difflib
import os
import re
import subprocess
import sys
import tempfile

EXTS = ('.o', '.dyn_o', '.p_o', '.s')
MASK = re.compile(rb'(?<![0-9.])[0-9]+\.[0-9]+\.20[0-9]{6}(?![0-9])'
                  rb'|[0-9a-f]{64}')
STAMP = re.compile(rb'(?m)^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}'
                   rb'(\.[0-9]+)? UTC$')
LIMIT = 20
LABEL = re.compile(r'([\w.$]+):')
TOKEN = re.compile(r'[\w.$]+')


def files(d, exts=EXTS):
    """The relative paths of the files under d with one of exts, each
    mapped to its path."""
    out = {}
    for root, _, fs in os.walk(d):
        for f in fs:
            if f.endswith(exts):
                out[os.path.relpath(os.path.join(root, f), d)] = os.path.join(root, f)
    return out


def masked(path):
    with open(path, 'rb') as fh:
        return STAMP.sub(b'T', MASK.sub(b'V', fh.read()))


def compare(fa, fb):
    """(identical, masked-equal, differing, only in a, only in b), each a
    sorted list of the relative paths of fa and fb, files' maps."""
    same, eq, diff = [], [], []
    for p in sorted(fa.keys() & fb.keys()):
        x, y = fa[p], fb[p]
        with open(x, 'rb') as hx, open(y, 'rb') as hy:
            if hx.read() == hy.read():
                same.append(p)
                continue
        (eq if masked(x) == masked(y) else diff).append(p)
    return same, eq, diff, sorted(fa.keys() - fb.keys()), sorted(fb.keys() - fa.keys())


def units(text):
    """The procedures of an assembly text, --procs': (name, normalised lines)
    in the text's order."""
    raw, cur = [], []
    for line in text.split('\n'):
        if line.startswith('.section') and cur:
            raw.append(cur)
            cur = []
        if line.strip() and not line.startswith('====') and not STAMP.match(line.encode()):
            cur.append(line)
    if cur:
        raw.append(cur)
    out, seen = [], set()
    for lines in raw:
        defs = [m.group(1) for m in map(LABEL.fullmatch, lines) if m]
        name = defs[0] if defs else lines[0]
        while name in seen:
            name += "'"
        seen.add(name)
        own, num = set(defs[1:]) - set(defs[:1]), {}

        def sub(m):
            t = m.group(0)
            k, pre = (t, '') if t in own or not t.startswith('$') else (t[1:], '$')
            if k not in own:
                return t
            num.setdefault(k, f'L{len(num)}')
            return pre + num[k]
        out.append((name, [TOKEN.sub(sub, x) for x in lines]))
    return out


def instructions(lines):
    return sum(1 for x in lines if x.startswith('\t') and not x.startswith('\t.'))


def procs(x, y, show, every):
    """The lines of --procs (and --show) under a differing file, x and y
    the two paths; none where the file is not an assembly text."""
    with open(x, 'rb') as hx, open(y, 'rb') as hy:
        ta, tb = MASK.sub(b'V', hx.read()), MASK.sub(b'V', hy.read())
    if b'\0' in ta or b'\0' in tb:
        return []
    ua = units(ta.decode('utf-8', 'replace'))
    ub = units(tb.decode('utf-8', 'replace'))
    da, db = dict(ua), dict(ub)
    rows = []
    for name, la in ua:
        if name not in db:
            rows.append((name, f'  only in A: {name} {instructions(la)}', la, []))
        elif la != db[name]:
            rows.append((name, f'  differs: {name} {instructions(la)} ->'
                               f' {instructions(db[name])}', la, db[name]))
    rows += [(name, f'  only in B: {name} {instructions(lb)}', [], lb)
             for name, lb in ub if name not in da]
    if not rows:
        return ['  no procedure differs once local labels are renumbered']
    if show is not None:
        rows = [r for r in rows if show.search(r[0])]
    out = []
    for name, line, la, lb in (rows if every else rows[:LIMIT]):
        out.append(line)
        if show is not None:
            out += ['    ' + d for d in difflib.unified_diff(
                la, lb, f'A {name}', f'B {name}', n=3, lineterm='')]
    if not every and len(rows) > LIMIT:
        out.append(f'  ... {len(rows) - LIMIT} more')
    return out


def objdump(*args):
    r = subprocess.run(['objdump', *args], capture_output=True, text=True)
    if r.returncode:
        raise OSError(f'objdump {" ".join(args)}: {r.stderr.strip()[:200]}')
    return r.stdout


def elf_sections(path):
    """(the sections of an object in order, each (name, size, bytes,
    relocations), its local symbols); bytes and relocation targets masked
    as files are."""
    names = []
    for line in objdump('-h', '-w', path).split('\n'):
        m = re.match(r'^\s*\d+\s+(\S+)\s+([0-9a-f]+)\s', line)
        if m:
            names.append((m.group(1), int(m.group(2), 16)))
    data, cur = {}, None
    for line in objdump('-s', path).split('\n'):
        m = re.match(r'^Contents of section (.*):$', line)
        if m:
            cur = m.group(1)
            data[cur] = []
        elif cur and re.match(r'^ [0-9a-f]{4,} ', line):
            hexes = line[line.index(' ', 1) + 1:][:35]
            data[cur].append(''.join(hexes.split()))
    rel, cur = {}, None
    for line in objdump('-r', path).split('\n'):
        m = re.match(r'^RELOCATION RECORDS FOR \[(.*)\]:$', line)
        if m:
            cur = m.group(1)
            rel[cur] = []
            continue
        m = re.match(r'^([0-9a-f]{16}) (\S+)\s+(\S+)$', line)
        if cur and m:
            t = MASK.sub(b'V', m.group(3).encode()).decode()
            rel[cur].append((int(m.group(1), 16), m.group(2), t))
    local = set()
    for line in objdump('-t', path).split('\n'):
        m = re.match(r'^[0-9a-f]{16} l\s.*\s(\S+)$', line)
        if m:
            local.add(m.group(1))
    return ([(n, size, MASK.sub(b'V', bytes.fromhex(''.join(data.get(n, [])))),
              rel.get(n, [])) for n, size in names], local)


def section_key(name):
    """A section's name with its local labels and its string literal's
    suffix masked: what two builds' layouts must agree on."""
    name = re.sub(r'^\.rodata\.str\.\S+$', '.rodata.str.*', name)
    return re.sub(r'\.L[A-Za-z0-9_]+', '.L*', name)


def target(t):
    """A relocation target split into its symbol and its addend."""
    m = re.match(r'^(.*?)([+-]0x[0-9a-f]+)?$', t)
    return m.group(1), m.group(2) or ''


def sections(x, y, every):
    """The lines of --sections under a differing object, x and y the two
    paths; none where the file is not an object."""
    with open(x, 'rb') as hx, open(y, 'rb') as hy:
        if hx.read(4) != b'\x7fELF' or hy.read(4) != b'\x7fELF':
            return []
    try:
        (sa, la), (sb, lb) = elf_sections(x), elf_sections(y)
    except OSError as e:
        return [f'  sections not read: {e}']
    la |= {s[0] for s in sa}
    lb |= {s[0] for s in sb}
    ka, kb = [section_key(s[0]) for s in sa], [section_key(s[0]) for s in sb]
    if ka != kb:
        i = next((i for i, (p, q) in enumerate(zip(ka, kb)) if p != q),
                 min(len(ka), len(kb)))
        return [f'  sections laid out apart: {len(sa)} / {len(sb)}, the first'
                f' at {i}: {sa[i][0] if i < len(sa) else "-"} /'
                f' {sb[i][0] if i < len(sb) else "-"}']
    pairs, rows = [], []
    for (na, za, ha, ra), (nb, zb, hb, rb) in zip(sa, sb):
        named = [(na, nb)] if na != nb or '.L' in na or na in la else []
        if (na, za, ha, ra) == (nb, zb, hb, rb):
            # An identical section's jumps name labels too: a jump whose
            # label's section moved shows only in the map (obj-diff-01).
            pairs += named + [(target(p)[0], target(q)[0])
                              for (_, _, p), (_, _, q) in zip(ra, rb)
                              if target(p)[0] in la]
            continue
        why = None
        if za != zb:
            why = f'size {za:#x} -> {zb:#x}'
        elif ha != hb:
            k = next((i for i in range(min(len(ha), len(hb)))
                      if ha[i] != hb[i]), min(len(ha), len(hb)))
            o = k & ~15
            why = (f'bytes at {k:#x}: {ha[o:o + 16].hex()} ->'
                   f' {hb[o:o + 16].hex()}')
        elif len(ra) != len(rb):
            why = f'{len(ra)} relocations -> {len(rb)}'
        else:
            for (oa, ta, xa), (ob, tb, xb) in zip(ra, rb):
                (sya, da), (syb, db) = target(xa), target(xb)
                if (oa, ta, da) != (ob, tb, db) or (
                        sya != syb and not (sya in la and syb in lb)):
                    why = f'relocation at {oa:#x}: {ta} {xa} -> {tb} {xb}'
                    break
                if sya in la:
                    named.append((sya, syb))
        pairs += named
        rows.append((na, nb, why))
    fwd, bwd, bad = {}, {}, []
    for p, q in pairs:
        if fwd.setdefault(p, q) != q or bwd.setdefault(q, p) != p:
            bad.append((p, q))
    out = []
    for na, nb, why in rows:
        name = na if na == nb else f'{na} -> {nb}'
        if why:
            out.append(f'  section differs: {name} ({why})')
        elif bad:
            # obj-diff-03: a map not one-to-one still counted the object's
            # sections as renamed.
            out.append(f'  section differs: {name} (renamed, the map not'
                       ' one-to-one)')
        else:
            out.append(f'  section renamed: {name}')
    renamed = sum(p != q for p, q in fwd.items())
    if bad:
        out.append(f'  rename map not one-to-one: {bad[:6]}')
    elif not rows:
        out.append('  no section differs: the symbol table or the headers do')
    if not every and len(out) > LIMIT:
        out = out[:LIMIT] + [f'  ... {len(out) - LIMIT} more']
    if renamed and not bad:
        out.append(f'  {renamed} local names renamed, one-to-one')
    return out


def run(argv):
    """The lines to print and the exit status."""
    every, exts, by_proc, show, pos = False, [], False, None, []
    by_sec = False
    usage = [__doc__.split('\n\n')[1]], 2
    while argv:
        x, argv = argv[0], argv[1:]
        if x == '--all':
            every = True
        elif x == '--procs':
            by_proc = True
        elif x == '--sections':
            by_sec = True
        elif x in ('--ext', '--show'):
            if not argv:
                return usage
            if x == '--ext':
                exts.append(argv[0])
            else:
                try:
                    show = re.compile(argv[0])
                except re.error as e:
                    return [f'obj-diff: --show {argv[0]!r}: {e}'], 2
                by_proc = True
            argv = argv[1:]
        else:
            pos.append(x)
    if len(pos) != 2:
        return usage
    a, b = pos
    exts = tuple(exts) or EXTS
    if os.path.isfile(a) and os.path.isfile(b):
        fa, fb = {os.path.basename(a): a}, {os.path.basename(a): b}
    else:
        for d in (a, b):
            if not os.path.isdir(d):
                return [f'obj-diff: {d}: no such directory'], 2
        fa, fb = files(a, exts), files(b, exts)
    same, eq, diff, oa, ob = compare(fa, fb)
    if not (same or eq or diff or oa):
        return [f'obj-diff: no {"/".join(exts)} file under {a}'], 2
    out = [f'compared {len(same) + len(eq) + len(diff)}: identical'
           f' {len(same)}, equal once masked {len(eq)}, differing'
           f' {len(diff)}; only in A {len(oa)}, only in B {len(ob)}']
    for what, ps in (('differs', diff), ('only in A', oa), ('only in B', ob)):
        for p in (ps if every else ps[:LIMIT]):
            out.append(f'{what}: {p}')
            if what == 'differs' and by_proc:
                out += procs(fa[p], fb[p], show, every)
            if what == 'differs' and by_sec:
                out += sections(fa[p], fb[p], every)
        if not every and len(ps) > LIMIT:
            out.append(f'{what}: ... {len(ps) - LIMIT} more')
    return out, 1 if diff or oa or ob else 0


def self_test():
    """Two scratch builds: a file equal, one differing in the version
    alone, one in a unit id's hash alone, one in its code, one of another
    kind that differs and is not compared, one under a subdirectory, and
    one only A has; then the two without the differing one, and then
    without the one only A has."""
    bad = []
    h1, h2 = b'a' * 64, b'b' * 64
    tree = {'same.o': (b'\x7fELF code', b'\x7fELF code'),
            'ver.s': (b'mov\n.ident "GHC 10.1.20261028"\n',
                      b'mov\n.ident "GHC 10.1.20261030"\n'),
            'hash.o': (b'pkg-1.0-' + h1 + b'_M_f_info',
                       b'pkg-1.0-' + h2 + b'_M_f_info'),
            'code.dyn_o': (b'add $1', b'add $2'),
            'notes.txt': (b'x', b'y'),
            'sub/deep.p_o': (b'z', b'z'),
            'onlya.s': (b'only', None)}
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, 'a'), os.path.join(td, 'b')
        for p, (x, y) in tree.items():
            for d, v in ((a, x), (b, y)):
                if v is not None:
                    os.makedirs(os.path.dirname(os.path.join(d, p)),
                                exist_ok=True)
                    with open(os.path.join(d, p), 'wb') as fh:
                        fh.write(v)
        out, rc = run([a, b])
        want = ['compared 5: identical 2, equal once masked 2, differing 1;'
                ' only in A 1, only in B 0',
                'differs: code.dyn_o', 'only in A: onlya.s']
        if (out, rc) != (want, 1):
            bad.append(f'a differing build: {rc} {out}')
        os.remove(os.path.join(a, 'code.dyn_o'))
        os.remove(os.path.join(b, 'code.dyn_o'))
        out, rc = run([a, b])
        if rc != 1 or out[-1] != 'only in A: onlya.s':
            bad.append(f'a file one side lacks, nothing differing: {rc}'
                       f' {out}')
        os.remove(os.path.join(a, 'onlya.s'))
        out, rc = run([a, b])
        if (out, rc) != (['compared 4: identical 2, equal once masked 2,'
                          ' differing 0; only in A 0, only in B 0'], 0):
            bad.append(f'builds differing in the masked strings alone: {rc}'
                       f' {out}')
        out, rc = run([a, os.path.join(td, 'none')])
        if rc != 2:
            bad.append(f'a missing directory: {rc} {out}')
    with tempfile.TemporaryDirectory() as td:
        procs_test(td, bad)
    with tempfile.TemporaryDirectory() as td:
        sections_test(td, bad)
    for x in bad:
        print('FAIL', x)
    print('self-test', 'FAILED' if bad else 'passed')
    return 1 if bad else 0


HEAD = '\n==================== Asm code ====================\n{}\n\n'
STR = '.section .rodata.str,"aMS",@progbits,1\n.align 1\n{}:\n\t.string "x"\n'
F = ('.section .text\n.align 8\nM_f_info:\n{0}:\n\tleaq -24(%rbp),%rax\n\tjb {1}\n'
     '\tmovq ${2},(%rbp)\n{1}:\n\tjmp *-8(%r13)\n{2}:\n\tret\n')
E = '.section .text\nM_e_info:\n\tleaq {}(%rip),%rbx\n\tret\n'
G = '.section .text\nM_g_info:\n\tmovq ${},%rax\n\tret\n'


def procs_test(td, bad):
    """--ext, the dump's timestamps, two files, --procs and --show: a module's
    dumps by two compilers, its string and M_f equal but for their stamps and
    M_f's own labels, M_e differing in a reference to a label of another unit,
    M_g in an instruction, M_h only A has, M_k only B has, and the data unit
    M_d_closure differing; a dump differing in its stamps alone; one in its
    local labels alone; and one with more differing procedures than are
    printed."""
    t1, t2 = '2026-11-07 19:16:49.189756588 UTC', '2026-11-08 00:01:02 UTC'
    common = HEAD.format(t1) + STR.format('.Lr1_bytes')
    a = (common + HEAD.format(t1) + F.format('.LQ12', '.LQ16', '.Lblock_Q1e_info')
         + E.format('.Lr1_bytes') + G.format(1) + '.section .text\nM_h_info:\n\tret\n'
         + '.section .data\nM_d_closure:\n\t.quad 1\n')
    b = (common.replace(t1, t2) + HEAD.format(t2)
         + F.format('.LQ99', '.LQ77', '.Lblock_Q2x_info')
         + E.format('.Lr2_bytes') + G.format(2) + '.section .data\nM_d_closure:\n\t.quad 2\n'
         + '.section .text\nM_k_info:\n\tnop\n')
    many = [''.join(G.replace('M_g', f'M_g{i}').format(i + k) for i in range(LIMIT + 2))
            for k in (0, 1)]
    tree = {'m.dump-asm': (a, b), 's.dump-asm': (common, common.replace(t1, t2)),
            'r.dump-asm': (F.format('.LQ1', '.LQ2', '.LQ3'), F.format('.LQ4', '.LQ5', '.LQ6')),
            'n.dump-asm': tuple(many), 'x.o': ('\x7fELF\0a', '\x7fELF\0b')}
    da, db = os.path.join(td, 'a'), os.path.join(td, 'b')
    for d, k in ((da, 0), (db, 1)):
        os.makedirs(d)
        for name, texts in tree.items():
            with open(os.path.join(d, name), 'w') as fh:
                fh.write(texts[k])
    m = ['  differs: M_e_info 2 -> 2', '  differs: M_g_info 2 -> 2',
         '  only in A: M_h_info 1', '  differs: M_d_closure 0 -> 0',
         '  only in B: M_k_info 1']
    rows = [f'  differs: M_g{i}_info 2 -> 2' for i in range(LIMIT + 2)]
    want = ['compared 4: identical 0, equal once masked 1, differing 3;'
            ' only in A 0, only in B 0',
            'differs: m.dump-asm', *m, 'differs: n.dump-asm', *rows[:LIMIT], '  ... 2 more',
            'differs: r.dump-asm', '  no procedure differs once local labels are renumbered']
    got = run(['--ext', '.dump-asm', '--procs', da, db])
    if got != (want, 1):
        bad.append(f'--procs over two directories of dumps: {got}')
    got = run(['--ext', '.dump-asm', da, db, '--all'])
    if got != ([want[0], 'differs: m.dump-asm', 'differs: n.dump-asm', 'differs: r.dump-asm'],
               1):
        bad.append(f'--ext .dump-asm without --procs: {got}')
    nb = os.path.join(td, 'n-b.dump-asm')
    with open(nb, 'w') as fh:
        fh.write(many[1])
    got = run(['--procs', '--all', os.path.join(da, 'n.dump-asm'), nb])
    if got != (['compared 1: identical 0, equal once masked 0, differing 1;'
                ' only in A 0, only in B 0', 'differs: n.dump-asm', *rows], 1):
        bad.append(f'--procs --all over two files: {got}')
    got = run(['--ext', '.o', '--ext', '.dump-asm', '--procs', da, db])
    if got[1] != 1 or got[0][:1] != ['compared 5: identical 0, equal once masked 1, differing 4;'
                                     ' only in A 0, only in B 0'] or 'differs: x.o' not in got[0]:
        bad.append(f'--ext twice: {got}')
    elif got[0][got[0].index('differs: x.o') + 1:][:1] != []:
        bad.append(f'an object followed by procedures: {got[0][-3:]}')
    out, rc = run(['--show', 'M_[ge]_', os.path.join(da, 'm.dump-asm'),
                   os.path.join(db, 'm.dump-asm')])
    heads = [x for x in out if x.startswith('  ') and not x.startswith('    ')]
    body = [x[4:] for x in out if x.startswith('    ')]
    if (rc != 1 or out[:3] != ['compared 1: identical 0, equal once masked 0, differing 1;'
                               ' only in A 0, only in B 0', 'differs: m.dump-asm', m[0]]
            or heads != m[:2] or '-\tleaq .Lr1_bytes(%rip),%rbx' not in body
            or '+\tleaq .Lr2_bytes(%rip),%rbx' not in body or '-\tmovq $1,%rax' not in body
            or '+\tmovq $2,%rax' not in body or '--- A M_e_info' not in body):
        bad.append(f'--show over two files: {rc} {out}')
    # The labels renumbered, a $-prefixed reference among them; another
    # unit's label and the unit's name kept.
    [(name, lines)] = units(F.format('.LQ1', '.LQ2', '.Lb_info').replace(
        'jmp *-8(%r13)', 'jmp .Lother'))
    if name != 'M_f_info' or lines != ['.section .text', '.align 8', 'M_f_info:', 'L0:',
                                       '\tleaq -24(%rbp),%rax', '\tjb L1', '\tmovq $L2,(%rbp)',
                                       'L1:', '\tjmp .Lother', 'L2:', '\tret']:
        bad.append(f'a unit normalised: {name} {lines}')
    names = [n for n, _ in units(G.format(1) + G.format(2) + '.section .bss\n\t.zero 8\n')]
    if names != ['M_g_info', "M_g_info'", '.section .bss']:
        bad.append(f'units named {names}')
    if units(HEAD.format(t1) + G.format(1)) != units(G.format(1)):
        bad.append(f'a dump header kept: {units(HEAD.format(t1) + G.format(1))}')
    for args in (['--ext'], ['--show', '(', da, db], [da, os.path.join(db, 'm.dump-asm')]):
        out, rc = run(args)
        if rc != 2:
            bad.append(f'{args}: {rc} {out}')


# --sections' plants, assembled by `as`: cw3's and the session's of findings
# 2424 and 2425, which the copies of secdiff.py were weighed on.
GEN = ('\t.section .text..L{x}_info,"ax",@progbits\n.L{x}_info:\n\tret\n'
       '\t.section .text..L{y}_info,"ax",@progbits\n.L{y}_info:\n\tret\n'
       '\t.section .text..L{a}_info,"ax",@progbits\n.L{a}_info:\n'
       '\tjmp .L{t}_info\n'
       '\t.section .bss..L{z},"aw",@nobits\n.L{z}:\n\t.zero {bss}\n'
       '\t.section .text.g_info,"ax",@progbits\n\tnop\n\t{g}\n'
       '\t.globl g_info\n\t.set g_info, .text.g_info\n'
       '\t.ident "GHC 10.1.{date}"\n')
GEN3 = ('\t.section .text..L{p}_info,"ax",@progbits\n.L{p}_info:\n\tret\n'
        '\t.section .text..L{q}_info,"ax",@progbits\n.L{q}_info:\n\tnop\n'
        '\tret\n\t.section .text.s_info,"ax",@progbits\n\t.globl s_info\n'
        's_info:\n\tjmp .L{s}_info\n')
BASE = dict(x='x', y='y', a='a', z='z', t='x', bss=8, g='nop',
            date='20261028')
SECTIONS = [
    # obj-diff-01, form 1 (finding 2424): La's jump moved between two
    # sections named alike in both builds, read as a rename.
    ('a jump moved between same-named sections', GEN, BASE, dict(t='y'),
     ['  section differs: .text..La_info (renamed, the map not one-to-one)',
      "  rename map not one-to-one: [('.text..Lx_info', '.text..Ly_info')]"]),
    # obj-diff-01, form 2 (finding 2425): s_info identical in both, its
    # label's section moved, so s reaches nop;ret against ret.
    ('a jump of an identical section whose label moved', GEN3,
     dict(p='x', q='y', s='x'), dict(p='y', q='x'),
     ['  section differs: .text..Lx_info -> .text..Ly_info (renamed, the map'
      ' not one-to-one)',
      '  section differs: .text..Ly_info -> .text..Lx_info (renamed, the map'
      ' not one-to-one)',
      "  rename map not one-to-one: [('.text..Lx_info', '.text..Lx_info')]"]),
    # obj-diff-02: a NOBITS section has no bytes to compare, so its growth
    # showed nowhere; the .comment's GHC date is masked.
    ('a .bss grown, the compiler dated apart', GEN, BASE,
     dict(bss=64, date='20261030'),
     ['  section differs: .bss..Lz (size 0x8 -> 0x40)']),
    ('labels renamed one-to-one', GEN, BASE,
     dict(x='q', y='r', a='b', z='w', t='q'),
     ['  section renamed: .text..Lx_info -> .text..Lq_info',
      '  section renamed: .text..Ly_info -> .text..Lr_info',
      '  section renamed: .text..La_info -> .text..Lb_info',
      '  section renamed: .bss..Lz -> .bss..Lw',
      '  4 local names renamed, one-to-one']),
    ('code changed', GEN, BASE, dict(g='ret'),
     ['  section differs: .text.g_info (bytes at 0x1: 9090 -> 90c3)']),
]


def sections_test(td, bad):
    """--sections over objects `as` assembles from the plants, and over two
    directories, an assembly file among them, through run."""
    da, db = os.path.join(td, 'a'), os.path.join(td, 'b')
    os.makedirs(da)
    os.makedirs(db)
    for k, (name, gen, pa, pb, want) in enumerate(SECTIONS):
        got = []
        for d, params in ((da, pa), (db, dict(pa, **pb))):
            src = os.path.join(d, f'p{k}.s')
            with open(src, 'w') as fh:
                fh.write(gen.format(**params))
            r = subprocess.run(['as', '-o', os.path.join(d, f'p{k}.o'), src],
                               capture_output=True, text=True)
            if r.returncode:
                bad.append(f'--sections, {name}: as failed: {r.stderr[:200]}')
                return
            got.append(os.path.join(d, f'p{k}.o'))
        out = sections(got[0], got[1], False)
        if out != want:
            bad.append(f'--sections, {name}: {out}')
    out, rc = run(['--sections', '--ext', '.o', '--ext', '.s', da, db])
    i = out.index('differs: p2.o') if 'differs: p2.o' in out else -1
    j = out.index('differs: p2.s') if 'differs: p2.s' in out else -1
    if rc != 1 or i < 0 or j < 0 or out[i + 1:i + 3] != [
            '  section differs: .bss..Lz (size 0x8 -> 0x40)',
            'differs: p2.s'] or out[j + 1] != 'differs: p3.o':
        bad.append(f'--sections through run: {rc} {out}')


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    out, rc = run(argv)
    for line in out:
        print(line, file=sys.stderr if rc == 2 else sys.stdout)
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
