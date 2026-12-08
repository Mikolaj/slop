# GHC issue: Cmm sinking inlines caller-saved and vector STG registers into the arguments of an unsafe `never returns` foreign call, and the x86-64 NCG then passes wrong arguments

Filed as GHC [#28288](https://gitlab.haskell.org/ghc/ghc/-/work_items/28288) on 2026-12-08. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph with a reproducer and, from "## Summary" down, follows the tracker's bug template. Title as drafted, its length and the labels left to him: **Cmm sinking inlines caller-saved and vector STG registers into the arguments of an unsafe `never returns` foreign call, and the x86-64 NCG then passes wrong arguments**. The body rests on runs on x86-64 Linux of a compiler of master 56abdcf4b1's code, of a stage-1 compiler of that code with the fix the body gives, and of the releases 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1, on runs of master's compiler with `-B` pointing at a libdir whose target description names s390x, AArch64 or RISC-V 64, and on a reading of master's code, of 9.6.7's, 9.8.4's and 9.10.3's and of the history; a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-06, issues and merge requests, all states, for `okToInline` (which finds #28269 and !17110, so the search works), "never returns", `CmmNeverReturns`, `foreignTargetRegs`, "caller-saved registers", "mentions caller-saved", "Register parameter passing", "cmm sink foreign call" and `callerSaves`: no report; the descriptions and notes of #28269, #28222 and #28221 do not mention a never-returning call's arguments, #28269 restating only that a call that returns defines the caller-saved registers, and #28221 is another defect of `callerSaves`. The body uses no placeholder.

On x86-64 Linux, with GHC 9.12.4 or later, save the three files below in one directory, build with `ghc -O Main.hs T.cmm ext1.c` and run `./Main`:

`T.cmm`:

```
#include "Cmm.h"
c_direct () { foreign "C" ext1(R3, R4) never returns; }
```

`ext1.c`:

```c
#include <stdio.h>
#include <stdlib.h>
void ext1(long a, long b) { printf("%ld %ld\n", a, b); exit(0); }
```

`Main.hs`:

```haskell
{-# LANGUAGE GHCForeignImportPrim, UnliftedFFITypes, MagicHash #-}
import GHC.Exts
foreign import prim "c_direct" cDirect :: Int# -> Int# -> Int# -> Int# -> Int#
main :: IO ()
main = print (I# (cDirect 1# 2# 3# 4#))
```

The program prints `3 3`, but `R3` holds 3 and `R4` holds 4, so `ext1(R3, R4)` should print `3 4`, as it does with `-O0`.

<details>

## Summary

With `-fcmm-sink`, which `-O` implies, Cmm sinking inlines a global register that `callerSaves` names into an argument of an unsafe foreign call marked `never returns`, against the invariant of `CmmUnsafeForeignCall`, and likewise a vector register, which `callerSaves` names on no target. `-dcmm-lint` rejects the result in the first case only, and the x86-64 NCG can compile either to argument moves that overwrite a register before reading it: `foreign "C" ext1(R3, R4) never returns;` passes `R3` twice. Only Cmm written by a user reaches it, as read in the code: neither the Cmm that `GHC.StgToCmm` generates for a Haskell program nor any Cmm in GHC's source tree passes such a register to a `never returns` call.

**Where.** `CmmUnsafeForeignCall` states the invariant "the arguments and the ForeignTarget must not mention any registers for which GHC.Platform.callerSaves is True" ([`GHC.Cmm.Node`, lines 87--89][s1]). `okToInline` in `GHC.Cmm.Sink` ([lines 634--643][s2]) refuses an expression for such a call only where `globalRegistersConflict` ([lines 751--755][s3]) finds in the expression a global register overlapping one that the call defines, and what the call defines comes from `foreignTargetRegs` ([`GHC.Cmm.Node`, lines 594--595][s4]), which gives `[]` for `CmmNeverReturns` and the caller-saved active registers otherwise. So for a never-returning call nothing is refused. On a target with caller-saved STG registers, `emitForeignCall`, which the Cmm parser calls for every foreign call, assigns each argument of an unsafe call to a temporary and relies on sinking to clean it up ([`maybe_assign_temp`][s5], [Note [Saving foreign call target to local]][s6]); for a returning call sinking keeps the temporary where it holds a caller-saved register, for a never-returning one it inlines the register. Writing `W_ z; W_ y; z = R3; y = R4; foreign "C" ext1(z, y) never returns;` sinks to the same call `ext1(R3, R4)` and compiles to the same instructions as the reproducer.

**What goes wrong.** On x86-64 `loadArgsSysV` ([lines 5143--5188][s7]) moves each argument into its argument register in turn, through `loadArgIntoReg` ([lines 5282--5290][s8]), where every argument is a register of 32 bits or more, a register plus a constant or a literal (otherwise `evalArgs` first evaluates them all into temporaries, and the reproducer's call with a third argument `I64[Sp - 8]` is compiled correctly). `R3` is `%rsi` and `R4` is `%rdi`, so `ext1(R3, R4)` becomes `movq %rsi,%rdi; movq %rdi,%rsi`, and the second move reads the `%rdi` that the first has overwritten with `R3`. Floating-point registers go the same way: with `c_dbl () { foreign "C" ext3(D3, D2, D1) never returns; }`, called through `foreign import prim "c_dbl" cDbl :: Double# -> Double# -> Double# -> Int#` as `cDbl 1.0## 2.0## 3.0##`, and a C function `ext3` that prints its three `double` arguments, the NCG at `-O` emits `movsd %xmm3,%xmm0; movsd %xmm2,%xmm1; movsd %xmm1,%xmm2` and the program prints `3 2 2` (`3 2 1` at `-O0`). The same call without `never returns` keeps its arguments in local registers and is compiled correctly; at `-O0`, where sinking does not run, both calls are correct. Sinking inlines vector registers as well, though `callerSaves` names none, and `-dcmm-lint` then accepts the result: a program that calls `c_y () { foreign "C" exty(XMM2, XMM3, XMM1) never returns; }` with `FloatX4#` broadcasts of 1, 2 and 3, `exty` printing the first lane of each argument, prints `2 3 3` at `-O` (`2 3 1` at `-O0`), and likewise `YMM1`--`YMM3` with `DoubleX4#` at `-mavx2`. With `-fllvm` the program of the reproducer prints `3 4`: LLVM compiles the call, sunk to `ext1(R3, R4)` as before, to a swap through `%rax`.

`okToInline` has refused only registers overlapping those that the call defines since ad15c2b4bd (2013), which replaced a test of `callerSaves`; `foreignTargetRegs` had its `CmmNeverReturns` case from 6a68507011 (2012). The compilers of 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 all sink the reproducer's call to `ext1(R3, R4)`. At `-O` the NCG of 9.6.7, 9.8.4 and 9.10.3 swaps the two registers through `%rax` (`movq %rsi,%rax; movq %rdi,%rsi; movq %rax,%rdi`), and the reproducer prints `3 4`, because, as read in the code, their NCG put each argument that `isOperand` rejects in a temporary unless it was the last such argument (#11792, #12614), code that d5f8778a40 moved into `loadArgIntoReg` and 8fd12429e6 removed, both first in 9.12.1; the NCG of 9.12.4, 9.14.1 and master emits the two moves in turn, and the reproducer prints `3 3`, so under the System V convention the wrong moves are a regression of 9.12's NCG; the Windows convention's `load_args_win` of 9.6.7 to 9.10.3 loaded the arguments into their registers in turn, as read in the code.

**Who reaches it**, as read in the code. The never-returning calls that `GHC.StgToCmm` emits take no argument (the three calls of `emitCCallNeverReturns` in `GHC.StgToCmm.Prim`, [the first][s9]) or a string literal ([`emitBarf`][s10]), and a Haskell `foreign import` call is `CmmMayReturn` ([`GHC.StgToCmm.Foreign`, line 95][s11]). Each `never returns` call in the Cmm of `rts/` and of `utils/genapply`, including the one in the `ASSERT` macro, passes literals, `R1`, or a procedure's first parameter, which arrives in `R1`; `callerSaves` names `R1` on no target. No other `.cmm` file of the source tree has a `never returns` call.

One fix: `okToInline` refuses, for every unsafe foreign call, an expression that mentions a register overlapping one that a returning call defines, rather than one that the call defines. A stage-1 compiler of master 56abdcf4b1 with this change, run with the libraries of an unpatched build of that commit, compiles the reproducer at `-O` to a program that prints `3 4` and, with `-dcmm-lint` added, `T.cmm` without a lint error, and compiles the floating-point and `XMM` programs above at `-O` to programs that print `3 2 1` and `2 3 1`; the `YMM` variant and the testsuite were not run. A test of `callerSaves` alone would, as read in the code, let `XMM1`--`XMM6` through, which `callerSaves` does not name (#28221) and which `okToInline` refuses today for a returning call on x86-64 through their overlap with `D1`--`D6` (`D1`--`D5` on a GHC that runs on Windows).

## Steps to reproduce

`T.cmm`:

```
#include "Cmm.h"
c_direct () { foreign "C" ext1(R3, R4) never returns; }
```

`ext1.c`:

```c
#include <stdio.h>
#include <stdlib.h>
void ext1(long a, long b) { printf("%ld %ld\n", a, b); exit(0); }
```

`Main.hs`:

```haskell
{-# LANGUAGE GHCForeignImportPrim, UnliftedFFITypes, MagicHash #-}
import GHC.Exts
foreign import prim "c_direct" cDirect :: Int# -> Int# -> Int# -> Int# -> Int#
main :: IO ()
main = print (I# (cDirect 1# 2# 3# 4#))
```

On x86-64 Linux, in a directory holding only these files:

```
ghc -O Main.hs T.cmm ext1.c
./Main
```

prints `3 3`; with `-O0` in place of `-O`, or with `-fno-cmm-sink` added to `-O`, it prints `3 4`. `ghc -O -S T.cmm` writes `T.s`, which contains this procedure:

```
c_direct:
.Lc4:
	subq $8,%rsp
	movq %rsi,%rdi
	movq %rdi,%rsi
	xorl %eax,%eax
	call ext1
	addq $8,%rsp
	jmp .Lc4
```

and `ghc -O -dcmm-lint -c T.cmm` exits with status 1 after printing:

```
Cmm lint error:
  in basic block c4
    foreign call argument mentions caller-saved registers: [R3]
    R3
Program was:
  {offset
    c4: // global
        //tick src<T.cmm:2:13-55>
        call "ccall" arg hints:  [,]  result hints:  [] never returns ext1(R3, R4);
        goto c4;
  }

Compilation had errors
```

`ghc -O0 -dcmm-lint -c T.cmm` passes.

## Expected behavior

The program prints `3 4` at `-O` too: sinking keeps an argument of a never-returning call in a local register where it is a caller-saved register, as it does for a returning call, and `-dcmm-lint` passes.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; for s390x, AArch64 and RISC-V 64 the same build was run with `-S` and with `-B` pointing at a libdir whose target description names the target.
* **Affected.** x86-64, the only NCG target whose `callerSaves` names STG registers, as read in the [register maps][s12]: `R3`--`R6`, `F1`--`F6` and `D1`--`D6`, each held in a C argument register of the System V convention, as are `XMM1`--`XMM6` and `YMM1`--`YMM6`, which `callerSaves` does not name. Shown on Linux. For a GHC that runs on and compiles for Windows, read in the code (`MachRegs/x86.h` tests `mingw32_HOST_OS`): `callerSaves` names `R5`, `R6`, `F1`--`F5` and `D1`--`D5`, of which `R5`, `R6`, `F1`--`F3` and `D1`--`D3` are held in C argument registers (`r8`, `r9`, `xmm1`--`xmm3`), and `loadArgsWin` loads the arguments in turn too. On s390x `callerSaves` names `R5`--`R8`, `F5`, `F6`, `D5` and `D6`, and `-dcmm-lint` rejects the sunk call there too (`ext1(R5, R6)`), but s390x has no NCG, and the LLVM backend compiled the x86-64 case correctly; the s390x code was not run. On AArch64, RISC-V 64, LoongArch 64, PowerPC, i386, 32-bit ARM and wasm32 `callerSaves` names no STG register, as read in the register maps and in `callerSaves`, which has no clause for the `CALLER_SAVES_XMM1` and `CALLER_SAVES_XMM2` of AArch64's map; the reproducer passes `-dcmm-lint` through the AArch64 and RISC-V 64 libdirs.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[s1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Node.hs#L87-89
[s2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Sink.hs#L634-643
[s3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Sink.hs#L751-755
[s4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Node.hs#L594-595
[s5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Foreign.hs#L333-343
[s6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Foreign.hs#L267-280
[s7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L5143-5188
[s8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L5282-5290
[s9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Prim.hs#L3622-3624
[s10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Utils.hs#L186-191
[s11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Foreign.hs#L95
[s12]: https://gitlab.haskell.org/ghc/ghc/-/tree/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
