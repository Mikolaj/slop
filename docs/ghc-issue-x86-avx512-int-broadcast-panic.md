# GHC issue: i386 and x86-64: every 512-bit integer broadcast panics in `getRegister'` under `-mavx512f`

Filed as GHC [#28212](https://gitlab.haskell.org/ghc/ghc/-/work_items/28212) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **i386 and x86-64: every 512-bit integer broadcast panics in `getRegister'` under `-mavx512f`**. The body rests on a reading of master 56bb91d95f's code, on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, and on runs of the released compilers 9.12.4 and 9.14.1 for x86-64. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for "Unsupported integer vector broadcast", `vector_int_broadcast_avx2`, `broadcastInt8X64`, `Int8X64`, "avx512f broadcast", "512-bit broadcast", "integer vector broadcast", "vector broadcast" and `avx512`: no report; #27767 reports a miscompiled 256-bit `fmaddDoubleX4#` and #25030 tracks the NCG's SIMD support; the body names !16836. The body uses no placeholder; it names #28211, the issue filed from `ghc-issue-x86-avx2-int-broadcast-ymm-movd.md`.

## Summary

On x86-64 under `-mavx512f`, a broadcast to an `Int8X64#` stops the compile with the panic "Unsupported integer vector broadcast operation for: ", shown at `-O0` and `-O1`. Under `-mavx2` the same module stops instead with the sorry "512-bit wide integer SIMD vector instructions require at least -mavx512f.".

**Where.** The case for `MO_V_Broadcast` of `getRegister'` in `GHC.CmmToAsm.X86.CodeGen` ([lines 1076--1084][u39a]) goes under `-mavx2` to `vector_int_broadcast_avx2` ([lines 1361--1378][u39b]) for vectors of 128 and 256 bits alone ([line 1077][u39c]). Its other alternatives match the 128-bit shapes, and it ends in a catch-all `pprPanic` ([lines 1083--1084][u39d]).

**What goes wrong.** Under `-mavx512f` the flag for AVX2 holds too, but the alternative for `vector_int_broadcast_avx2` admits vectors of 128 and 256 bits alone. The remaining alternatives match only the 128-bit shapes, so any 512-bit `MO_V_Broadcast` falls to the catch-all `pprPanic`, and nothing else implements a 512-bit integer broadcast, `vector_int_broadcast_avx2` emitting a 256-bit one wrongly by #28211's bug. Under `-mavx2` an earlier check of vector support rejects the 512-bit type first, so the panic needs `-mavx512f`. !16836, an open draft, as read in its files, would turn the panic into a sorry, its NCG compiling no vector operation wider than 256 bits.

## Steps to reproduce

```haskell
{-# LANGUAGE MagicHash #-}
module G1 where
import GHC.Exts
f = broadcastInt8X64#
```

```
ghc -c -fforce-recomp -O0 -mavx512f G1.hs
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	Unsupported integer vector broadcast operation for: 
  _B0::I8
```

At `-O1 -mavx512f` the same panic comes on `%MO_XX_Conv_W64_W8(R2)`. The seven other 512-bit integer broadcasts, `broadcastInt16X32#` to `broadcastWord64X8#`, panic the same way, and all eight do, importing `GHC.Prim` alone, under an i386 target description at `-O0 -mavx512f`.

## Expected behavior

The compile of `G1.hs` under `-mavx512f` does not panic: it compiles the broadcast or stops with a sorry, as it stops under `-mavx2` and as 9.12.4's compiler stops at `-O0 -mavx512f`.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386. For i386, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. The body also rests on runs of the released compilers it names, for x86-64.
* **Affected.** i386 and x86-64 under `-mavx512f`, since 9.14.1, whose compiler panics alike at `-O0` where 9.12.4's stops with a sorry, shown for every 512-bit integer broadcast at `-O0` and for `Int8X64#` at `-O1` too, on x86-64 and i386.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for i386, the target description above

[u39a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1076-1084
[u39b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1361-1378
[u39c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1077
[u39d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1083-1084

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
