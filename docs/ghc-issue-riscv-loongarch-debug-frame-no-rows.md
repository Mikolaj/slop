# GHC issue: RISC-V 64 and LoongArch 64: under `-g`, `.debug_frame` has no unwinding rows, so the CIE's rule CFA = Sp gives a wrong return address where the frame is not at Sp, as at the entry of a procedure with stack arguments

Filed as GHC [#28263](https://gitlab.haskell.org/ghc/ghc/-/work_items/28263) on 2026-12-04. The body begins below this paragraph, as drafted for filing in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **RISC-V 64 and LoongArch 64: under `-g`, `.debug_frame` has no unwinding rows, so the CIE's rule CFA = Sp gives a wrong return address where the frame is not at Sp, as at the entry of a procedure with stack arguments**. The body rests on a reading of master 56abdcf4b1's code and history and on runs of a compiler of master's code on an x86-64 host, for x86-64 and, by libdirs whose target description names RISC-V 64, LoongArch 64, 64-bit PowerPC ELFv2, 64-bit PowerPC ELFv1, i386 or 32-bit PowerPC in place of x86-64, or Darwin in place of Linux, for those targets, with `-S` only: GNU binutils 2.42 assembled and dumped the assembly of x86-64, RISC-V 64, LoongArch 64, 64-bit PowerPC ELFv2 and i386, the ELFv1 and 32-bit PowerPC runs panicked, and the Darwin run gave no `.debug` section. At a 4-byte word size the compiler fails to read the interface files of `base`, so the i386 and 32-bit PowerPC runs compile a Cmm module in place of `U.hs`. Nothing was run on a RISC-V, LoongArch or PowerPC machine, and a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-03, issues and merge requests, all states, for `extractUnwindPoints`, `CmmUnwind`, `ncgDwarfEnabled`, "unwind riscv", "unwind loongarch", "debug_frame riscv", "DWARF riscv", "DWARF loongarch", "riscv backtrace", "loongarch backtrace", "riscv gdb", "unwinding riscv", "riscv debug info", "loongarch debug info" and "unwind rules": no report; the body names the related #12948, #11261, #25537 with !13760, and #28222; #28127 lists the documentation. The body uses no placeholder. #28127's bullet 60, MR 16995's description and the first commit of wip/ncg-comment-fixes and wip/ncg-notes (its message's item 60 and the users' guide entry of `-g`) cite it by its number, as `ISSUE 28263` in the commit message.

With a compiler for riscv64-linux-gnu, compile `U.hs` with `ghc -S -O -g -fforce-recomp U.hs -o U.s`, assemble it with `riscv64-linux-gnu-as U.s -o U.o`, and decode its frames with `riscv64-linux-gnu-objdump --dwarf=frames U.o` and its code with `riscv64-linux-gnu-objdump -d U.o`:

```haskell
module U (f) where

f :: Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int
  -> Int -> Int -> Int -> Int -> Int
f a b c d e g h i j k l m n o =
  a + 2*b + 3*c + 4*d + 5*e + 6*g + 7*h + 8*i + 9*j + 10*k + 11*l + 12*m
    + 13*n + 14*o
{-# NOINLINE f #-}
```

`objdump --dwarf=frames` prints `DW_CFA_` lines other than `DW_CFA_nop` for the CIE alone, among them `DW_CFA_def_cfa: r18 (s2) ofs 0`, so the rule over all of `U_zdwf_info`, the worker `$wf`, puts the return address at `0(s2)`; but `objdump -d` shows `$wf` loading its first stack argument from `0(s2)` at 0x6c, and `0(s2)` holds the return address only after the `addi s2,s2,72` at 0x108.

<details>

## Summary

Under `-g`, the RISC-V 64 and LoongArch 64 native code generators (NCGs) emit `.debug_frame`, but no frame description entry (FDE) has a row, that is a `DW_CFA_` instruction other than the `DW_CFA_nop` padding. So every address that an FDE covers gets the initial rule of the common information entry (CIE): the canonical frame address (CFA) is Sp+0, Sp being GHC's Haskell stack pointer (`s2` on RISC-V 64, `$s1` on LoongArch 64), and the return address is at [CFA]. That rule is wrong wherever Sp does not point at the word that holds the return address.

**What goes wrong.** At the entry of a procedure with stack arguments, Sp points at the arguments. The worker `$wf` of the reproducer's `f` takes its last nine arguments on the Haskell stack, and at its entry the CFA is Sp+72, as the Cmm's `unwind Sp = Just Sp + 72;` (`-ddump-cmm`) and x86-64's FDE give it. On RISC-V 64, `$wf` reads these arguments at `0(s2)` to `64(s2)`, then does `addi s2,s2,72` and returns through the word at the new `s2`. From `U_zdwf_info` (0x54) through that `addi` (0x108) the CFA is s2+72, while the CIE's rule puts the return address at [s2], which holds the first stack argument. On LoongArch 64 the same holds from 0x54 through `addi.d $s1,$s1,72` (0x10c), `$s1` being r24. A debugger or an unwinder stopped there would read the first stack argument, an `Int#`, as the return address, so that its backtrace stops or goes astray there; this effect is argued from the rows, not shown. Where Sp moves inside a procedure, no row follows it either. On every target that emits DWARF, the FDE of a procedure of several blocks ends after its first block (#28222 section 1.3), which leaves the procedure's entry inside the FDE and the later blocks outside it.

**Where.** `ncgDwarfEnabled` in `GHC.Driver.Config.CmmToAsm` ([line 45][r1a]) holds at `-g1` and above for every ELF target but AArch64, so the RISC-V 64 and LoongArch 64 NCGs emit DWARF. Their `extractUnwindPoints` is `const []` (`GHC.CmmToAsm.RV64`, [line 34][r1b]; `GHC.CmmToAsm.LA64`, [line 36][r1c]), and their instruction selectors compile `CmmUnwind` to nothing (`GHC.CmmToAsm.RV64.CodeGen`, [line 382][r1d]; `GHC.CmmToAsm.LA64.CodeGen`, [line 307][r1e]), so `computeUnwinding` in `GHC.CmmToAsm` ([lines 713--735][r1f]) gives every block an empty list of unwind points. As read in the code, the FDEs then carry no row and the CIE's rule stands: `debugFrame` in `GHC.CmmToAsm.Dwarf` sets Sp's rule to Sp+0 ([lines 225--226][r1g]), and `pprDwarfFrame` in `GHC.CmmToAsm.Dwarf.Types` emits the CIE with that rule and the return address at [CFA] ([lines 334--349][r1h]).

**History.** 3b1aa7dba7, which added the AArch64 NCG, replaced `debugLevel dflags > 0` in `ncgDwarfEnabled` by the present test. The commits that added the RISC-V 64 (1c479c01d9) and LoongArch 64 (652cba7ee7) NCGs added their DWARF register numbers to `GHC.CmmToAsm.Dwarf.Constants` and did not touch the test, and their merge requests, !13105 and !13807, do not mention DWARF in their descriptions or notes.

**Related, none a report of this defect.** #12948 (2016, open), the generic task of implementing unwind rules for non-Intel architectures, lists "Support in the native code generator (by implementing the `generateUnwindTable` field of `NcgImpl`)". #11261 is the counterpart for 64-bit PowerPC, where the ELFv2 FDEs have no rows either. #25537 and its draft fix !13760 concern the RTS's `libdw` support on RISC-V 64, in `rts/Libdw.c`.

**Documentation.** The `-g` entry of the users' guide, in `docs/users_guide/debug-info.rst` ([lines 8--31][r1i]), says "Emit debug information in object code. Currently only DWARF debug information is supported on x86-64 and i386." Under `-g` GHC emits DWARF for RISC-V 64 and LoongArch 64 too, the `.debug_frame` above among it. #28127 lists the entry as its bullet 60, which also names text of the entry that is wrong whatever this bug's fix.

The entry's short description, "Produce DWARF debug information in compiled object files.", names no limit, while `-g` emits DWARF only from the NCG, as read in the code, and only for ELF targets other than AArch64, by `ncgDwarfEnabled` and `osElfTarget` ([lines 164--180][r1j] of `GHC.Platform.ArchOS`). The same chapter's tip that tells Mac OS X users to extract the debug information with `dsymutil` ([lines 76--85][r1k]) has had nothing of GHC's to extract since 3b1aa7dba7: Darwin is no ELF target, and with an x86-64 Darwin target description `-g` gives assembly with no `.debug` section. "only [...] on x86-64 and i386" leaves out 64-bit PowerPC with the ELFv2 ABI, for which `-g` emits DWARF too. Under 64-bit PowerPC ELFv1 and under 32-bit PowerPC `-g` panics with "dwarfReturnRegNo: Unsupported platform!", as #11261 reports for powerpc64-unknown-linux, `dwarfReturnRegNo` ([lines 247--260][r1l]) having a case for neither. The only `extractUnwindPoints` that returns unwind points is the x86 NCG's, and even on x86-64 and i386 the rows around a C call give the CIE's rule for Sp, Sp+0 (#28222 section 1.4).

## Steps to reproduce

`U.hs`:

```haskell
module U (f) where

f :: Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int
  -> Int -> Int -> Int -> Int -> Int
f a b c d e g h i j k l m n o =
  a + 2*b + 3*c + 4*d + 5*e + 6*g + 7*h + 8*i + 9*j + 10*k + 11*l + 12*m
    + 13*n + 14*o
{-# NOINLINE f #-}
```

With a compiler for riscv64-linux-gnu:

```
ghc -S -O -g -fforce-recomp U.hs -o U.s
riscv64-linux-gnu-as U.s -o U.o
riscv64-linux-gnu-nm U.o | grep zdwf_info
riscv64-linux-gnu-objdump --dwarf=frames U.o | grep -e CIE -e FDE -e DW_CFA_ | grep -v DW_CFA_nop
riscv64-linux-gnu-objdump -d U.o
```

```
0000000000000054 T U_zdwf_info
00000000 00000000000000fc ffffffff CIE
  DW_CFA_def_cfa: r18 (s2) ofs 0
  DW_CFA_offset: r1 (ra) at cfa+0
  DW_CFA_val_offset: r18 (s2) is cfa+0
00000100 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000004..0000000000000028
00000200 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000053..0000000000000114
00000300 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000118..000000000000013c
00000400 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000167..0000000000000170
...
0000000000000054 <U_zdwf_info>:
  54:	001b1293          	slli	t0,s6,0x1
...
  6c:	00093583          	ld	a1,0(s2)
...
  c8:	04093e83          	ld	t4,64(s2)
...
 108:	04890913          	addi	s2,s2,72
 10c:	00093283          	ld	t0,0(s2)
 110:	00028067          	jr	t0
```

The second FDE covers `U_zdwf_info`. With a compiler for loongarch64-linux-gnu, the same commands with `loongarch64-linux-gnu-` for `riscv64-linux-gnu-` print:

```
0000000000000054 T U_zdwf_info
00000000 00000000000000fc ffffffff CIE
  DW_CFA_def_cfa: r24 ofs 0
  DW_CFA_offset: r1 at cfa+0
  DW_CFA_val_offset: r24 is cfa+0
...
00000200 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000053..0000000000000118
...
  70:	28c00308 	ld.d        	$a4, $s1, 0
...
 10c:	02c12318 	addi.d      	$s1, $s1, 72
 110:	28c00304 	ld.d        	$a0, $s1, 0
 114:	4c000080 	jr          	$a0
```

On x86-64, with no prefix, the FDE over `U_zdwf_info` (0x48) gives the CFA as Sp, `rbp`, plus 72 from its start:

```
0000000000000048 T U_zdwf_info
...
00000048 000000000000002c 00000000 FDE cie=00000000 pc=0000000000000047..00000000000000d0
  DW_CFA_set_loc: 0000000000000047
  DW_CFA_def_cfa_offset: 72
  DW_CFA_set_loc: 00000000000000cd
  DW_CFA_def_cfa_offset: 0
```

## Expected behavior

Under `-g`, the FDEs for RISC-V 64 and LoongArch 64 carry rows that follow Sp: here the FDE over `U_zdwf_info` gives CFA = s2+72 (on LoongArch 64, r24+72) from the procedure's entry through the `addi`, as x86-64's FDE gives rbp+72. Failing that, these targets emit no `.debug_frame` rather than one whose only rule is wrong.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; for RISC-V 64 and LoongArch 64 it ran with `-B` a libdir whose `targets/default.target` has `archOS_arch = ArchRISCV64` or `archOS_arch = ArchLoongArch64` in place of `ArchX86_64`, for `-S` only; GNU binutils 2.42 assembled and decoded the assembly.
* **Affected.** RISC-V 64 since 9.12.1 and LoongArch 64 since 9.14.1, under `-g`, `-g1` included, at every address that an FDE covers and where Sp does not point at the word that holds the return address. Among these addresses is the entry of every procedure that has an FDE and arguments on the stack. That is shown at `-O` on RISC-V 64 and LoongArch 64 for each of the reproducer's four procedures, the slow and fast entries of `$wf` and of `f`: `-ddump-cmm` gives `unwind Sp = Just Sp + 112` at each slow entry and `Sp + 72` at each fast entry, and the FDE of each has no row. The same holds in the later blocks of a procedure once the FDEs cover whole procedures. The effect is on the output of debuggers and unwinders alone.

Optional:

* Operating System: Linux
* System Architecture: x86_64 (host), riscv64 and loongarch64 (targets)

[r1a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Config/CmmToAsm.hs#L45
[r1b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/RV64.hs#L34
[r1c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/LA64.hs#L36
[r1d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L382
[r1e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L307
[r1f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L713-735
[r1g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf.hs#L225-226
[r1h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L334-349
[r1i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/debug-info.rst#L8-31
[r1j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/libraries/ghc-platform/src/GHC/Platform/ArchOS.hs#L164-180
[r1k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/debug-info.rst#L76-85
[r1l]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L247-260

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
