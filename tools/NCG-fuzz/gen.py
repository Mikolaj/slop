#!/usr/bin/env python3
"""A random Haskell program on stdout, for tools/NCG-fuzz/run.py's differential
test of code generation: functions over Int#, Word#, Double# and Float# with
many live values across branches (join points), loops, unsafe and safe C calls,
unknown calls, allocation (so heap-check failures under a small -A), byte
arrays (inline memset and memcpy), fixed-register instructions (quot, rem,
shifts, timesInt2#, popCnt, clz), narrowing, SSE vectors and more arguments
than registers. Every operation is defined on all inputs: no shift past the
width, no division by zero or minBound/-1, no out-of-range double2Int#; so all
compilers and flags must print the same.

A seed from 10000000 up (BOXED) names a program of a second kind, for the code
around a call or an evaluation: what is saved on the stack, how it is laid out
and what is loaded again, also in loops. Beside the above its values are boxed
and lazy ones, data with strict fields, functions, arrays and vectors, and its
statements also evaluations, cases over constructors and dense literals (jump
tables), closures, calls of unknown functions with fewer, as many or more
arguments than they take at once and up to eight results, calls within a group
of recursive functions, loops that are no tail calls or have two entries, atomic
operations and operands in memory. Its main calls each function 256 times.

Usage: python3 tools/NCG-fuzz/gen.py SEED [--size N]
       python3 tools/NCG-fuzz/gen.py --self-test

One seed names one program, so a seed that fails can be compiled again by hand."""
import math
import random
import re
import sys

HTY = {'I': 'Int#', 'W': 'Word#', 'D': 'Double#', 'F': 'Float#'}
# main's opaque arguments, and the boxes it shows results in
HIDDEN = {'I': 'oi', 'W': 'ow', 'D': 'od', 'F': 'of1'}
BOX = {'I': 'I#', 'W': 'W#', 'D': 'D#', 'F': 'F#'}

class G:
    def __init__(self, seed, size):
        self.r = random.Random(seed)
        self.size = size
        self.n = 0
        self.funcs = []  # (name, argtypes, restypes)

    def fresh(self, p='v'):
        self.n += 1
        return f'{p}{self.n}'

    def lit(self, t):
        r = self.r
        if t == 'I':
            return r.choice(['0#', '1#', '-1#', '7#', '63#', '64#', '255#',
                             '-128#', '65536#', '2147483648#',
                             '9223372036854775807#', '-9223372036854775808#',
                             f'{r.randint(-1000, 1000)}#'.replace('#', '#')])
        if t == 'W':
            return r.choice(['0##', '1##', '255##', '65535##',
                             '4294967296##', '18446744073709551615##',
                             f'{r.randint(0, 100000)}##'])
        if t == 'D':
            return r.choice(['0.0##', '1.0##', '-1.5##', '3.25##', '1.0e10##',
                             '-2.5e-3##', f'{r.randint(-99, 99)}.5##'])
        return r.choice(['0.0#', '1.0#', '-1.5#', '3.25#', '1.0e10#',
                         f'{r.randint(-99, 99)}.5#'])

    def atom(self, env, t):
        vs = [v for v, ty in env if ty == t]
        if vs and self.r.random() < 0.85:
            return self.r.choice(vs)
        l = self.lit(t)
        return f'({l})' if l.startswith('-') else l

    def expr(self, env, t, d=0):
        """A pure expression of type t over env."""
        r = self.r
        a = lambda ty=t: self.atom(env, ty)
        if d > 2 or r.random() < 0.15:
            return a()
        e = lambda ty=t: self.expr(env, ty, d + 1)
        if t == 'I':
            return r.choice([
                lambda: f'({e()} +# {e()})',
                lambda: f'({e()} -# {e()})',
                lambda: f'({e()} *# {e()})',
                lambda: f'(andI# {e()} {e()})',
                lambda: f'(orI# {e()} {e()})',
                lambda: f'(xorI# {e()} {e()})',
                lambda: f'(notI# {e()})',
                lambda: f'(negateInt# {e()})',
                lambda: f'(uncheckedIShiftL# {e()} (andI# {e()} 63#))',
                lambda: f'(uncheckedIShiftRA# {e()} (andI# {e()} 63#))',
                lambda: f'(uncheckedIShiftRL# {e()} (andI# {e()} 63#))',
                lambda: f'(quotInt# {e()} (orI# (andI# {e()} 65535#) 1#))',
                lambda: f'(remInt# {e()} (orI# (andI# {e()} 65535#) 1#))',
                lambda: f'(narrow8Int# {e()})',
                lambda: f'(narrow16Int# {e()})',
                lambda: f'(narrow32Int# {e()})',
                lambda: f'(word2Int# {e("W")})',
                lambda: f'({e()} ==# {e()})',
                lambda: f'({e()} <# {e()})',
                lambda: f'({e("D")} >## {e("D")})',
                lambda: f'({e("D")} ==## {e("D")})',
                lambda: f'(gtFloat# {e("F")} {e("F")})',
                lambda: f'(ltWord# {e("W")} {e("W")})',
                lambda: f'(int8ToInt# (intToInt8# {e()}))',
                lambda: f'(int32ToInt# (plusInt32# (intToInt32# {e()}) (intToInt32# {e()})))',
                lambda: f'(word2Int# (word8ToWord# (wordToWord8# {e("W")})))',
                lambda: f'(ord# (indexCharOffAddr# "quick brown fox"# (andI# {e()} 7#)))',
            ])()
        if t == 'W':
            return r.choice([
                lambda: f'(plusWord# {e()} {e()})',
                lambda: f'(minusWord# {e()} {e()})',
                lambda: f'(timesWord# {e()} {e()})',
                lambda: f'(and# {e()} {e()})',
                lambda: f'(or# {e()} {e()})',
                lambda: f'(xor# {e()} {e()})',
                lambda: f'(not# {e()})',
                lambda: f'(uncheckedShiftL# {e()} (andI# {e("I")} 63#))',
                lambda: f'(uncheckedShiftRL# {e()} (andI# {e("I")} 63#))',
                lambda: f'(quotWord# {e()} (or# {e()} 1##))',
                lambda: f'(remWord# {e()} (or# {e()} 1##))',
                lambda: f'(popCnt# {e()})',
                lambda: f'(popCnt8# {e()})',
                lambda: f'(clz# {e()})',
                lambda: f'(ctz# {e()})',
                lambda: f'(clz32# {e()})',
                lambda: f'(ctz16# {e()})',
                lambda: f'(byteSwap# {e()})',
                lambda: f'(byteSwap32# {e()})',
                lambda: f'(bitReverse8# {e()})',
                lambda: f'(pdep# {e()} {e()})',
                lambda: f'(pext# {e()} {e()})',
                lambda: f'(narrow8Word# {e()})',
                lambda: f'(narrow32Word# {e()})',
                lambda: f'(int2Word# {e("I")})',
            ])()
        if t == 'D':
            return r.choice([
                lambda: f'({e()} +## {e()})',
                lambda: f'({e()} -## {e()})',
                lambda: f'({e()} *## {e()})',
                lambda: f'({e()} /## {e()})',
                lambda: f'(negateDouble# {e()})',
                lambda: f'(fabsDouble# {e()})',
                lambda: f'(sqrtDouble# {e()})',
                lambda: f'(int2Double# {e("I")})',
                lambda: f'(word2Double# {e("W")})',
                lambda: f'(float2Double# {e("F")})',
                lambda: f'(fmaddDouble# {e()} {e()} {e()})',
            ])()
        return r.choice([
            lambda: f'(plusFloat# {e()} {e()})',
            lambda: f'(minusFloat# {e()} {e()})',
            lambda: f'(timesFloat# {e()} {e()})',
            lambda: f'(divideFloat# {e()} {e()})',
            lambda: f'(negateFloat# {e()})',
            lambda: f'(sqrtFloat# {e()})',
            lambda: f'(int2Float# {e("I")})',
            lambda: f'(double2Float# {e("D")})',
        ])()

    def mix(self, env):
        e = '0#'
        for v, t in env:
            if t == 'I':
                e = f'(xorI# {v} ({e} *# 31#))'
            elif t == 'W':
                e = f'(xorI# (word2Int# {v}) ({e} *# 33#))'
            elif t == 'D':
                e = f'(({v} >## 0.5##) +# ({e} *# 3#))'
            else:
                e = f'((gtFloat# {v} 0.5#) +# ({e} *# 5#))'
        return e

    def types(self, k):
        return [self.r.choice('IIIIWWDDF') for _ in range(k)]

    def cond(self, env):
        return self.expr(env, 'I', 1)

    def extra(self, env, depth, ind):
        """The lines of a statement of the boxed programs, none here."""
        return []

    def stmts(self, env, depth, n, ind, in_io=False):
        """Lines binding new variables; extends env in place."""
        out = []
        r = self.r
        p = ' ' * ind
        for _ in range(n):
            kind = r.choices(
                ['let', 'branch', 'loop', 'ccall', 'qr', 'wide', 'call',
                 'unknown', 'alloc', 'bytes', 'simd', 'many'],
                [8, 6 if depth < 3 else 1, 4 if depth < 2 else 0, 3, 2, 2,
                 3 if self.funcs else 0, 2, 3, 2, 1, 1])[0]
            if out:
                out.append(f'{p}in')
            more = self.extra(env, depth, ind)
            if more:
                out.extend(more)
            elif kind == 'let':
                t = r.choice('IIIWWDF')
                v = self.fresh()
                out.append(f'{p}let !{v} = {self.expr(env, t)}')
                env.append((v, t))
            elif kind == 'many':
                vs = []
                for j in range(r.randint(6, 16)):
                    t = r.choice('IIIWWD')
                    v = self.fresh()
                    if j:
                        out.append(f'{p}in')
                    out.append(f'{p}let !{v} = {self.expr(env, t, 2)}')
                    vs.append((v, t))
                env.extend(vs)
            elif kind == 'branch':
                # A case whose arms define the same variables: a join point
                k = r.randint(1, 7)
                ts = self.types(k)
                vs = [self.fresh() for _ in ts]
                cond = self.cond(env)
                arm = lambda: self.arm(list(env), depth + 1, ts, ind + 8)
                if r.random() < 0.3:
                    out.append(f'{p}let !(# {", ".join(vs)} #) = case {cond} of')
                    for a in range(r.randint(1, 4)):
                        out.append(f'{p}      {a}# ->')
                        out.extend(arm())
                    out.append(f'{p}      _ ->')
                    out.extend(arm())
                else:
                    out.append(f'{p}let !(# {", ".join(vs)} #) = case {cond} of')
                    out.append(f'{p}      0# ->')
                    out.extend(arm())
                    out.append(f'{p}      _ ->')
                    out.extend(arm())
                env.extend(zip(vs, ts))
            elif kind == 'loop':
                k = r.randint(1, 8)
                ts = self.types(k)
                vs = [self.fresh() for _ in ts]
                go = self.fresh('go')
                i = self.fresh('i')
                ps = [self.fresh('p') for _ in ts]
                bound = r.choice(['3#', '8#', '17#', f'(andI# {self.atom(env, "I")} 15#)'])
                inits = ' '.join(f'({self.expr(env, t, 2)})' for t in ts)
                out.append(f'{p}let !(# {", ".join(vs)} #) =')
                sig = ' -> '.join(HTY[t] for t in ['I'] + ts)
                res = ', '.join(HTY[t] for t in ts)
                out.append(f'{p}      let {go} :: {sig} -> (# {res} #)')
                out.append(f'{p}          {go} {i} {" ".join(ps)}')
                out.append(f'{p}            | isTrue# ({i} >=# {bound}) = (# {", ".join(ps)} #)')
                out.append(f'{p}            | otherwise =')
                lenv = list(env) + [(i, 'I')] + list(zip(ps, ts))
                body = self.stmts(lenv, depth + 1, r.randint(1, 4), ind + 14)
                out.extend(body)
                # Often the loop's parameters come back permuted: a parallel
                # move, with cycles, on the back edge
                def nxt(t, q):
                    same = [x for x, ty in zip(ps, ts) if ty == t]
                    return r.choice(same) if r.random() < 0.5 else self.expr(lenv, t, 2)
                nexts = ' '.join(f'({nxt(t, q)})' for t, q in zip(ts, ps))
                out.append(f'{p}              {go} ({i} +# 1#) {nexts}')
                out.append(f'{p}      in {go} 0# {inits}')
                env.extend(zip(vs, ts))
            elif kind == 'ccall':
                v = self.fresh()
                c = r.choice(['I', 'Is', 'D', 'Dm', 'F'])
                if c == 'I':
                    out.append(f'{p}let !(I# {v}) = c_labs (I# {self.atom(env, "I")})')
                    env.append((v, 'I'))
                elif c == 'Is':
                    out.append(f'{p}let !(I# {v}) = c_labs_safe (I# {self.atom(env, "I")})')
                    env.append((v, 'I'))
                elif c == 'D':
                    out.append(f'{p}let !(D# {v}) = c_fabs (D# {self.atom(env, "D")})')
                    env.append((v, 'D'))
                elif c == 'Dm':
                    out.append(f'{p}let !(D# {v}) = c_ldexp (D# {self.atom(env, "D")}) (fromIntegral (I# (andI# {self.atom(env, "I")} 7#)))')
                    env.append((v, 'D'))
                else:
                    out.append(f'{p}let !(F# {v}) = c_fabsf (F# {self.atom(env, "F")})')
                    env.append((v, 'F'))
            elif kind == 'qr':
                a, b = self.fresh(), self.fresh()
                if r.random() < 0.5:
                    out.append(f'{p}let !(# {a}, {b} #) = quotRemInt# {self.expr(env, "I", 2)} (orI# (andI# {self.atom(env, "I")} 4095#) 1#)')
                    env += [(a, 'I'), (b, 'I')]
                else:
                    out.append(f'{p}let !(# {a}, {b} #) = quotRemWord# {self.expr(env, "W", 2)} (or# {self.atom(env, "W")} 1##)')
                    env += [(a, 'W'), (b, 'W')]
            elif kind == 'wide':
                a, b, c = self.fresh(), self.fresh(), self.fresh()
                w = r.randint(0, 3)
                if w == 0:
                    out.append(f'{p}let !(# {c}, {a}, {b} #) = timesInt2# {self.atom(env, "I")} {self.atom(env, "I")}')
                    env += [(c, 'I'), (a, 'I'), (b, 'I')]
                elif w == 1:
                    out.append(f'{p}let !(# {a}, {b} #) = timesWord2# {self.atom(env, "W")} {self.atom(env, "W")}')
                    env += [(a, 'W'), (b, 'W')]
                elif w == 2:
                    out.append(f'{p}let !(# {a}, {b} #) = addIntC# {self.atom(env, "I")} {self.atom(env, "I")}')
                    env += [(a, 'I'), (b, 'I')]
                else:
                    out.append(f'{p}let !(# {a}, {b} #) = subWordC# {self.atom(env, "W")} {self.atom(env, "W")}')
                    env += [(a, 'W'), (b, 'I')]
            elif kind == 'call':
                f, ats, rts = r.choice(self.funcs)
                args = ' '.join(self.atom(env, t) for t in ats)
                vs = [self.fresh() for _ in rts]
                out.append(f'{p}let !(# {", ".join(vs)} #) = {f} {args}')
                env.extend(zip(vs, rts))
            elif kind == 'unknown':
                v = self.fresh()
                f = r.choice(['ukA', 'ukB', 'ukC'])
                out.append(f'{p}let !{v} = pick (I# (andI# {self.atom(env, "I")} 2#)) {f} {self.atom(env, "I")}')
                env.append((v, 'I'))
            elif kind == 'alloc':
                v = self.fresh()
                a = [self.atom(env, 'I') for _ in range(r.randint(1, 6))]
                bx = ', '.join(f'I# {x}' for x in a)
                n = r.choice(['2#', '9#', '40#'])
                out.append(f'{p}let !(I# {v}) = sumL (rep (I# {n}) [{bx}]) -- allocates')
                env.append((v, 'I'))
            elif kind == 'bytes':
                v = self.fresh()
                size = r.choice([1, 2, 7, 8, 16, 24, 31, 32, 64, 128])
                out.append(f'{p}let !{v} = bytes{size} {self.atom(env, "I")} {self.atom(env, "I")}')
                env.append((v, 'I'))
            elif kind == 'simd':
                a, b = self.fresh(), self.fresh()
                x = [self.atom(env, 'D') for _ in range(3)]
                out.append(f'{p}let !(# {a}, {b} #) = unpackDoubleX2# (plusDoubleX2# (packDoubleX2# (# {x[0]}, {x[1]} #)) (broadcastDoubleX2# {x[2]}))')
                env += [(a, 'D'), (b, 'D')]
        if out:
            out.append(f'{p}in')
        return out

    def arm(self, env, depth, ts, ind):
        p = ' ' * ind
        body = self.stmts(env, depth, self.r.randint(0, 3), ind)
        res = ', '.join(self.expr(env, t, 2) for t in ts)
        return body + [f'{p}(# {res} #)']

    def signature(self, name):
        r = self.r
        ats = self.types(r.choice([1, 2, 3, 4, 6, 8, 10, 12, 16]))
        return name, ats, self.types(r.choice([1, 1, 2, 3, 5, 8])) + ['I']

    def function(self, i):
        sig = self.signature(f'f{i}')
        lines = self.define(*sig)
        self.funcs.append(sig)
        return lines

    def guard(self, env, rts):
        """What stands between a function's parameters and the last =."""
        return ''

    def define(self, name, ats, rts):
        r = self.r
        ps = [self.fresh('a') for _ in ats]
        env = list(zip(ps, ats))
        sig = ' -> '.join(HTY[t] for t in ats)
        res = ', '.join(HTY[t] for t in rts)
        lines = []
        if r.random() < 0.7:
            lines.append(f'{{-# NOINLINE {name} #-}}')
        lines.append(f'{name} :: {sig} -> (# {res} #)')
        lines.append(f'{name} {" ".join(ps)}{self.guard(env, rts)} =')
        lines.extend(self.stmts(env, 0, r.randint(2, self.size), 2))
        # The last result mixes every value bound, so all of them stay live to
        # the end: the allocator spills, reloads and fixes up joins
        res = [self.expr(env, t, 2) for t in rts[:-1]] + [self.mix(env)]
        lines.append(f'  (# {", ".join(res)} #)')
        return lines

    def main_lines(self):
        # Arguments out of NOINLINE opaque values, so nothing folds them away
        out = ['main :: IO ()', 'main = do']
        for f, ats, rts in self.funcs:
            for k in range(3):
                vs = [self.fresh('r') for _ in rts]
                args = ' '.join(
                    f'({HIDDEN[t]} {self.r.randint(0, 15)})' for t in ats)
                shows = ' ++ " " ++ '.join(f'show ({BOX[t]} {v})'
                                           for v, t in zip(vs, rts))
                out.append(f'  case {f} {args} of')
                out.append(f'    (# {", ".join(vs)} #) -> putStrLn ("{f} " ++ {shows})')
        return out

# Functions passed as arguments: the types of their arguments and results. More
# arguments than one generic apply takes make two calls, and eight results come
# on the stack.
SIGS = {'G': ('IP', 'PP'), 'H': ('PIP', 'PI'), 'K': ('PP', 'P'), 'M': ('DP', 'PDP'),
        'Q': ('PI', 'IPIWIIIP')}
# Constructors and the types of their fields: T's tags fit a pointer's, S's do not
# all.
CONS = {'T': {'N': '', 'C': 'PPT', 'D': 'DIPT', 'B': 'TPP', 'R': 'PPPPPPPP'},
        'S': {'S0': '', 'S1': 'P', 'S2': 'I', 'S3': 'PP', 'S4': 'D', 'S5': 'T', 'S6': '',
              'S7': 'PI'}}
# P is a boxed Int, often a thunk, X a vector, A an array of hidden numbers and N
# how deep a group's functions may still call one another.
HTY.update(P='Int', T='T', S='S', X='DoubleX2#', A='ByteArray#', N='Int#')
HTY.update({k: f'({" -> ".join(HTY[t] for t in a)} -> (# {", ".join(HTY[t] for t in b)} #))'
            for k, (a, b) in SIGS.items()})
BOXED = 10000000  # the first seed of the boxed programs
WORK = 100000     # the most lines that one call of a function runs, by cost()
ATOMICS = [f'fetch{x}IntArray# m 0# b' for x in ('Add', 'Sub', 'And', 'Nand', 'Or', 'Xor')]
ATOMICS.append('casIntArray# m 0# a b')


def tup(xs):
    return f'(# {", ".join(xs)} #)'


class B(G):
    """The boxed programs."""
    group, costs = (), {}  # the functions that may call one another; cost() by function

    def types(self, k):
        return [self.r.choice('IIIWWDFPPPPTTSGGHKMQXA') for _ in range(k)]

    def lit(self, t):
        r = self.r
        if t in HIDDEN:
            return super().lit(t)
        if t in SIGS:
            return r.choice([f'u{t}0', f'u{t}1', f'(u{t}2 (I# {r.randint(0, 99)}#))'])
        return {'N': f'{r.randint(1, 2)}#', 'A': '(oa 0)', 'P': f'(I# {r.randint(0, 99)}#)',
                'X': '(broadcastDoubleX2# 1.5##)', 'T': 'N', 'S': 'S0'}[t]

    def use(self, v, t):
        """An Int# that depends on all of v."""
        return {'N': v, 'P': f'(unI {v})', 'T': f'(useT 6# {v})', 'S': f'(useS 4# {v})',
                'A': f'(indexIntArray# {v} 3#)', 'X': f'(case unpackDoubleX2# {v} of (# x, y #) ->'
                ' (x >## 0.5##) +# (2# *# (y >## 0.5##)))'}.get(t, f'(use{t} {v})')

    def mix(self, env):
        env = list(env)
        e = super().mix([x for x in env if x[1] in HIDDEN])
        for v, t in env:
            if t not in HIDDEN:
                e = f'(xorI# {self.use(v, t)} ({e} *# 31#))'
        return e

    def expr(self, env, t, d=0):
        r = self.r
        e = lambda ty: self.expr(env, ty, d + 1)
        if t in HIDDEN:
            arrays = [v for v, ty in env if ty == 'A']
            x = r.random()
            if arrays and x < 0.15:  # a load, for an instruction's operand
                a, i = r.choice(arrays), f'(andI# {e("I")} 15#)'
                return {'I': r.choice([f'(indexIntArray# {a} {i})',
                                       f'(int32ToInt# (indexInt32Array# {a} {i}))',
                                       f'(word2Int# (word8ToWord# (indexWord8Array# {a} {i})))']),
                        'W': f'(indexWordArray# {a} {i})',
                        'D': f'(indexDoubleArray# {a} (16# +# {i}))',
                        'F': f'(indexFloatArray# {a} (64# +# {i}))'}[t]
            if x < 0.25 and t == 'I':
                return f'(unI {self.atom(env, "P")})'
            if x < 0.2 and t == 'D':
                return f'(case unpackDoubleX2# {self.atom(env, "X")} of (# x, y #) -> x -## y)'
            # Two operations that GHC folds, over literals, to other values than
            # the machine's: BOXED_HEADER's of these names hide an operand
            return re.sub('(fmaddDouble|int2Float)#', r'\1_', super().expr(env, t, d))
        if d > 2 or r.random() < 0.4 or t in 'NA':
            return self.atom(env, t)
        if t in SIGS:
            ats, rts = SIGS[t]
            ps = [self.fresh('q') for _ in ats]
            return r.choice([
                lambda: f'(pick{t} (andI# {e("I")} 1#) {e(t)} {e(t)})',
                lambda: f'(u{t}2 {e("P")})',
                lambda: f'((\\ {" ".join(ps)} -> '
                        + tup(self.expr(env + list(zip(ps, ats)), x, d + 1) for x in rts)
                        + f') :: {HTY[t]})'])()
        if t in CONS:
            c = r.choice(list(CONS[t]))
            return f'({" ".join([c] + [e(x) for x in CONS[t][c]])})'
        if t == 'X':
            return r.choice([
                lambda: f'(plusDoubleX2# {e("X")} {e("X")})',
                lambda: f'(timesDoubleX2# {e("X")} {e("X")})',
                lambda: f'(packDoubleX2# (# {e("D")}, {e("D")} #))',
                lambda: f'(broadcastDoubleX2# {e("D")})'])()
        return r.choice([f'(I# {e("I")})', f'(th {e("P")} {e("P")})', f'(I# (useT 2# {e("T")}))'])

    def cond(self, env):
        # rangeAnd in GHC.Core.Opt.Range gives some masked sums too small a range, by
        # which a case on one loses alternatives (at master 37ad471050, no issue yet);
        # GHC gives xorI# no range
        e = super().cond(env)
        return f'(xorI# {e} {self.atom(env, "I")})' if 'and' in e else e

    def extra(self, env, depth, ind):
        r = self.r
        p = ' ' * ind
        e = lambda t: self.expr(env, t, 2)
        a = lambda t: self.atom(env, t)
        kind = r.choices(['', 'eval', 'case', 'ucall', 'loop', 'let', 'closure', 'rec', 'atomic',
                          'operand'],
                         [6, 5, 4 if depth < 3 else 0, 6, 4 if depth < 2 else 0, 3,
                          1 if depth < 2 else 0, 6 if self.group else 0, 1, 1])[0]
        if kind == '':
            return []
        if kind == 'eval':
            boxed = [v for v, t in env if t == 'P']
            vs = [(self.fresh(), x) for x in r.sample(boxed, min(len(boxed), r.choice([1, 1, 2, 4, 12])))]
            env.extend((v, 'I') for v, _ in vs)
            return f'\n{p}in\n'.join(f'{p}let !(I# {v}) = {x}' for v, x in vs).split('\n') if vs else []
        if kind == 'let':
            t, v = r.choice('PPTSX'), self.fresh()
            out = [f'{p}let {r.choice(["", "!"]) if t != "X" else "!"}{v} = {self.expr(env, t)}']
            env.append((v, t))
            return out
        if kind == 'closure':
            t = r.choice('GGHKMQ')
            ats, rts = SIGS[t]
            h, ps = self.fresh('h'), [self.fresh('q') for _ in ats]
            funcs, group, self.funcs, self.group = self.funcs, self.group, [], ()
            out = [f'{p}let {h} :: {HTY[t]}', f'{p}    {h} {" ".join(ps)} =']
            out += self.arm(env + list(zip(ps, ats)), 3, rts, ind + 6)
            self.funcs, self.group = funcs, group
            env.append((h, t))
            return out
        # The types and the lines of what an unboxed tuple is bound to
        if kind == 'case':
            t = r.choice([t for _, t in env if t in CONS] + ['I', 'I'])
            n = r.choice([1, 2, 7])
            alts = CONS[t] if t in CONS else {f'{i}#': '' for i in range(n)}
            of = (r.choice([v for v, ty in env if ty == t]) if t in CONS else
                  f'(andI# (xorI# {self.expr(env, "I")} {a("I")}) {n}#)')  # xorI# as in cond
            ts, out = self.types(r.randint(1, 5)), [f'case {of} of']
            for c, fts in [x for x in alts.items() if r.random() < 0.9] + [('_', '')]:
                fs = [self.fresh() for _ in fts]
                out.append(f'{p}      {" ".join([c] + fs)} ->')
                out += self.arm(env + list(zip(fs, fts)), depth + 1, ts, ind + 8)
        elif kind == 'loop':
            ts, out = self.loops(env, depth, ind + 6)
        elif kind == 'atomic':
            ts, out = 'II', [f'atomic{r.randrange(len(ATOMICS))} {a("I")} {a("I")}']
        elif kind == 'operand':
            # A wide product or a division by a word in memory, odd and positive
            op, t = r.choice([('quotRemInt#', 'I'), ('quotRemWord#', 'W'), ('timesWord2#', 'W')])
            ts, out = t + t, [f'{op} {e(t)} (index{HTY[t][:-1]}Array# {a("A")}'
                              f' (40# +# (andI# {e("I")} 15#)))']
        else:
            t = r.choice('GGHKMQ')
            f, ats, ts = (self.expr(env, t, 1), *SIGS[t]) if kind == 'ucall' else r.choice(self.group)
            fuel = [v for v, ty in env if ty == 'N']
            out = [' '.join([f] + [f'({fuel[0]} -# 1#)' if t == 'N' else e(t) for t in ats])]
        vs = [self.fresh() for _ in ts]
        env.extend(zip(vs, ts))
        return [f'{p}let !{tup(vs)} = {out[0]}'] + out[1:]

    def loops(self, env, depth, ind):
        """A loop that is no tail call, or two that call each other and are
        each entered from outside: the types of the results, and the lines."""
        r = self.r
        p = ' ' * ind
        ts = self.types(r.randint(1, 8))
        names = [self.fresh('go') for _ in range(r.randint(1, 2))]
        bound = r.choice(['3#', '5#', f'(andI# (xorI# {self.atom(env, "I")} {self.atom(env, "I")}) 7#)'])
        out = ['let']
        for go in names:
            i, ps = self.fresh('i'), [self.fresh('p') for _ in ts]
            lenv = env + [(i, 'I')] + list(zip(ps, ts))
            out += [f'{p}  {go} :: {" -> ".join(HTY[t] for t in ["I"] + ts)} -> {tup(HTY[t] for t in ts)}',
                    f'{p}  {go} {i} {" ".join(ps)}',
                    f'{p}    | isTrue# ({i} >=# {bound}) = {tup(ps)}',
                    f'{p}    | otherwise =']
            out += self.stmts(lenv, depth + 1, r.randint(1, 4), ind + 6)
            nexts = lambda: f'({i} +# 1#) ' + ' '.join(f'({self.expr(lenv, t, 2)})' for t in ts)
            if len(names) == 2:
                out.append(f'{p}      case {self.cond(lenv)} of'
                           f' {{ 0# -> {names[0]} {nexts()}; _ -> {names[1]} {nexts()} }}')
            else:
                qs = [self.fresh() for _ in ts]
                out.append(f'{p}      case {go} {nexts()} of {tup(qs)} ->'
                           f' {tup(self.expr(lenv + list(zip(qs, ts)), t, 2) for t in ts)}')
        inits = lambda: '0# ' + ' '.join(f'({self.expr(env, t, 2)})' for t in ts)
        return ts, out + [f'{p}in case {self.cond(env)} of'
                          f' {{ 0# -> {names[0]} {inits()}; _ -> {names[-1]} {inits()} }}']

    def guard(self, env, rts):
        n, t = env[0]
        return (f'\n  | isTrue# ({n} <=# 0#) = {tup(self.expr(env, t, 2) for t in rts)}\n  | otherwise'
                if t == 'N' else '')

    def function(self, i):
        """A function, or a group of one or two that call one another."""
        names = self.r.choice([[f'f{i}'], [f'f{i}'], [f'f{i}', f'f{i}b']])
        fuel = ['N'] if len(names) == 2 or self.r.random() < 0.3 else []
        while True:
            sigs = [(n, fuel + ats, rts) for n, ats, rts in map(self.signature, names)]
            self.group = sigs if fuel else ()
            lines = '\n'.join(x for s in sigs for x in self.define(*s)).split('\n')
            self.group = ()
            cost = self.cost(lines, names)
            # most with a loop
            if cost <= WORK and (any(' go' in x for x in lines) or self.r.random() < 0.2):
                self.funcs += sigs
                self.costs = {**self.costs, **dict.fromkeys(names, cost)}
                return lines

    def cost(self, lines, names):
        """About the most lines that a call of one of names, a function or
        a group, runs."""
        loops, total, calls = [], 0, 0
        for x in lines:
            ind = len(x) - len(x.lstrip())
            loops = [y for y in loops if y[0] <= ind]
            m = re.search(r'isTrue# \(i\d+ >=# (?:.* )?(\d+)#', x)
            if m:
                loops.append((ind, int(m[1])))
            if re.search(r'let h\d+ ::', x):  # a closure, for calls of it in loops
                loops.append((ind + 1, 32))
            times = math.prod(n for _, n in loops)
            called = re.findall(r' = (f\d+b?) ', x)
            calls += times * sum(f in names for f in called)
            total += times * (1 + sum(self.costs.get(f, 0) for f in called)
                              + sum(3 * int(k) ** 2 for k in re.findall(r'rep \(I# (\d+)', x)))
        return total * (1 + calls + calls ** 2)

    def opaque(self, t):
        if t in 'NA':
            return self.lit(t)
        k = f'(ix k {self.r.randrange(1001, 65536, 2)})'
        if t in SIGS:
            return f'(pick{t} (andI# (oi {k}) 1#) {self.lit(t)} {self.lit(t)})'
        return f'(broadcastDoubleX2# (od {k}))' if t == 'X' else f'({HIDDEN.get(t, "o" + t.lower())} {k})'

    def main_lines(self):
        # Many calls of each function, for a heap check that fails at each of its
        # places once in a while: a nursery's block holds 4096 bytes
        out = ['main :: IO ()', 'main = do']
        for f, ats, rts in self.funcs:
            vs = [self.fresh('r') for _ in rts]
            shows = ' ++ " " ++ '.join(f'show ({BOX[t]} {v})' if t in BOX else f'show (I# {self.use(v, t)})'
                                       for v, t in zip(vs, rts))
            out.append(f'  mapM_ (\\ k -> case {f} {" ".join(self.opaque(t) for t in ats)} of')
            out.append(f'    {tup(vs)} -> putStrLn ("{f} " ++ {shows})) [0 .. 255]')
        return out


BOXED_HEADER = r'''
fmaddDouble_ :: Double# -> Double# -> Double# -> Double#
fmaddDouble_ x y z = fmaddDouble# x y (z +## od 0)
int2Float_ :: Int# -> Float#
int2Float_ x = int2Float# (x +# oi 0)

unI :: Int -> Int#
unI (I# x) = x
{-# NOINLINE th #-}
th :: Int -> Int -> Int
th (I# a) (I# b) = I# ((a *# 7#) +# b)

ix :: Int -> Int -> Int
ix k m = rem (quot (k * m) 64) 16
{-# NOINLINE op #-}
op :: Int -> Int
op k = ints !! k
data BA = BA ByteArray#
{-# NOINLINE array #-}
array :: BA
array = case runRW# (\s0 -> case newByteArray# 448# s0 of
    (# s1, m #) -> case unsafeFreezeByteArray# m (go m 0 s1) of (# s2, a #) -> (# s2, BA a #)) of
  (# _, a #) -> a
  where
    go :: MutableByteArray# RealWorld -> Int -> State# RealWorld -> State# RealWorld
    go _ 16 s = s
    go m k@(I# i) s = go m (k + 1) (writeFloatArray# m (64# +# i) (of1 k)
      (writeDoubleArray# m (16# +# i) (od k) (writeIntArray# m i (oi k)
      (writeIntArray# m (40# +# i) (orI# (uncheckedIShiftRL# (oi k) (andI# (1# +# i) 63#)) 1#) s))))
{-# NOINLINE oa #-}
oa :: Int -> ByteArray#
oa _ = case array of BA a -> a
'''

def data_type(g, t):
    """The type t of CONS, its boxed fields strict at even places; use, which
    depends on all of a value down to a depth; and hidden values."""
    cons = [(c, ts, [g.fresh('x') for _ in ts]) for c, ts in CONS[t].items()]
    o, last = f'o{t.lower()}', len(cons) - 1
    field = lambda x, k: ('(ot (k - 1))' if x == 'T' else
                          f'({HIDDEN.get(x, "op")} (ix k {991 * k + 101}))')
    return [f'data {t} = ' + ' | '.join(
                ' '.join([c] + ['!' * (x in 'PT' and k % 2 == 0) + HTY[x] for k, x in enumerate(ts)])
                for c, ts, _ in cons),
            f'use{t} :: Int# -> {t} -> Int#', f'use{t} 0# _ = 0#', f'use{t} n t = case t of',
            *(f'  {" ".join([c] + vs)} -> {k}# +# {g.mix(zip(vs, ts))}'.replace('useT 6#', 'useT (n -# 1#)')
              for k, (c, ts, vs) in enumerate(cons)),
            f'{{-# NOINLINE {o} #-}}', f'{o} :: Int -> {t}', f'{o} k = case rem k {last + 1} of',
            *(f'  {k if k < last else "_"} -> {" ".join([c] + [field(x, m) for m, x in enumerate(ts)])}'
              for k, (c, ts, _) in enumerate(cons)), '']

def atomic_fun(i, op):
    return f'''
{{-# INLINE atomic{i} #-}}
atomic{i} :: Int# -> Int# -> (# Int#, Int# #)
atomic{i} a b = case runRW# (\\s0 -> case newByteArray# 8# s0 of
  (# s1, m #) -> case {op} (writeIntArray# m 0# a s1) of
    (# s2, x #) -> case atomicReadIntArray# m 0# s2 of
      (# s3, y #) -> (# s3, x, y #)) of
  (# _, x, y #) -> (# x, y #)
'''

def unknown_funs(g, t):
    """Functions of SIGS' type t: one that takes its arguments at once, one that
    takes the first and does work before the others, one that takes one more
    and is applied to it, and the choice between two."""
    ats, rts = SIGS[t]
    out = []
    for k in range(3):
        ps, c = [g.fresh('a') for _ in ats], g.fresh('a')
        env = list(zip(ps, ats))
        res = tup(g.expr(env + [(c, 'P')] * (k > 0), x, 1) for x in rts)
        out += [f'{{-# NOINLINE u{t}{k} #-}}',
                f'u{t}{k} :: {"Int -> " * (k == 2)}{HTY[t]}',
                (f'u{t}0 {" ".join(ps)} = {res}',
                 f'u{t}1 {ps[0]} = case th 3 (I# {g.expr(env[:1], "I", 1)}) of'
                 f' {c} -> {c} `seq` \\ {" ".join(ps[1:])} -> {res}',
                 f'u{t}2 {c} {" ".join(ps)} = {res}')[k]]
    vs = [g.fresh() for _ in rts]
    return out + [f'{{-# NOINLINE use{t} #-}}', f'use{t} :: {HTY[t]} -> Int#',
                  f'use{t} f = case f {" ".join(g.lit(a) for a in ats)} of {tup(vs)} -> {g.mix(zip(vs, rts))}',
                  f'{{-# NOINLINE pick{t} #-}}',
                  f'pick{t} :: Int# -> {HTY[t]} -> {HTY[t]} -> {HTY[t]}',
                  f'pick{t} 0# f _ = f', f'pick{t} _ _ f = f', '']

HEADER = r'''{-# LANGUAGE MagicHash, UnboxedTuples, BangPatterns, ExtendedLiterals #-}
{-# OPTIONS_GHC -Wno-all #-}
module Main (main) where
import GHC.Exts
import GHC.IO (IO (..))
import Foreign.C.Types

foreign import ccall unsafe "labs" c_labs :: Int -> Int
foreign import ccall safe "labs" c_labs_safe :: Int -> Int
foreign import ccall unsafe "fabs" c_fabs :: Double -> Double
foreign import ccall unsafe "fabsf" c_fabsf :: Float -> Float
foreign import ccall unsafe "ldexp" c_ldexp :: Double -> CInt -> Double

{-# NOINLINE ukA #-}
ukA, ukB, ukC :: Int# -> Int#
ukA x = x +# 1#
{-# NOINLINE ukB #-}
ukB x = x *# 3#
ukC x = notI# x

{-# NOINLINE pick #-}
pick :: Int -> (Int# -> Int#) -> Int# -> Int#
pick 0 _ x = ukB x
pick 2 _ x = ukC x
pick _ f x = f x

{-# NOINLINE rep #-}
rep :: Int -> [Int] -> [Int]
rep 0 _ = []
rep n xs = xs ++ rep (n - 1) (map (+ n) xs)

sumL :: [Int] -> Int
sumL = go 0 where
  go !a [] = a
  go !a (x : xs) = go (a + x) xs

ints :: [Int]
ints = [0, 1, -1, 2, 63, 64, 255, -128, 65535, 2147483648, maxBound, minBound, 12345, -987654321, 7, 42]
words' :: [Word]
words' = [0, 1, 2, 255, 256, 65535, 4294967295, 4294967296, maxBound, 12345, 987654321, 7, 42, 3, 8, 1024]
doubles :: [Double]
doubles = [0, 1, -1, 0.5, -0.25, 3.25, 1.0e10, -1.0e-3, 1.5, 2.5, 1024, 7, 42, -3.75, 1.0e300, 9.5]
floats :: [Float]
floats = [0, 1, -1, 0.5, -0.25, 3.25, 1.0e10, -1.0e-3, 1.5, 2.5, 1024, 7, 42, -3.75, 1.0e30, 9.5]
{-# NOINLINE oi #-}
oi :: Int -> Int#
oi k = case ints !! k of I# x -> x
{-# NOINLINE ow #-}
ow :: Int -> Word#
ow k = case words' !! k of W# x -> x
{-# NOINLINE od #-}
od :: Int -> Double#
od k = case doubles !! k of D# x -> x
{-# NOINLINE of1 #-}
of1 :: Int -> Float#
of1 k = case floats !! k of F# x -> x
'''

def bytes_fun(size):
    return f'''
bytes{size} :: Int# -> Int# -> Int#
bytes{size} a b = case runRW# (\\s0 -> case newByteArray# {size * 2}# s0 of
  (# s1, m #) -> case setByteArray# m 0# {size * 2}# (andI# a 255#) s1 of
    s2 -> case writeWord8Array# m (remInt# (andI# b 65535#) {size}#) (wordToWord8# (int2Word# b)) s2 of
      s3 -> case copyMutableByteArrayNonOverlapping# m 0# m {size}# {size}# s3 of
        s4 -> case readWord8Array# m (remInt# (andI# a 65535#) {size}# +# {size}#) s4 of
          (# s5, w #) -> case readWord8Array# m (remInt# (andI# b 65535#) {size}#) s5 of
            (# s6, x #) -> (# s6, I# (word2Int# (word8ToWord# w) +# (256# *# word2Int# (word8ToWord# x))) #)) of
  (# _, I# r #) -> r
'''

def program(seed, size=6):
    g, bodies = G(seed, size), []
    if seed >= BOXED:
        g = B(seed, size)
        bodies = [BOXED_HEADER] + [atomic_fun(i, op) for i, op in enumerate(ATOMICS)]
        bodies += [x for t in CONS for x in data_type(g, t)] + [x for t in SIGS for x in unknown_funs(g, t)]
    for i in range(g.r.randint(3, 6)):
        bodies.extend(g.function(i))
        bodies.append('')
    out = [HEADER]
    out += [bytes_fun(s) for s in [1, 2, 7, 8, 16, 24, 31, 32, 64, 128]]
    out += ['\n'.join(bodies), '\n'.join(g.main_lines())]
    return '\n'.join(out) + '\n'


def arguments(text, name):
    """The two arguments of each application of the primop name in text."""
    out = []
    for m in re.finditer(r'(?:\(|= )' + name + ' ', text):
        i, args = m.end(), []
        while len(args) < 2:
            depth, start = 0, i
            while depth or text[i] not in ' )\n':
                depth += {'(': 1, ')': -1}.get(text[i], 0)
                i += 1
            args.append(text[start:i])
            i += 1
        out.append(args)
    return out


# A mark of each kind of statement and of the primops the docstring names.
MARKS = [r'let !\(# ', ' = case ', r'let go\d+ :: ', r'go\d+ \(i\d+ \+# 1#\)', 'c_labs ',
         'c_labs_safe ', 'c_fabs ', 'c_fabsf ', 'c_ldexp ', 'quotRemInt# ',
         'quotRemWord# ', 'timesInt2# ', 'timesWord2# ', 'addIntC# ', 'subWordC# ',
         ' = pick ', 'sumL \\(rep ', r' = bytes\d+ ', 'plusDoubleX2# ', 'fmaddDouble# ',
         'popCnt# ', 'clz# ', 'narrow8Int# ', 'pdep# ']
# The same for the boxed programs: their statements, and a value of each type.
BOXED_MARKS = [r'let !\(I# v\d+\) = [av]\d+$', r'C v\d+ v\d+ v\d+ ->', r'S7 v\d+ v\d+ ->', r' 6# ->$',
               r' = v\d+ \(', r'let h\d+ :: ', r' = \(pick[GHKMQ] ', r' = f\d+b? \(a\d+ -# 1#\)',
               r'\| isTrue# \(a\d+ <=# 0#\)', r'case go\d+ \(i\d+ \+# 1#\)', r'0# -> go\d+ \(i',
               r' = atomic\d ', r'quotRemWord# .*\(indexWordArray# ', r'let [av]\d+ = ',
               r'let !v\d+ = \(plusDoubleX2# ', r'\(\\ q\d+ q\d+ -> ', r'\(indexDoubleArray# a\d+ ']
# The operands that must keep a primop defined on every input.
GUARDS = {'uncheckedIShiftL#': r'\(andI# .* 63#\)$', 'uncheckedIShiftRA#': r'\(andI# .* 63#\)$',
          'uncheckedIShiftRL#': r'\(andI# .* 63#\)$', 'uncheckedShiftL#': r'\(andI# .* 63#\)$',
          'uncheckedShiftRL#': r'\(andI# .* 63#\)$', 'quotInt#': r'\(orI# .* 1#\)$',
          'remInt#': r'(\(orI# .* 1#\)|[1-9][0-9]*#)$', 'quotWord#': r'\(or# .* 1##\)$',
          'remWord#': r'\(or# .* 1##\)$'}
# In the boxed programs an array's index too, within its part, of which words 40
# to 55 are odd and positive.
BOXED_GUARDS = {**GUARDS, 'indexIntArray#': r'(\(40# \+# )?\(andI# .* 15#\)\)?$|3#$',
                'quotRemInt#': r'\(orI# .* 1#\)$|\(indexIntArray# .* \(40# \+# \(andI# .* 15#\)\)\)$',
                'quotRemWord#': r'\(or# .* 1##\)$|\(indexWordArray# .* \(40# \+# \(andI# .* 15#\)\)\)$',
                'indexDoubleArray#': r'\(16# \+# \(andI# .* 15#\)\)$',
                'indexFloatArray#': r'\(64# \+# \(andI# .* 15#\)\)$'}


def self_test():
    bad = []
    if program(5) != program(5):
        bad.append('one seed gave two programs')
    if program(5) == program(6):
        bad.append('two seeds gave one program')
    if program(5) == program(5, 12):
        bad.append('--size changed nothing')
    if 'data T = ' in program(9999999) or 'data T = ' not in program(10000000):
        bad.append('the boxed programs do not start at seed 10000000')
    for first, marks, guards in (1, MARKS, GUARDS), (BOXED, BOXED_MARKS, BOXED_GUARDS):
        whole = '\n'.join(program(s) for s in range(first, first + 40))
        for mark in marks:
            if not re.search(mark, whole, re.M):
                bad.append(f'no program in 40 has {mark!r}')
        for name, guard in guards.items():
            args = arguments(whole, name)
            if not args:
                bad.append(f'no program in 40 has {name}')
            for a in args:
                if not re.match(guard, a[1]):
                    bad.append(f'{name}\'s operand {a[1][:60]} may be out of range')
                    break
    g = G(1, 6)
    env = [('x', 'I'), ('y', 'W'), ('z', 'D'), ('u', 'F')]
    if not all(re.search(rf'\b{v}\b', g.mix(env)) for v, _ in env):
        bad.append(f'mix leaves a value out: {g.mix(env)}')
    for op in 'fmaddDouble# ', 'int2Float# ':  # BOXED_HEADER's use alone
        if whole.count(op) != 40:
            bad.append(f'a boxed program uses {op}')
    # A call within a group passes less than the caller's fuel: else it may not end
    group = None
    for x in whole.split('\n'):
        m = re.match(r'(f\d+)b? ', x)
        group = m[1] if m else group
        for f, fuel in re.findall(r' = (f\d+)b? (\(a\d+ -# 1#\)|\S+)', x):
            if f == group and '-#' not in fuel:
                bad.append(f'a call within the group of {f} passes {fuel}')
    b = B(1, 6)
    b.costs = {'f1': 11}
    for lines, name, want in ((['    | isTrue# (i1 >=# 5#) = (# p1, p2 #)', '      y', '  in z'], 'f1', 11),
                              (['    | isTrue# (i1 >=# (andI# v1 7#)) = x', '      let !(# v2 #) = f1 v1',
                                '  in z'], 'f2', 92),
                              (['  let !(# v2 #) = f3 (a1 -# 1#)', '  z'], 'f3', 6),
                              (['  let h1 :: Int', '      h1 = x', '  in z'], 'f4', 65)):
        if b.cost(lines, [name]) != want:
            bad.append(f'the cost of {lines} is {b.cost(lines, [name])}, not {want}')
    # Each function is called three times, its results printed.
    g = G(1, 6)
    g.funcs = [('f0', ['I'], ['I'])]
    lines = '\n'.join(g.main_lines())
    if lines.count('case f0 ') != 3 or lines.count('putStrLn') != 3:
        bad.append(f'main: {lines[:200]}')
    for x in bad:
        print('FAIL', x)
    print('ok   gen.py self-test' if not bad else f'{len(bad)} failed')
    return 1 if bad else 0


def main():
    if sys.argv[1:] == ['--self-test']:
        return self_test()
    if len(sys.argv) not in (2, 4) or (len(sys.argv) == 4 and sys.argv[2] != '--size'):
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    size = int(sys.argv[3]) if len(sys.argv) == 4 else 6
    # print's newline and the blank lines between parts are part of the program
    sys.stdout.write(program(int(sys.argv[1]), size))
    return 0


if __name__ == '__main__':
    sys.exit(main())
