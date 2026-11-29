# GHC issue: AArch64 and i386, and x86-64 under `-fcmm-thread-sanitizer`: `callerSaves` names no vector STG register, so a vector is read from its register after a C call that may clobber it

Filed as GHC [#28221](https://gitlab.haskell.org/ghc/ghc/-/work_items/28221) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **AArch64 and i386, and x86-64 under `-fcmm-thread-sanitizer`: `callerSaves` names no vector STG register, so a vector is read from its register after a C call that may clobber it**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for AArch64 and i386, and of an x86-64 program they built with a stand-in for libtsan; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `callerSaves`, `activeCallerSavesRegs`, `saveRestoreCallerRegs`, `XmmReg`, "fcmm-thread-sanitizer", "thread sanitizer vector", "caller-saved vector" and "vector register C call": no report; #27306, closed, reports floating-point registers missing from the RISC-V NCG's `callerSavedRegisters`, #25169, closed, vector registers saved and restored at 64 bits alone, and #27745 asks that i386 pass no arguments in XMM registers. The body uses no placeholder.

## Summary

A Haskell function that adds its `DoubleX2#` argument to a broadcast of `sinDouble#`'s result compiles at `-O1` and `-O2` to code that reads the argument's register after the call to `sin` without having saved it, `v4` under an AArch64 target description, which AAPCS64 lets the callee change, and `xmm0` under an i386 one. On x86-64 under `-fcmm-thread-sanitizer`, a program whose function returns a `DoubleX2#`, linked with a stand-in for libtsan that changes `xmm1`, as the SysV ABI lets a callee, prints `NaN` where `2.0` is meant at `-O0` and `-O1`, and `2.0` without the flag. With the flag, `v4` is likewise neither saved nor restored around a call to `__tsan_read8` under AArch64 at `-O0`, and `xmm0` around one to `__tsan_read4` under i386 at `-O0` and `-O1`.

**Where.** `callerSaves` in `compiler/CodeGen.Platform.h` ([lines 485--579][u53a]) has clauses for `BaseReg`, the vanilla, float, double and long registers and the other STG registers, each under `#if defined(CALLER_SAVES_...)`, but none for `XmmReg`, `YmmReg` or `ZmmReg`, which fall to `callerSaves _ = False` ([line 579][u53b]). Its users include `activeCallerSavesRegs` in `GHC.Cmm.Node` ([lines 592--595][u53c]) and `saveRestoreCallerRegs` in `GHC.Cmm.ThreadSanitizer` ([lines 159--160][u53d]).

**What goes wrong.** `callerSaves` returns `False` for every vector STG register, so `activeCallerSavesRegs` leaves them out of a foreign call's clobbers. As read in the code, Cmm sinking, the register sharing its machine register with none of the call's clobbers, then moves StgToCmm's copy of the vector argument past the call, so the use after the call reads the machine register that the C ABI lets the callee destroy, while on x86-64 `XMM1` shares `xmm1` with `F1` and `D1`, which `callerSaves` names, so that there the copy stays before the call. Likewise, around the calls that the thread sanitizer inserts, `saveRestoreCallerRegs` saves only the registers that `callerSaves` names. `cmmPipeline` runs `annotateTSAN` before stack layout and sinking, so the load of the return address is instrumented after the copy-out to `XMM1`. There `regs_to_save`, `filter (callerSaves platform) (activeStgRegs platform)`, holds `F1` and `D1`, which on x86-64 are `xmm1` too, so `xmm1` is saved and restored at 64 bits alone.

## Steps to reproduce

Under an AArch64 target description:

```haskell
{-# LANGUAGE MagicHash #-}
module G3 where
import GHC.Exts
g v d = plusDoubleX2# v (broadcastDoubleX2# (sinDouble# d))
```

```
ghc -S -O1 G3.hs -o G3-O1.s
```

In `G3_g_info`:

```
	bl sin
	ldp x29, x30, [sp], #16
	dup v31.2d, v0.d[0]
	fadd v4.2d, v4.2d, v31.2d
```

The same comes at `-O2`, and at `-O0` the code saves and restores the vector by `str q30` and `ldr q30`. Under an i386 target description, the same module with `NoImplicitPrelude` and `import GHC.Prim` in place of `GHC.Exts` has in `G3i_g_info` at `-O1` and `-O2`, after `call sin`, `shufpd $0,%xmm1,%xmm1`, `addpd %xmm1,%xmm0` and `jmp *(%ebp)`, `xmm0` never saved, and at `-O0` the code saves it by `movupd %xmm0,76(%esp)`.

On x86-64 under `-fcmm-thread-sanitizer`, `M.hs`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
import GHC.Exts
{-# NOINLINE h #-}
h v = plusDoubleX2# v v
main = case unpackDoubleX2# (h (broadcastDoubleX2# 1.0##)) of (# _, y #) -> print (D# y)
```

with `stub.c`, whose `__tsan_read8` and `__tsan_write8` change `xmm1`, as the SysV ABI lets a callee:

```c
/* xmm1 is caller-saved in the SysV x86-64 ABI: a callee may leave anything in it. */
#define CLOBBER __asm__ volatile ("pcmpeqd %%xmm1, %%xmm1" ::: "xmm1")
void __tsan_read8(void *p) { (void)p; CLOBBER; }
void __tsan_write8(void *p) { (void)p; CLOBBER; }
```

```
ghc -O1 -fcmm-thread-sanitizer M.hs stub.c; ./M
```

```
NaN
```

The program prints `NaN` where `2.0` is meant, and so at `-O0`, and without the flag it prints `2.0`. The stub stands for libtsan, which under an 8 GB limit of virtual memory stops at startup and was not run, and whose `__tsan_read8` fast path touches no vector register, so that with it the lane would be lost only on its slow paths, which is not shown. Under an AArch64 target description, `h v = plusDoubleX2# v v` with `NOINLINE`, compiled by `ghc -S -O0 -fcmm-thread-sanitizer`, has in `H_h_info` `mov v4.16b, v31.16b`, `bl __tsan_read8` and `br x18`, with `v4` neither saved nor restored. Under an i386 target description the same `h`, typed `DoubleX2# -> DoubleX2#` and importing `GHC.Prim` alone, has at `-O0` and `-O1` the sum in `xmm0`, then `call __tsan_read4` and `jmp *(%ebp)`, with `xmm0` neither saved nor restored.

## Expected behavior

The vector is saved before the call and restored after it, as the AArch64 code at `-O0` saves it by `str q30` and restores it by `ldr q30`, and `M` prints `2.0` under `-fcmm-thread-sanitizer`, as it does without the flag.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Other targets were compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386 or AArch64. For i386, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. A command shown for another target leaves out `-B<lib>`, which its run carried.
* **Affected.** AArch64 and i386, shown from Haskell at `-O1` and `-O2`, and under `-fcmm-thread-sanitizer` x86-64, shown at run time at `-O0` and `-O1` with a stand-in for libtsan, AArch64, shown in assembly at `-O0`, and i386, shown in assembly at `-O0` and `-O1`, in the releases whose NCG compiles vectors for the target, from 9.12.1 for i386 and x86-64 and in no final release for AArch64, whose vector NCG, `floatVecOp`, came with 2a218737d6 (2025-10-29), first in the pre-release 10.0.1-alpha1.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for the other targets, the target descriptions above

[u53a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/CodeGen.Platform.h#L485-579
[u53b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/CodeGen.Platform.h#L579
[u53c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Node.hs#L592-595
[u53d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/ThreadSanitizer.hs#L159-160

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
