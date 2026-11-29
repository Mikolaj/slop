# GHC issue: x86-64: under `-fregs-graph` or `-fregs-iterative`, `takeRegRegMoveInstr` matches a scalar `MOV` out of a vector register as a move, so the vector is reloaded at 8 bytes and loses its upper lane

Filed as GHC [#28217](https://gitlab.haskell.org/ghc/ghc/-/work_items/28217) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **x86-64: under `-fregs-graph` or `-fregs-iterative`, `takeRegRegMoveInstr` matches a scalar `MOV` out of a vector register as a move, so the vector is reloaded at 8 bytes and loses its upper lane**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, and of the x86-64 programs they built; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `takeRegRegMoveInstr`, `graphAddCoalesce`, "fregs-graph vector", "fregs-graph SIMD", "regs-graph wrong result", "upper lane" and "coalesce vector register": no report; #27619 reports under-sized spill and reload formats from the liveness analysis; the body names #26526 and #27993. The body uses no placeholder.

## Summary

On x86-64, a program that unpacks a `broadcastDoubleX2#` of its argument, calls an unsafe foreign function and then adds both lanes prints `1.0` where `2.0` is meant, built at `-O1` or `-O2` under `-fregs-graph` or `-fregs-iterative`. Built at `-O1` or `-O2` with the linear allocator, or at `-O0 -fregs-graph`, it prints `2.0`.

**Where.** The case for `MOV` of `takeRegRegMoveInstr` in `GHC.CmmToAsm.X86.Instr` ([lines 1279--1287][u47a]) returns a `MOV` as a move between registers where its format is not a vector format ([line 1283][u47b]) and both registers are of one class ([line 1287][u47c]), testing the move's format and not the registers'. The lane-0 case of `vector_float_extract` in `GHC.CmmToAsm.X86.CodeGen` ([lines 1963--1964][u47d]) emits such a `MOV FF64` from a vector register, and `slurpConflicts` in `GHC.CmmToAsm.Reg.Liveness` ([lines 406--409][u47e]) gives each such move to `buildGraph` in `GHC.CmmToAsm.Reg.Graph` ([lines 303--331][u47f]), which joins its registers by `graphAddCoalesce` ([lines 364--393][u47g]).

**What goes wrong.** Lane 0 of a `DoubleX2#` is extracted by a `MOV` at `FF64` from the vector's register, and `takeRegRegMoveInstr` returns it as a move between registers because `FF64` is not a vector format and both registers are of the floating-point class. As read in the code, the graph allocator then records the move as a candidate for coalescing and joins the vector's virtual register with the scalar's, and the joined register is reloaded at the scalar's 8-byte format by a `movsd`, losing the upper lane that the `movhlps` then reads. The linear allocator aliases a move only where the source dies, as read in the code, and the program built with it prints the right result here, #26526 having blamed this `MOV FF64` for the allocator's handling of the vector's register at the scalar format, which lost its upper lane, and its fix having changed the linear allocator alone. At `-O0 -fregs-graph` both lanes are extracted before the call, so that the vector is not live across it. #27993 reports wrong results from the graph allocator's vector spills, by the size of the slot, and whether one fix covers both was not tried.

## Steps to reproduce

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
import GHC.Exts

foreign import ccall unsafe "fabs" c_fabs :: Double -> Double

f n a =
  let (# x, y #) = unpackDoubleX2# (broadcastDoubleX2# a)
  in let !_ = c_fabs (D# a)
  in case n of
       0# -> x
       _  -> x +## y
{-# NOINLINE f #-}
main = print (D# (f 1# 1.0##))
```

```
ghc -O1 -fregs-graph -o q1-O1fregsgraph Q1.hs; ./q1-O1fregsgraph
```

```
1.0
```

`ghc -S -O1 -fregs-graph Q1.hs` has the vector spilled at 16 bytes and reloaded at 8, no other instruction storing to that slot, the upper lane then being read from the zeroed upper half:

```
	movupd %xmm2,64(%rsp)
...
	call fabs
...
	movsd 64(%rsp),%xmm2
...
	movhlps %xmm0,%xmm0
```

## Expected behavior

The program prints `2.0` when built at `-O1` or `-O2` under `-fregs-graph` or `-fregs-iterative`, as it does with the linear allocator.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386. For i386, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description.
* **Affected.** x86-64, under `-fregs-graph` and `-fregs-iterative`, since 9.12.1, shown at `-O1` and `-O2`, while under an i386 target description, the NCG's code being the same, the assembly of `f` at `-O1 -fregs-graph` stores the scalar at 8 bytes and reloads it at 16 before a broadcast, which loses nothing.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for i386, the target description above

[u47a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1279-1287
[u47b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1283
[u47c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1287
[u47d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1963-1964
[u47e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L406-409
[u47f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L303-331
[u47g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L364-393

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
