# GHC issue: NCG: `CodeGen.Platform.h` tests the compiler's host OS where the target's is meant (x86-64's caller-saved registers, AArch64's x18)

Filed as GHC [#28290](https://gitlab.haskell.org/ghc/ghc/-/work_items/28290) on 2026-12-08. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph with a reproducer and, from "## Summary" down, follows the tracker's bug template. Title as drafted, its length and the labels left to him: **NCG: `CodeGen.Platform.h` tests the compiler's host OS where the target's is meant (x86-64's caller-saved registers, AArch64's x18)**. The body rests on runs on x86-64 Linux of a compiler of master 56abdcf4b1's code, with `-B` pointing at copies of its `lib` directory whose target description names another OS or architecture, and on a reading of master's code and of release tags; no compiler hosted on macOS or Windows was available, and a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-06, issues and merge requests, all states, for `x18` (which finds #28222, #28221 and #23983, so the search works), `darwin_HOST_OS`, `mingw32_HOST_OS`, `_HOST_OS`, `CodeGen.Platform.h`, "freeReg 18", `x18Check`, `callerSaves`, `MachRegs.h`, `MachRegs/x86.h`, "x18 cross", "x18 Windows", "_HOST_OS cross" and "host OS target OS": no report; the descriptions of #28222, #28221 and #23983 mention `x18` or `callerSaves` but no host macro, and #26449 is another host-versus-target fault, in `GHC.Platform.Host` for a cross stage1. The body uses no placeholder.

Preprocess `GHC.Platform.AArch64` and `GHC.Platform.X86_64` in a checkout of master by `ghc -B$os -E -cpp -Icompiler -Irts/include/stg compiler/GHC/Platform/AArch64.hs -o A-$os.hspp -v3` and likewise `X86_64.hs` into `X-$os.hspp`, with `$os` each of `lin`, `dar` and `win`, copies of the `lib` directory of master's compiler that have a `targets/default.target` naming `ArchX86_64` with `OSLinux`, `OSDarwin` and `OSMinGW32`, and `grep` the `-D<os>_HOST_OS` that `-v3` shows, the `freeReg 18 = False` lines of `A-$os.hspp` and the `callerSaves` equations for `R3`, `R4`, `F6` and `D6` in `X-$os.hspp`, as this loop does:

```
for os in lin dar win; do
  ghc -B$os -E -cpp -Icompiler -Irts/include/stg compiler/GHC/Platform/AArch64.hs -o A-$os.hspp -v3 2> A-$os.err
  ghc -B$os -E -cpp -Icompiler -Irts/include/stg compiler/GHC/Platform/X86_64.hs -o X-$os.hspp
  echo "$os: $(grep -o -- '-D[a-z0-9]*_HOST_OS' A-$os.err | sort -u) $(grep -c '^freeReg 18 = False' A-$os.hspp) $(grep -c '^callerSaves (\(VanillaReg [34]\|FloatReg 6\|DoubleReg 6\))' X-$os.hspp)"
done
```

For `dar` and `win` the loop prints `1` for `freeReg 18 = False`, and for `win` it prints `0` for the four `callerSaves` equations: what GHC's preprocessor makes of the register modules depends on the OS that the compiling GHC targets, which for the compiler's own build is the OS the compiler runs on, where it should depend on the OS the compiler compiles for.

<details>

## Summary

`compiler/CodeGen.Platform.h`, which the modules `GHC.Platform.<arch>` include, fixes per target architecture which registers the native code generator (NCG) may allocate and which STG registers an unsafe C call clobbers. Its tests of the operating system that decide which register is free or clobbered, in the header and in the `MachRegs/x86.h` it includes, name the OS by `<os>_HOST_OS`, which in the compiler's own build names the OS the compiler runs on, not the target's. As read in the code, so:

* a compiler that runs on macOS or Windows never allocates `x18` for an AArch64 target whose OS is neither Darwin nor Windows, such as Linux (one register lost, no wrong code);
* a compiler that runs on Windows takes `R3`, `R4`, `F6` and `D6` (`%rsi` and `%rdi` for the first two, `%xmm6` for the others) as preserved across an unsafe C call for an x86-64 target whose OS is not Windows, where the C ABI clobbers them, so that Cmm sinking may move a read of one of them past such a call (wrong code); a compiler that runs elsewhere takes them as clobbered for an x86-64 Windows target, where they are preserved (no wrong code).

No compiler hosted on macOS or Windows was available: the consequences rest on reading. The runs below, with a compiler hosted on x86-64 Linux, show what GHC's preprocessor makes of the two modules when the compiling GHC targets Linux, Darwin or Windows (step 1), and the code this compiler gives for AArch64 Linux and Darwin targets and x86-64 Linux and Windows targets (steps 2 to 4).

**Where.** `GHC.Platform.AArch64` defines `MACHREGS_aarch64` and includes the header ([lines 7--9][b1]). The header's `freeReg 18 = False` sits under `#if defined(darwin_HOST_OS) || defined(ios_HOST_OS) || defined(mingw32_HOST_OS)`, below Note [Aarch64 Register x18 at Darwin and Windows] ([lines 1035--1045][b2]). GHC's preprocessor defines `<os>_HOST_OS` for the OS of the compiling GHC's *target* (`GHC.SysTools.Cpp`, [lines 139--149][b3]: "remember, in code we *compile*, the HOST is the same our TARGET"), and, as read in hadrian's settings, hadrian adds no OS macro for the `ghc` library. Each stage of the compiler is compiled by the GHC of the stage before, whose target is the platform the new compiler runs on, so in `GHC.Platform.AArch64` the macro names the compiler's host. `freeReg` in `GHC.Platform.Regs` ([lines 106--126][b4]) adds `x18Check` ([!13856][m1]), which refuses 18, for the targets `OSDarwin` and `OSMinGW32`, with the comment that the header's line "does not work for cross-compile" from a host outside its list; for every other target it returns `AArch64.freeReg`, which on a macOS or Windows host already refuses 18. `allocatableRegs` in `GHC.CmmToAsm.AArch64.Regs` ([lines 27--30][b5]) filters by that `freeReg`.

The header includes `MachRegs.h`, and through it, for x86-64, `MachRegs/x86.h`, which defines `CALLER_SAVES_R3`, `CALLER_SAVES_R4`, `CALLER_SAVES_F6` and `CALLER_SAVES_D6` only `#if !defined(mingw32_HOST_OS)` ([lines 156--179][b6]). The header's `callerSaves` gives `True` for a register only where its macro is defined ([lines 485--579][b7]), and `GHC.Platform.Regs.callerSaves` returns `X86_64.callerSaves` for every registerised x86-64 target, with no test of the OS ([lines 25--31][b8]). The NCG takes its own set by target: `callClobberedRegs` in `GHC.CmmToAsm.X86.Regs` ([lines 353--367][b9]) lists `rsi`, `rdi` and every xmm register as clobbered outside Windows.

**What goes wrong.** For AArch64: this compiler, for the Darwin target, has the free registers that, as read, a macOS- or Windows-hosted compiler has for an AArch64 Linux target (18 refused, the rest as `AArch64.freeReg`), and the first integer registers it allocates are `x17` and `x15` in place of the `x18` and `x17` it allocates for the Linux target (step 2).

For x86-64: an unsafe foreign call that returns defines the active STG registers for which `callerSaves` holds (`foldRegsDefd` in `GHC.Cmm.Node`, [lines 577--595][b10]), and sinking may commute an assignment of a register's value past a node that does not define that register (`conflicts` in `GHC.Cmm.Sink`, [lines 694--701][b11]). For `f` of step 3 at `-O`, the Cmm after sinking copies `R4` and `R3` into locals before the call to `g` and adds them after it, and the NCG keeps the copies in `%rbx` and `%r14`. As read in the code, on a Windows host `callerSaves` holds for neither register, so the call defines neither and the two assignments commute past it, as they do for AArch64, where `callerSaves` holds for no register (step 4); the sum then reads `%rsi` and `%rdi` after a System V call that may clobber them, as the x86-64 NCG's code for that shape of Cmm does (step 4), and `%rdi`, which is `R4`, is overwritten before the call whatever `g` does, the first System V integer argument being loaded into it, as step 4's `movq %rbx,%rdi` before `call g` shows. For an x86-64 Windows target this compiler keeps the copies in the Cmm, and the NCG, whose `callClobberedRegs` leaves `rsi` and `rdi` out for Windows, keeps them in `%rsi` and `%rdi` across the call (step 3): nothing is lost in this case beyond sinking forgone.

`freeReg 18 = False` and the `#if` around it can go, `x18Check` covering the Darwin and Windows targets; `GHC.Platform.Regs.callerSaves` for x86-64 needs a test of `platformOS`, as its `freeReg` has for AArch64.

## Steps to reproduce

1. In a checkout of master, with `lin`, `dar` and `win` copies of the `lib` directory of master's compiler that have a `targets/default.target` naming `ArchX86_64` with `OSLinux`, `OSDarwin` and `OSMinGW32` respectively, standing in for the boot compiler of a build on each host:

```
for os in lin dar win; do
  ghc -B$os -E -cpp -Icompiler -Irts/include/stg compiler/GHC/Platform/AArch64.hs -o A-$os.hspp -v3 2> A-$os.err
  ghc -B$os -E -cpp -Icompiler -Irts/include/stg compiler/GHC/Platform/X86_64.hs -o X-$os.hspp
  echo "$os: $(grep -o -- '-D[a-z0-9]*_HOST_OS' A-$os.err | sort -u) $(grep -c '^freeReg 18 = False' A-$os.hspp) $(grep -c '^callerSaves (\(VanillaReg [34]\|FloatReg 6\|DoubleReg 6\))' X-$os.hspp)"
done
```

```
lin: -Dlinux_HOST_OS 0 4
dar: -Ddarwin_HOST_OS 1 4
win: -Dmingw32_HOST_OS 1 0
```

2. `A.hs`:

```haskell
{-# LANGUAGE MagicHash #-}
module A where
import GHC.Exts
f :: Int# -> Int# -> Int#
f x y = let a = x *# y
            b = x +# y
        in a *# b +# a
```

`ghc -O -S A.hs` with a compiler for aarch64-linux-gnu that runs on Linux gives in `A_f_info`:

```
	mul x18, x23, x24
	add x17, x23, x24
	mul x17, x18, x17
	add x22, x17, x18
	ldr x18, [ x20 ]
	br x18
```

and with a compiler for aarch64-apple-darwin that runs on x86-64 Linux:

```
	mul x17, x23, x24
	add x15, x23, x24
	mul x15, x17, x15
	add x22, x15, x17
	ldr x17, [ x20 ]
	br x17
```

3. `F.hs`:

```haskell
{-# LANGUAGE MagicHash, UnliftedFFITypes #-}
module F where
import GHC.Exts
foreign import ccall unsafe "g" g :: Int# -> Int#
f :: Int# -> Int# -> Int# -> Int#
f a b c = g a +# b +# c
```

`LC_ALL=C ghc -O -S -ddump-cmm-sink -dsuppress-all F.hs` for x86_64-linux-gnu gives in the dump of `f_entry`, the local names being those of this build:

```
      _tws::I64 = R4;
      _twr::I64 = R3;
      (_tww::I64) = call "ccall" arg hints:  [`signed']  result hints:  [`signed'] g(R2);
      R1 = _tww::I64 + (_twr::I64 + _tws::I64);
```

and in `F_f_info`:

```
	movq %rdi,%rax
	movq %r14,%rdi
	movq %rax,%rbx
	xorl %eax,%eax
	movq %rsi,%r14
	call g
	addq $8,%rsp
	addq %rbx,%r14
```

For x86_64-w64-mingw32 (from an x86-64 Linux host) the dump has the same four lines, and `F_f_info` has:

```
	movq %r14,%rcx
	subq $32,%rsp
	xorl %eax,%eax
	call g
	addq $40,%rsp
	addq %rdi,%rsi
```

4. The same command for aarch64-linux-gnu, whose `callerSaves` holds for no register, gives in the dump of `f_entry`:

```
      (_tww::I64) = call "ccall" arg hints:  [`signed']  result hints:  [`signed'] g(R2);
      R1 = _tww::I64 + (R3 + R4);
```

and `H.cmm`:

```
h (bits64 a)
{
  bits64 r;
  (r) = foreign "C" g(a);
  return (r + (R3 + R4));
}
```

`ghc -O -S H.cmm` for x86_64-linux-gnu gives in `h`, where `R3` is `%rsi` and `R4` is `%rdi`, a read of both after the call:

```
	subq $8,%rsp
	movq %rbx,%rdi
	xorl %eax,%eax
	call g
	addq $8,%rsp
	addq %rdi,%rsi
```

## Expected behavior

The registers depend on the target and not on the OS the compiler runs on: the NCG allocates `x18` for the same AArch64 targets whatever the host, and for every x86-64 target but Windows `callerSaves` holds for `R3`, `R4`, `F6` and `D6`, as `callClobberedRegs` has it.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; the other targets by the same build run with `-B` pointing at a copy of its `lib` directory whose target description names the target (for `-S`, a directory named `lib`).
* **Affected**, as read in the tags (no release was run): compilers that run on macOS (since 9.2.5, 9.4.2 and 9.6.1) or on Windows (since 9.14.1), for AArch64 targets other than Darwin and Windows; compilers that run on Windows, for x86-64 targets other than Windows, and, harmlessly, compilers that run elsewhere, for x86-64 Windows targets, the tests of `x86.h` (of `MachRegs.h` before 9.10.1) being in the tags of 9.2.1, 9.8.1 and 9.14.1 and dating from 2012 (5784df0ff9 for `R3` and `R4`, e2f6bbd3a2 for `F6` and `D6`).

Optional:

* Operating System: Linux
* System Architecture: x86_64

[b1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Platform/AArch64.hs#L7-9
[b2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/CodeGen.Platform.h#L1035-1045
[b3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/SysTools/Cpp.hs#L139-149
[b4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Platform/Regs.hs#L106-126
[b5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/AArch64/Regs.hs#L27-30
[b6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/x86.h#L156-179
[b7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/CodeGen.Platform.h#L485-579
[b8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Platform/Regs.hs#L25-31
[b9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Regs.hs#L353-367
[b10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Node.hs#L577-595
[b11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Sink.hs#L694-701
[m1]: https://gitlab.haskell.org/ghc/ghc/-/merge_requests/13856

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
