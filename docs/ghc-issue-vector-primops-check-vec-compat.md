# GHC issue: Every NCG target but i386 and x86-64: the vector arithmetic primops skip `checkVecCompatibility`, so an unsupported vector panics in the NCG where a broadcast stops with a sorry

Filed as GHC [#28220](https://gitlab.haskell.org/ghc/ghc/-/work_items/28220) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **Every NCG target but i386 and x86-64: the vector arithmetic primops skip `checkVecCompatibility`, so an unsupported vector panics in the NCG where a broadcast stops with a sorry**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, AArch64, 32-bit and 64-bit PowerPC, RISC-V 64, LoongArch 64 and wasm32. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `checkVecCompatibility`, "Width too big", "Unknown width to load", "PPC pprInstr", `someWasmTypeFromCmmType`, `floatVecOp`, "invalid vector format", "SIMD vector instructions are not supported on this architecture", "SIMD RISC-V", "SIMD wasm", "SIMD PowerPC" and `plusDoubleX2`: no report; #25887, open, reports a panic of 9.12.2's AArch64 NCG in `getRegister'` on a 128-bit vector literal, for a program that applies `plusDoubleX2#`, and #25030 tracks the NCG's SIMD support. The body uses no placeholder.

## Summary

A Haskell `plusDoubleX2#` panics without a flag and at `-O1` under RISC-V 64 ("Width too big! Cannot load: W128"), LoongArch 64 ("Unknown width to load: W128"), 32-bit PowerPC and 64-bit PowerPC ELFv1 and ELFv2 ("PPC pprInstr: VecFormat") and wasm32 ("someWasmTypeFromCmmType: unsupported CmmType Fx2V128") target descriptions, as do the `DoubleX4#`, `DoubleX8#` and `Int64X4#` sums, and under AArch64 these wider sums panic with "floatVecOp: invalid vector format" or "intVecOp: invalid vector format". A broadcast of the same vectors stops instead with GHC's sorry error, "SIMD vector instructions are not supported on this architecture." or, on AArch64, its 256- or 512-bit form, such as "256-bit wide SIMD vector instructions are not supported.". On x86-64, and for the 256-bit forms on i386, the sums reach the NCG and do not panic, the NCG's own `sorry` in `movInstr` stopping `plusDoubleX4#` with "256-bit wide vectors require -mavx2", at `-O0`, `-O1` and under `-mavx`, and `plusDoubleX8#` with "512-bit wide vectors require -mavx512f", where the broadcasts stop at the check's "256-bit wide floating-point SIMD vector instructions require at least -mavx." and its `-mavx512f` form.

**Where.** The cases of `emitPrimOp` in `GHC.StgToCmm.Prim` for the vector arithmetic, bitwise and FMA primops, from `VecAddOp` to `VecFNMSub` ([lines 1584--1642][u52a]), call no `checkVecCompatibility` ([lines 2694--2729][u52b]). The cases above them, from `VecBroadcastOp` to `VecShuffleOp` ([lines 1012--1142][u52c]), call it.

**What goes wrong.** `checkVecCompatibility` is where StgToCmm rejects, by `sorry`, a vector that the target cannot compile: any vector on RISC-V, LoongArch, PowerPC and wasm32, and one wider than 128 bits on AArch64. Only the cases from `VecBroadcastOp` to `VecInsertOp`, the index, read and write ops of a vector or its scalars in a byte array or at an address, and `VecShuffleOp` call it, so a vector arithmetic primop alone emits vector operations and vector-typed locals into Cmm unchecked. The native code generator then reaches a vector width or format it has no case for and panics, at `-O0` in the load of the vector arguments on RISC-V and LoongArch, in the printer of PowerPC, in `someWasmTypeFromCmmType` of wasm32 and in `floatVecOp` or `intVecOp` of AArch64.

## Steps to reproduce

Under a RISC-V 64 target description:

```haskell
{-# LANGUAGE MagicHash #-}
module M8 where
import GHC.Exts
f = plusDoubleX2#
```

```
ghc -S M8.hs -o M8-rv64.s
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	Width too big! Cannot load: W128
  Fx2V128[Sp]
```

The compile exits 1, and so it does at `-O1`. Under LoongArch 64 it panics with "Unknown width to load: W128", under 32-bit PowerPC and 64-bit PowerPC ELFv1 and ELFv2 with "PPC pprInstr: VecFormat", and under wasm32 with "someWasmTypeFromCmmType: unsupported CmmType Fx2V128", for 32-bit PowerPC and wasm32 `f = plusDoubleX2#` importing `GHC.Prim` alone. Under an AArch64 description `M8.hs` compiles, and with `f = plusDoubleX4#` the compile panics with "floatVecOp: invalid vector format". The broadcast stops with the sorry, as `B2.hs` shows under the RISC-V 64 description:

```haskell
{-# LANGUAGE MagicHash, NoImplicitPrelude #-}
module B2 (f) where
import GHC.Prim
f :: Double# -> DoubleX2#
f a = broadcastDoubleX2# a
```

```
ghc -S -O0 B2.hs -o B2rv64.s
```

```
ghc: sorry! (unimplemented feature or known bug)
  GHC version 10.1.20261124:
	SIMD vector instructions are not supported on this architecture.
```

## Expected behavior

Under the RISC-V 64, LoongArch 64, PowerPC and wasm32 descriptions `f = plusDoubleX2#`, and under the AArch64 description `f = plusDoubleX4#`, stop with GHC's sorry error, as the broadcast of the same vector does, and do not panic.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Other targets were compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386, AArch64, 32-bit PowerPC Linux, 64-bit PowerPC ELFv1 or ELFv2, RISC-V 64, LoongArch 64 or wasm32. For i386, 32-bit PowerPC and wasm32, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. A command shown for another target leaves out `-B<lib>`, which its run carried.
* **Affected.** RISC-V 64, LoongArch 64, PowerPC and wasm32 for any vector, and AArch64 for vectors wider than 128 bits, of floats and integers, from Haskell, shown without a flag and at `-O0` and `-O1` on every target named, the AArch64 panic in no final release, as `floatVecOp` came with 2a218737d6 (2025-10-29), first in the pre-release 10.0.1-alpha1, and 9.14.1's AArch64 NCG sends vectors to `vectorsNeedLlvm`, and the release in which each other target first panics not being dated.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for the other targets, the target descriptions above

[u52a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L1584-1642
[u52b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L2694-2729
[u52c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L1012-1142

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
