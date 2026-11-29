# GHC issue: i386 and x86-64 but not Darwin: `shortcutJump` shortcuts a jump table's entry by one step only, so `-dasm-lint` panics in `sanityCheckCfg` on a chain of jumps

Filed as GHC [#28218](https://gitlab.haskell.org/ghc/ghc/-/work_items/28218) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **i386 and x86-64 but not Darwin: `shortcutJump` shortcuts a jump table's entry by one step only, so `-dasm-lint` panics in `sanityCheckCfg` on a chain of jumps**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself, and of the programs they built; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `shortcutJump`, `JMP_TBL`, `sanityCheckCfg`, "Block list and cfg nodes don't match", "cfg not in lockstep", "missing edges", "jump table shortcut" and "dasm-lint": no report; #28179 reports the same panic from an i386 SIMD operation whose operands contain 64-bit shifts, and #15104, closed in 2018, the targets of a `JMP_TBL` falling out of step with its static table after shortcutting; the body names #28138 and !17008. The body uses no placeholder.

## Summary

On x86-64 under `-dasm-lint`, a Haskell `case` of seven alternatives, three of which reach a local function `b2`, two through `b1`, which only calls `b2`, stops the compile with the panic "Block list and cfg nodes don't match", reporting a missing edge. This was shown at `-O2` and, with `-fasm-shortcutting`, at `-O0` and `-O1`, while the module compiles at `-O2` without `-dasm-lint` and at `-O2 -fno-asm-shortcutting -dasm-lint`, and the program built at `-O2` prints the right result. Both functions are needed, `b2`'s free variable keeping the joins local at `-O2` and `b1`'s two calls with distinct arguments keeping its block.

**Where.** The case for `JMP_TBL` of `shortcutJump` in `GHC.CmmToAsm.X86.Instr` ([lines 1533--1540][u48a]) applies the shortcut once to each entry by `updateBlock`, where the case for `JXX` ([lines 1526--1532][u48b]) follows the chain, and `shortcutStatic` ([lines 1550--1563][u48c]) rewrites the table's statics by `shortBlockId`, which follows the chain. `jumpDestsOfInstr` ([line 1059][u48d]) returns the destinations of a `JMP_TBL` from its entries, and `sanityCheckCfg` in `GHC.CmmToAsm.CFG` ([lines 226--233][u48e]) compares them with the CFG, which `shortcutWeightMap` ([lines 319--322][u48f]) has updated by the whole chains.

**What goes wrong.** The case for `JMP_TBL` of `shortcutJump` replaces each entry by `fn bid` once, so where the destination is itself a block holding only a jump that is shortcut, the entry still names that block, which shortcutting removes. The table's statics are rewritten through `shortBlockId`, which follows the whole chain, so the emitted code is right, and `shortcutWeightMap` collapses the chains in the CFG. `jumpDestsOfInstr` of the instruction yields the one-step target, an edge that the CFG lacks, so `sanityCheckCfg` panics under `-dasm-lint`, or in a compiler built with `DEBUG` as read in the code, and `-finfo-table-map` skips the check, as read in the code too. #28138 reports an assembler error under `-fPIC` from shortcutting a relative jump table's entries to labels that are not blocks, and its draft fix !17008, as read in its diff, restricts this case and `shortcutStatic` to blocks for such a table but keeps the single step, so it would not cure this bug. It also, as read in that diff, lets `shortcutBranches` run on Darwin, whose jump tables are relative as under `-fPIC`, so that the bug would reach Darwin.

## Steps to reproduce

```haskell
{-# LANGUAGE MagicHash #-}
module N2 where
import GHC.Exts
f x y z =
  let b2 b = b +# z
      b1 a = b2 a
      {-# NOINLINE b1 #-}
  in case x of
       0# -> b1 y
       1# -> b1 1#
       2# -> b2 2#
       3# -> 0#
       4# -> 1#
       5# -> 2#
       _  -> 3#
```

```
ghc -c -O2 -dasm-lint N2.hs -o N2-O2.o
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	Block list and cfg nodes don't match
  difference: []
  missing edges: [(n1, twS)]
  stale edges: [(n1, n7)]
...
  cfg not in lockstep
```

The compile exits 1, and the same panic comes at `-O2 -fPIC -dasm-lint`, at `-O0 -fasm-shortcutting -dasm-lint` and at `-O1 -fasm-shortcutting -dasm-lint`. At `-O2 -fno-asm-shortcutting -dasm-lint`, at `-O2 -dasm-lint -finfo-table-map` and at `-O2` alone the module compiles with exit 0. The code is right: with the driver `main = print [I# (f x 10# 100#) | I# x <- [0..7]]`, the program built at `-O2` prints `[110,101,102,0,1,2,3,3]`.

## Expected behavior

`ghc -c -O2 -dasm-lint N2.hs -o N2-O2.o` compiles with exit 0, as `-O2` alone does, `jumpDestsOfInstr` of the jump table yielding the edges that the CFG holds.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. A block label or a unique in an output, such as `twS` or `n7`, is fixed by the program, the flags and the compiler's code.
* **Affected.** i386 and x86-64 but not Darwin, under `-fasm-shortcutting`, the default at `-O2`, with `-dasm-lint` or in a compiler built with `DEBUG` and not under `-finfo-table-map`, the table emitted being right, the panic in no release, as it needs the missing-edges check that e4498112ec (2026-11-09) added to `sanityCheckCfg`, 9.14.1's comparing node sets only, and the one-step entries dating from 8.6.1 with no visible effect before that check, shown on x86-64 from Haskell at `-O2` and, with `-fasm-shortcutting`, at `-O0` and `-O1`.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[u48a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1533-1540
[u48b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1526-1532
[u48c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1550-1563
[u48d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1059
[u48e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L226-233
[u48f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L319-322

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
