# GHC issue: i386 and x86-64: a 256-bit integer broadcast emits a `movd` to a `ymm` register and a `vpbroadcast` from one, which the assembler rejects

Filed as GHC [#28211](https://gitlab.haskell.org/ghc/ghc/-/work_items/28211) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **i386 and x86-64: a 256-bit integer broadcast emits a `movd` to a `ymm` register and a `vpbroadcast` from one, which the assembler rejects**. The body rests on a reading of master 56bb91d95f's code, on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, and on runs of the released compilers 9.12.4 and 9.14.1 for x86-64, the output assembled with GNU as 2.42 and, for x86-64, clang-18. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `vector_int_broadcast_avx2`, `vpbroadcast`, `vpbroadcastd`, "operand type mismatch for movd", "operand type mismatch", "operand size mismatch for pshufd", `pprMovdOpOp`, `pprBroadcast`, `broadcastInt32X8`, "movd ymm", "256-bit integer" and "vector broadcast": no report; #25658, closed, reports an operand type mismatch for `movsd` from `unpackInt64X2#`, and #27767 a miscompiled 256-bit `fmaddDoubleX4#`; the body names !16813 and !16836. The body names #28222, the joint issue, and #28212.

## Summary

On x86-64 under `-mavx2`, a broadcast to an `Int32X8#` compiles to `movd %r14d,%ymm1` and `vpbroadcastd %ymm1,%ymm1`, which GNU as 2.42 and clang-18 reject, shown at `-O1`, and under `-mavx512f` at `-O0` the compile stops with the assembler's errors. On i386 under `-mavx2` at `-O0` the same broadcast compiles to `movd %eax,%ymm0` and `vpbroadcastd %ymm0,%ymm0`, which GNU as rejects in 32-bit mode, shown under an i386 target description.

**Where.** `vector_int_broadcast_avx2` in `GHC.CmmToAsm.X86.CodeGen` ([lines 1361--1378][u40a]), local to `getRegister'` and reached from its case for `MO_V_Broadcast` ([lines 1076--1078][u40b]), computes the vector's format ([lines 1367--1372][u40c]) and gives it as the destination format of a `MOVD` and the source format of a `VPBROADCAST` ([lines 1376--1377][u40d]). In `GHC.CmmToAsm.X86.Ppr`, `pprMovdOpOp` ([lines 1288--1303][u40e]) prints each operand at its own format, and `pprBroadcast` ([lines 1469--1476][u40f]) prints the source at the format of its `scalarFormat` argument.

**What goes wrong.** The helper computes one format, the whole vector's, and gives it both as the `MOVD`'s destination format and as the `VPBROADCAST`'s source format. For a 256-bit vector that format makes `pprMovdOpOp` and `pprBroadcast` name a `ymm` register for these operands. `movd` has no form with a `ymm` operand, and a `vpbroadcast` from a vector register has only an `xmm` source, so `movd %eax,%ymmN` and `vpbroadcastd %ymmN,%ymmN` are not valid instructions. For 128 bits the vector format names an `xmm` register, so those broadcasts assemble but for i386's 64-bit lanes, rejected by the bug of section 3.5 of #28222, and a 512-bit broadcast never reaches the helper, panicking as #28212 says. !16813, an open draft, as read in its diff, would cure this bug, giving the `MOVD` and the `VPBROADCAST`'s source a 128-bit format whatever the vector's width, and !16836 builds on it.

## Steps to reproduce

On x86-64:

```haskell
{-# LANGUAGE MagicHash #-}
module K1 where
import GHC.Exts
f = broadcastInt32X8#
```

```
ghc -S -fforce-recomp -O1 -mavx2 K1.hs -o K1-O1.s; as K1-O1.s -o K1.o; clang-18 -c -x assembler K1-O1.s -o K2.o
```

The output has:

```
	movd %r14d,%ymm1
	vpbroadcastd %ymm1,%ymm1
```

GNU as stops with:

```
K1-O1.s:14: Error: operand type mismatch for `movd'
K1-O1.s:15: Error: operand type mismatch for `vpbroadcastd'
```

and clang-18 with `K1-O1.s:14:13: error: invalid operand for instruction` and an error at line 15 too. `ghc -c` fails with both errors from the assembler that GHC runs, at `-O0 -mavx512f` and at `-O1 -mavx2`. Under an i386 target description, `f = broadcastInt32X8#`, importing `GHC.Prim` alone, at `-O0 -mavx2` has `movd %eax,%ymm0` and `vpbroadcastd %ymm0,%ymm0`, and `i686-linux-gnu-as --32` stops with:

```
K2.s:16: Error: operand type mismatch for `movd'
K2.s:17: Error: operand type mismatch for `vpbroadcastd'
```

Every other 256-bit integer broadcast fails the same way on x86-64 at `-O0 -mavx2`, with `movq` for 64-bit lanes, and on i386. There `Int64X4#` has `movq %eax,%ymm0` and `vpbroadcastq %ymm0,%ymm0`, both rejected, the high half being loaded into `%ecx` and unused, so the 64-bit lane shows this error as well as that of section 3.5 of #28222.

## Expected behavior

`f = broadcastInt32X8#` compiles, on x86-64 and on i386, to a `movd` into an `xmm` register and a `vpbroadcastd` from that `xmm` register, which the assemblers accept, so that `ghc -c` exits 0 at `-O0 -mavx512f` and at `-O1 -mavx2`.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386. For i386, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. The compiler's output for another target was assembled where the body says so. The body also rests on runs of the released compilers it names, for x86-64. The GNU as messages quoted are those of GNU as 2.42, which the compiler runs through gcc 13.3 on the x86-64 host.
* **Affected.** i386 and x86-64 under `-mavx2` or `-mavx512f`, since 9.12.3 for the `movd`, which 9.12.3 and 9.12.4 follow with a `pshufd` on the `ymm` register, which the assembler rejects too, and since 9.14.1 for the `vpbroadcast`, shown for 9.12.4 on x86-64 at `-O1 -mavx2`, and for master's code for every 256-bit integer broadcast on x86-64 and on i386, and for `Int32X8#` at `-O0` and `-O1`.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for i386, the target description above

[u40a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1361-1378
[u40b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1076-1078
[u40c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1367-1372
[u40d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1376-1377
[u40e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1288-1303
[u40f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1469-1476

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
