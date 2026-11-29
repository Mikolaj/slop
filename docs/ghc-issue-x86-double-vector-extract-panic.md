# GHC issue: i386 and x86-64: extracting a lane past the first two of a 256-bit or 512-bit `Double` vector panics in `vector_float_extract`

Filed as GHC [#28216](https://gitlab.haskell.org/ghc/ghc/-/work_items/28216) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **i386 and x86-64: extracting a lane past the first two of a 256-bit or 512-bit `Double` vector panics in `vector_float_extract`**. The body rests on a reading of master 56bb91d95f's code and of 9.12.1's, on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, and on runs of the released compilers 9.12.4 and 9.14.1 for x86-64; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `vector_float_extract`, "Unsupported AVX floating-point vector extract offset", "vector extract offset", `MO_VF_Extract`, `unpackDoubleX4` and `DoubleX4`: no report; #22296, closed, reports a Cmm Lint failure of `unpackInt32X4#`, and #24222, closed, that 256-bit floating-point primops required `-mavx2`; the body names !16836. The body uses no placeholder.

## Summary

On x86-64, extracting lane 2 of a `DoubleX4#` stops the compile with the panic "Unsupported AVX floating-point vector extract offset", shown at `-O0` and `-O1` under `-mavx2` and `-mavx512f` and at `-O1` under `-mavx`. Extracting lane 1 panics alike at `-O0` under `-mavx2` and `-mavx512f`, and compiles at `-O1` under each of the three flags.

**Where.** The case for `MO_VF_Extract` of `getRegister'` in `GHC.CmmToAsm.X86.CodeGen` ([lines 1505--1508][u41a]) sends 64-bit lanes of a vector of any length to `vector_float_extract` ([lines 1944--1970][u41b]), local to `getRegister'`. Its clause for 64-bit lanes ([lines 1959--1968][u41c]) ignores the length, has code for the offsets 0 and 1, and panics on any other.

**What goes wrong.** An `MO_VF_Extract` of 64-bit lanes goes to `vector_float_extract` whatever the vector's length. Its clause for 64-bit lanes has code for lane 0, a `MOV` of the low lane, and lane 1, a `MOVHLPS`, both of the low 128 bits, which is all a `DoubleX2#` has. Any other lane, which only a `DoubleX4#` or a `DoubleX8#` has, reaches the `pprPanic`. At `-O0` an unpack extracts every lane, lane 2 included, so it panics whichever lane is used unless, as under `-mavx`, the sorry "256-bit wide vectors require -mavx2" of `movInstr` comes first, while at `-O1` only the lane used is extracted. !16836, an open draft, as read in its files, would cure this bug, extracting a lane of a 256-bit vector from its half and stopping a 512-bit one with a sorry.

## Steps to reproduce

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module V5 where
import GHC.Exts
f = unpackDoubleX4#
```

```
ghc -c -fforce-recomp -O0 -mavx2 V5.hs
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	Unsupported AVX floating-point vector extract offset
  CmmInt 2 W32
```

At `-O1` the same panic comes on `CmmInt 3 W32`, as it does under `-mavx512f`, which at `-O0` gives `CmmInt 2 W32`, and under `-mavx` at `-O1`. With `f :: DoubleX4# -> Double#` and `f v = case unpackDoubleX4# v of (# _, a, _, _ #) -> a`, for lane 1, the same panic comes at `-O0` under `-mavx2` and `-mavx512f`. `f = unpackDoubleX8#` under `-mavx512f` panics the same way on `CmmInt 2 W32` at `-O0` and on `CmmInt 5 W32` at `-O1`, and under an i386 target description `f = unpackDoubleX4#`, importing `GHC.Prim` alone, panics under `-mavx2` on `CmmInt 2 W32` at `-O0` and on `CmmInt 3 W32` at `-O1`. `f = unpackDoubleX2#` compiles.

## Expected behavior

Extracting any lane of a `DoubleX4#` compiles under `-mavx2` and `-mavx512f`, so that `ghc -c -fforce-recomp -O0 -mavx2 V5.hs` exits 0, as it does for `f = unpackDoubleX2#`.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386. For i386, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. The body also rests on runs of the released compilers it names, for x86-64.
* **Affected.** i386 and x86-64, for `DoubleX4#` under `-mavx2` or `-mavx512f`, and under `-mavx` at `-O1`, and for `DoubleX8#` under `-mavx512f`, since 9.12.1 as read in that release's code, shown on x86-64 and i386 and, for `DoubleX4#` under `-mavx2` at `-O0`, by 9.12.4 and 9.14.1.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for i386, the target description above

[u41a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1505-1508
[u41b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1944-1970
[u41c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1959-1968

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
