# GHC issue: x86-64 Windows: `callClobberedRegs` leaves `xmm6` to `xmm15` out of a call's clobbers, so a 256-bit value kept in `ymm6` loses its upper half

Filed as GHC [#28219](https://gitlab.haskell.org/ghc/ghc/-/work_items/28219) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **x86-64 Windows: `callClobberedRegs` leaves `xmm6` to `xmm15` out of a call's clobbers, so a 256-bit value kept in `ymm6` loses its upper half**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for x86-64 Windows, the Windows assembly assembled with GNU as 2.42 and linked into a harness run on the x86-64 host, with C compiled by clang-18 and cc; nothing was run on Windows. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `callClobberedRegs`, `ymm6`, `xmm6`, "xmm6 windows", "windows ymm", "Windows AVX", "Win64 callee-saved" and "callee-saved xmm": no report; #21465 and #12736, closed, are about the saving of `xmm6` to `xmm15` across a Win64 call into Haskell, and #25169, closed, about vector registers saved at 64 bits around calls. The body uses no placeholder.

## Summary

On x86-64 Windows under `-mavx2`, a `DoubleX4#` live across a call of `sin` can be kept in `ymm6`, whose bits above 127 a Windows callee need not preserve, shown in assembly at `-O0`, `-O1`, `-O2` and `-O1 -fregs-graph` under an x86-64 Windows (mingw) target description, and likewise for a `FloatX8#` and, under `-mavx512f`, a `DoubleX8#` in `zmm6`. That assembly at `-O1`, run on x86-64 Linux with a Win64-ABI `sin` that clobbers `ymm6` and returns its argument, prints `1 2 0 0 5` where `1 2 3 4 5` is meant. Nothing was run on Windows, the callee being a stand-in built for Linux.

**Where.** The case for `OSMinGW32` of `callClobberedRegs` in `GHC.CmmToAsm.X86.Regs` ([lines 353--367][u50a]) lists `xmm0` to `xmm5` alone of the vector registers ([lines 357--362][u50b]). `clobbered` in `GHC.CmmToAsm.X86.Instr` ([lines 775--778][u50c]) writes each of the listed registers at its `fmtOfReg` ([line 781][u50d]), so that on Windows the clobbers of a call include none of `ymm6` to `ymm15`.

**What goes wrong.** On Win64 the registers `xmm6` to `xmm15` are callee-saved in their low 128 bits alone, the upper halves of `ymm6` to `ymm15` being volatile, as read in the Win64 ABI document that the comment in `callClobberedRegs` cites, and the upper parts of `zmm6` to `zmm15` too, as read in Microsoft's page on the x64 calling convention. `callClobberedRegs` lists only `xmm0` to `xmm5` for Windows, so the clobbers that `clobbered` gives the register allocator for a call leave out `xmm6` to `xmm15`, and a 256-bit value may live in `ymm6` across the call. A callee saving only `xmm6` then returns with the upper half changed.

## Steps to reproduce

Under an x86-64 Windows (mingw) target description:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module W where
import GHC.Exts
f :: DoubleX4# -> Double# -> (# DoubleX4#, Double# #)
f v d = (# v, sinDouble# d #)
```

```
ghc -S -O1 -mavx2 W7.hs -o W7-w.s
```

The output has:

```
	vmovupd %ymm1,%ymm6
	call sin
	addq $40,%rsp
	movsd %xmm0,%xmm2
	vmovupd %ymm6,%ymm1
```

The same moves to and from `ymm6` around the call come at `-O0`, `-O2` and `-O1 -fregs-graph`. For x86-64 Linux the same module has `vmovupd %ymm1,72(%rsp)` before the call and reloads the vector from the stack after it. A callee `void foo(void) { __asm__ volatile ("vpxor %%ymm6,%%ymm6,%%ymm6" ::: "xmm6"); }`, compiled by `clang-18 --target=x86_64-w64-windows-gnu -O2 -mavx2 -S foo.c`, saves `vmovaps %xmm6, (%rsp)` and restores `vmovaps (%rsp), %xmm6` alone. The assembly above, assembled by GNU as as ELF, was run on x86-64 Linux against `sinms.c`, a Win64-ABI `sin` that clobbers `ymm6` and returns its argument:

```c
/* a Win64-ABI sin for the harness: clobbers ymm6, returns x */
__attribute__((ms_abi)) double sin(double x) {
  __asm__ volatile ("vpxor %%ymm6,%%ymm6,%%ymm6" ::: "xmm6");
  return x;
}
```

`shim7.s` enters `W_f_info` with `v` loaded from an array into `ymm1` and `d` in `xmm2`, `Sp` at a frame returning to a continuation that stores `ymm1` back to the array and returns `xmm2`:

```
	.text
	.globl run
run:	pushq %rbx; pushq %rbp; pushq %r12; pushq %r13; pushq %r14; pushq %r15
	movq %rdi,saved_a(%rip); movq %rsp,saved_sp(%rip)
	vmovupd (%rdi),%ymm1; movsd %xmm0,%xmm2
	leaq stg_stack(%rip),%rbp
	jmp W_f_info
ret_k:	movq saved_sp(%rip),%rsp
	movq saved_a(%rip),%rdi
	vmovupd %ymm1,(%rdi); movsd %xmm2,%xmm0
	popq %r15; popq %r14; popq %r13; popq %r12; popq %rbp; popq %rbx
	vzeroupper
	ret
	.data
stg_stack: .quad ret_k
saved_a: .quad 0
saved_sp: .quad 0
	.section .note.GNU-stack,"",@progbits
```

The driver `drv7.c` calls it on the array `{1, 2, 3, 4}` and `d = 5` and prints the array and the result:

```c
#include <stdio.h>
double run(double *, double);
int main(void) {
  double a[4] = {1, 2, 3, 4};
  double r = run(a, 5);
  printf("%g %g %g %g %g\n", a[0], a[1], a[2], a[3], r);
  return 0;
}
```

```
as W7-w.s -o W7-w.o; as shim7.s -o shim7.o; clang-18 -O2 -mavx2 -fno-builtin -c sinms.c -o sinms.o
cc drv7.c shim7.o W7-w.o sinms.o -o h7w; ./h7w
```

```
1 2 0 0 5
```

The upper two lanes are lost, where `1 2 3 4 5` is meant, which the Linux target's assembly of `W7.hs` prints, linked with the same `sin` under the SysV ABI. Under the mingw target description, a `FloatX8#` has `vmovups %ymm1,%ymm6` before `call sinf`, and a `DoubleX8#` under `-mavx512f` has `vmovupd %zmm1,%zmm6`, `call sin` and `vmovupd %zmm6,%zmm1`.

## Expected behavior

The `DoubleX4#` live across `call sin` is kept where the callee cannot change it, as the Linux target's assembly keeps it on the stack, so that the harness prints `1 2 3 4 5`.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: x86-64 Windows (mingw). A command shown for another target leaves out `-B<lib>`, which its run carried. The compiler's output for another target was assembled where the body says so, and its x86-64 Windows assembly was run on the x86-64 host within a harness.
* **Affected.** x86-64 Windows, under `-mavx2` and under `-mavx512f` for 512-bit values, since 9.12.1, shown at run time at `-O1`, and in assembly at `-O0`, `-O2` and `-O1 -fregs-graph` and under `-mavx512f`.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for x86-64 Windows, the target description above

[u50a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Regs.hs#L353-367
[u50b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Regs.hs#L357-362
[u50c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L775-778
[u50d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L781

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
