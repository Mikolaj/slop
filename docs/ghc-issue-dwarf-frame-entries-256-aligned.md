# GHC issue: NCG: `wordAlign` pads each `.debug_frame` entry to 256 bytes on RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2

Filed as GHC [#28264](https://gitlab.haskell.org/ghc/ghc/-/work_items/28264) on 2026-12-04. The body begins below this paragraph, as drafted for filing in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **NCG: `wordAlign` pads each `.debug_frame` entry to 256 bytes on RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2**. The body rests on a reading of master 56abdcf4b1's code and history and on runs of master's compiler on an x86-64 host. For x86-64 the run is native. For RISC-V 64, LoongArch 64, 64-bit PowerPC ELFv2 (little-endian), 64-bit PowerPC ELFv1, 32-bit PowerPC and i386, all Linux, a libdir whose target description names the target made the compiler emit that target's assembly; binutils 2.42 for the target assembled it and read the object, except for the two PowerPC targets that panic. The body shows such a run as the commands of a compiler for that target (`riscv64-linux-gnu-ghc`). The 32-bit targets were compiled from Cmm, as the x86-64 host's interface files do not load there; PowerPC ELFv1 was compiled from Cmm and from Haskell, with the same panic. A claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-03, issues and merge requests, all states, for `wordAlign`, `debug_frame`, `DW_CFA_nop`, "align 256", `p2align`, `balign`, "dwarf alignment", "debug_frame size", "riscv dwarf", "loongarch dwarf", "powerpc dwarf", "ppc64 dwarf", `dwarfReturnRegNo`, "unsupported platform dwarf", "riscv -g" and "ZERO terminator": no report; the `wordAlign` hits are #28222 and !16996, which name `wordAligned` in `GHC.Cmm.Info`, another function, and !2869, a refactoring; #11261, which the body names, and #13824 report the `dwarfReturnRegNo` panic, and !16947, open, changes `GHC.CmmToAsm.Dwarf.Types` without touching `wordAlign`. The body uses no placeholder.

Compile `A.hs` with `riscv64-linux-gnu-ghc -S -O -g A.hs`, assemble `A.s` with `riscv64-linux-gnu-as A.s -o A.o` and print the section header of `A.o`'s `.debug_frame` with `riscv64-linux-gnu-readelf -SW A.o | grep ' \.debug_frame '`:

```haskell
module A (f) where

f :: Int -> Int
f x = x * x + 1
```

`readelf` shows `.debug_frame` with size `000200` and alignment `256`, where aligning to the 8-byte word boundary gives size `000030` and alignment `8`.

<details>

## Summary

Under `-g` or `-gN` with N above 0, the NCG ends the CIE and each FDE of `.debug_frame` with `wordAlign`, which prints `.align 8` on every 64-bit target but Darwin. GNU as reads `.align N` as N bytes on i386 and x86-64 ELF, but as 2^N bytes on RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2. On these three targets `.debug_frame` is aligned to 256 bytes and `DW_CFA_nop` pads every entry to 256 bytes. No entry holds more than 24 bytes before the padding, as the NCGs of these targets emit no unwind rows (`extractUnwindPoints` is `const []` for [PowerPC][a9], [RISC-V 64][a10] and [LoongArch 64][a11]), so a procedure of any number of blocks has an FDE of 256 bytes. Each entry's length field covers its padding, and the entry's size, length field included, is a multiple of the address size, as section 6.4.1 of DWARF 5 requires of every CIE and FDE, so `objdump` and `readelf` still decode the frames of each object. Where GNU ld places such a `.debug_frame` after another input's, it fills the gap up to the next 256-byte boundary with zeros, which `objdump` and `readelf` report as a `ZERO terminator`.

**Where.** `wordAlign` in `GHC.CmmToAsm.Dwarf.Types` ([lines 539--546][a1]) prints `.align` with `int (platformWordSizeInBytes plat)` on every OS but Darwin, where it prints the base-2 logarithm of that size. Its haddock says "Align assembly at (machine) word boundary", that is, to 8 bytes on a 64-bit target. Its only callers are `pprDwarfFrame`, at the end of the CIE ([line 350][a2]), and `pprFrameProc`, at the end of each FDE ([line 376][a3]). As read in the code, the DWARF output is gated by `ncgDwarfEnabled` in `GHC.Driver.Config.CmmToAsm` ([line 45][a4]), which holds at a debug level above 0 for an ELF OS and any architecture but AArch64, so for the NCGs of i386, x86-64, PowerPC, RISC-V 64 and LoongArch 64. `osElfTarget OSDarwin` is `False` ([lines 164--171][a5] of `GHC.Platform.ArchOS`), so `wordAlign`'s Darwin case is not reached at master. On 32-bit PowerPC and on 64-bit PowerPC ELFv1, `-g` panics in `dwarfReturnRegNo` in `GHC.CmmToAsm.Dwarf.Constants` ([lines 248--260][a6]), as #11261 reports for 64-bit PowerPC; compiling a Cmm file with `-g` for either target prints `dwarfReturnRegNo: Unsupported platform!`. So `-g` reaches `wordAlign` on i386, x86-64, RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2. On i386 (from Cmm) and x86-64 the section is aligned to 4 and 8 bytes respectively and the entries are not padded beyond that.

## Steps to reproduce

`A.hs`:

```haskell
module A (f) where

f :: Int -> Int
f x = x * x + 1
```

```
riscv64-linux-gnu-ghc -S -O -g A.hs
grep -cP '^\t\.align 8$' A.s
riscv64-linux-gnu-as A.s -o A.o
riscv64-linux-gnu-readelf -SW A.o | grep ' \.debug_frame '
riscv64-linux-gnu-objdump --dwarf=frames A.o | grep -E '^[0-9a-f]{8} '
```

```
2
  [11] .debug_frame      PROGBITS        0000000000000000 000400 000200 00      0   0 256
00000000 00000000000000fc ffffffff CIE
00000100 00000000000000fc 00000000 FDE cie=00000000 pc=000000000000001b..0000000000000024
```

The two `.align 8` lines in `A.s` are the CIE's and the FDE's. After each entry's last instruction, `objdump --dwarf=frames` prints `DW_CFA_nop` up to the entry's end: `riscv64-linux-gnu-objdump --dwarf=frames A.o | grep -c DW_CFA_nop` prints 467. The same assembly with `.p2align 3`, which GNU as reads as 8 bytes on each target run here, gives 0x30 bytes, aligned to 8:

```
sed 's/^\t\.align 8$/\t.p2align 3/' A.s > A-p2.s
riscv64-linux-gnu-as A-p2.s -o A-p2.o
riscv64-linux-gnu-readelf -SW A-p2.o | grep ' \.debug_frame '
```

```
  [11] .debug_frame      PROGBITS        0000000000000000 000318 000030 00      0   0  8
```

`loongarch64-linux-gnu-ghc` and `powerpc64le-linux-gnu-ghc` give the same: `.debug_frame` 0x200 bytes, aligned to 256, entries 0xfc long, and 0x30 bytes with `.p2align 3`. `ghc -S -O -g A.hs` for x86-64 gives 0x60 bytes aligned to 8 with or without the substitution, its FDE carrying unwind rows.

To see the gap, `c.s` has the assembler make a `.debug_frame` of its own, and `ld -r` places it before `A.o`'s:

```
	.cfi_sections .debug_frame
	.text
	.globl	g
g:
	.cfi_startproc
	ret
	.cfi_endproc
```

```
riscv64-linux-gnu-as c.s -o c.o
riscv64-linux-gnu-ld -r c.o A.o -o L.o
riscv64-linux-gnu-objdump --dwarf=frames L.o | grep -E '^[0-9a-f]{8} '
```

```
00000000 000000000000000c ffffffff CIE
00000010 0000000000000014 00000000 FDE cie=00000000 pc=0000000000000000..0000000000000004
00000028 ZERO terminator
00000100 00000000000000fc ffffffff CIE
00000200 00000000000000fc 00000000 FDE cie=00000000 pc=0000000000000023..000000000000002c
```

`ld -r` fills 0x28 to 0x100 with zeros; `objdump` and `readelf --debug-dump=frames` report a `ZERO terminator` there and decode the entries after it. What gdb, lldb or libdw do with that gap was not tried.

## Expected behavior

On every target, `wordAlign` aligns to the word size in bytes, as on x86-64 and as its haddock says. For `A.hs` on RISC-V 64 that is the `.debug_frame` that `.p2align 3` in place of `.align 8` gives above, with no zero gap after another object's frames: `riscv64-linux-gnu-ld -r c.o A-p2.o` puts `A-p2.o`'s CIE at 0x28.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), as compilers for RISC-V 64, LoongArch 64, 64-bit PowerPC ELFv2 (little-endian) and x86-64 Linux, with GNU binutils 2.42 for each target.
* **Affected.** RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2, under `-g` (or `-gN` with N above 0) with the NCG, in each module that keeps a debug block. As read in the code, `cmmDebugLink` drops each debug block whose block `cmmDebugLabels` leaves out, such as one that holds meta instructions alone, together with the debug blocks nested under it, a procedure defined inside it among them ([lines 236--265][a8] of `GHC.Cmm.DebugBlock`), and a module with no debug block gets no `.debug_frame`. At `-O0` on 64-bit PowerPC ELFv2, `f :: Int -> Maybe (Int -> Int)` with `f x = Just (\y -> x + y)` in a module of its own is such a module.
* **Since.** As read in the history, `wordAlign` has printed the word size in bytes on every OS but Darwin since edd6d67684 (7.10.1), and the 256-byte alignment came with each target's first `-g` output that does not panic: 64-bit PowerPC ELFv2 in 9.0.1, when 34a45ee600 gave it a case in `dwarfReturnRegNo`; RISC-V 64 in 9.12.1 (1c479c01d9) and LoongArch 64 in 9.14.1 (652cba7ee7), the first releases with their NCGs.
* **Cost.** The size of objects and of executables linked from them: 232 bytes more for each CIE and each FDE, as measured above, and, where the section follows another input's `.debug_frame`, a gap of zeros before it, 0xd8 bytes in the linked example above. `.debug_frame` has no `A` flag, so the cost is not in memory at run time; no speed was measured.

Optional:

* Operating System: Linux
* System Architecture: riscv64, loongarch64, ppc64le

[a1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L539-546
[a2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L350
[a3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L376
[a4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Config/CmmToAsm.hs#L45
[a5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/libraries/ghc-platform/src/GHC/Platform/ArchOS.hs#L164-171
[a6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L248-260
[a8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/DebugBlock.hs#L236-265
[a9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/PPC.hs#L37
[a10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/RV64.hs#L34
[a11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/LA64.hs#L36

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
