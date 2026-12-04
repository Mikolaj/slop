# GHC issue: NCG: 64-bit PowerPC ELFv2: the CIE's rule for the return address, written as `DW_CFA_offset + 65`, encodes `DW_CFA_restore` of register 1, so `.debug_frame` gives `lr` no rule

Filed as GHC [#28265](https://gitlab.haskell.org/ghc/ghc/-/work_items/28265) on 2026-12-04. The body begins below this paragraph, an opening followed by the tracker's bug template from "## Summary" down, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **NCG: 64-bit PowerPC ELFv2: the CIE's rule for the return address, written as `DW_CFA_offset + 65`, encodes `DW_CFA_restore` of register 1, so `.debug_frame` gives `lr` no rule**. The body rests on a reading of master 56abdcf4b1's code and history and on runs of a compiler of master's code on an x86-64 host, for x86-64 and, by libdirs whose target description names 64-bit PowerPC ELFv2 (little-endian) or RISC-V 64 Linux, for those targets, the assembly assembled and the objects read by binutils 2.42 for each target and by LLVM 18's `llvm-dwarfdump`; the body shows such a run as the commands of a compiler for that target (`powerpc64le-linux-gnu-ghc`, `riscv64-linux-gnu-ghc`). No unwinder or debugger was run on PowerPC, no such machine being at hand. A claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-03, issues and merge requests, all states, for `dW_CFA_offset`, `DW_CFA_offset`, `DW_CFA_restore`, `CFA_offset_extended`, `dwarfReturnRegNo`, `pprDwarfFrame`, "return address column", "debug_frame CIE", "debug_frame powerpc", "ppc64 dwarf", "ppc64le dwarf", "powerpc dwarf", "ELFv2 dwarf", "ppc64 unwind", "ppc64le unwind", "unwinding powerpc", "unwind lr", "libdw powerpc", "gdb powerpc", "gdb ppc64le", "backtrace powerpc" and "backtrace ppc64": no report; #11261, which the body names, and #13824 report the `dwarfReturnRegNo` panic, the former reopened in 2020 to track unwinding on PowerPC; #28222, !16996 and !16891 name `dwarfReturnRegNo` or PowerPC's DWARF and say nothing of the CIE's rule, and !16947 changes `GHC.CmmToAsm.Dwarf.Types` without touching it. The body names the sibling issue #28264, filed from `ghc-issue-dwarf-frame-entries-256-aligned.md`. The body uses no placeholder.

Compile `A.hs` with `powerpc64le-linux-gnu-ghc -S -O -g A.hs`, assemble it with `powerpc64le-linux-gnu-as A.s -o A.o` and decode its frames with `powerpc64le-linux-gnu-readelf -wF A.o`:

```haskell
module A (f) where

f :: Int -> Int
f x = x * x + 1
```

`readelf` gives the CIE's row an undefined `r1` and no `ra` column, though the comment in the code that writes the CIE gives the rule for return address column 65 (`ra=65`) as "RET = *CFA".

<details>

## Summary

Under `-g`, the native code generator (NCG) for 64-bit PowerPC with the ELFv2 ABI writes the CIE of `.debug_frame` with return address column 65 (`lr`). It writes the rule for that column, "RET = *CFA", as the single byte `dW_CFA_offset + 65` followed by an offset byte 0. `DW_CFA_offset` (0x80) carries its register in the opcode's low six bits, so registers 0 to 63; 0x80 + 65 is 0xc1, which is `DW_CFA_restore` of register 1, and the byte 0 after it is `DW_CFA_nop`. So the CIE gives the return address column no rule and holds a `DW_CFA_restore` of `r1`, the C stack pointer. `objdump --dwarf=frames` decodes `DW_CFA_restore: r1`, and `llvm-dwarfdump-18 --debug-frame` exits 1 with "DW_CFA_restore encountered while parsing a CIE". Every object with procedures that this NCG builds with `-g` carries such a CIE, and its FDEs carry no rows of their own, so the CIE's rules are the whole frame description of every procedure.

**Where.** `pprDwarfFrame` in `GHC.CmmToAsm.Dwarf.Types` writes the rule as `pprByte (dW_CFA_offset+retReg)` and `pprByte 0` ([lines 336--338][a1]), `retReg` being `dwarfReturnRegNo platform` ([line 310][a2]). In `GHC.CmmToAsm.Dwarf.Constants`, `dwarfReturnRegNo` gives 65 for `ArchPPC_64 ELF_V2` ([lines 248--260][a3]). The CIE's header, version 3, writes the return address column by `pprByte retReg` ([lines 326--332][a5]). That byte is right: in version 3 the column is an unsigned LEB128, which one byte encodes for a value under 128. As read in the code, `dwarfReturnRegNo` gives 16 for x86-64, 8 for i386, 1 for RISC-V 64 and LoongArch 64 and 30 for AArch64, all under 64, and panics under `-g` for 32-bit PowerPC and 64-bit PowerPC ELFv1, the latter as #11261 reports.

**The other sites, as read in the code.** `pprSetUnwind` adds a register number to `dW_CFA_offset` for a register saved at a multiple of the word size below `Sp` ([lines 479--482][a7]), and `pprUnwindExpr` adds a register number to `dW_OP_breg0` (0x70, registers 0 to 31) ([lines 518--520][a8]). Neither site leaves its range at master. Both are reached only from the rows of an FDE: the CIE's initial table holds `Sp` alone ([lines 225--226][a9] of `GHC.CmmToAsm.Dwarf`), written by `DW_CFA_def_cfa` with a LEB128 register. Only the i386 and x86-64 NCGs emit rows: in the others `extractUnwindPoints` returns `[]`, as at [line 37][a10] of `GHC.CmmToAsm.PPC`, and the instruction selector drops `CmmUnwind`, as at [line 164][a11] of `GHC.CmmToAsm.PPC.CodeGen`. On x86-64 a global register's number there is at most 23 (`xmm6`, the highest register a global register lives in, [lines 121--154][a12] of `rts/include/stg/MachRegs/x86.h`) and the return address's is 16; on i386 the former is at most 7 (`edi`) and the latter is 8. The `otherwise` case of `pprSetUnwind`'s clause ([lines 483--486][a13]) writes `DW_CFA_offset_extended_sf` with a LEB128 register, but is chosen by the offset, not by the register.

**Documentation.** The comment "RET = *CFA" beside the code ([line 336][a1]) says that the CIE states the return address to be the word at the CFA, which on 64-bit PowerPC ELFv2 the CIE does not state.

**Consequence, argued; no unwinder or debugger was run.** By section 6.4.2.3 of the DWARF 5 standard, `DW_CFA_restore` sets a register's rule to the one the CIE's initial instructions gave it, so inside those instructions it has no defined effect. Given a rule by neither the CIE nor the FDEs, the return address column has the default rule, which section 6.4.1 makes undefined unless an ABI or compilation system authoring body specifies another. An unwinder that takes the return address as undefined treats the first Haskell frame it meets as the outermost one and ends the backtrace there (section 6.4.4). One that treats a column with no rule as unchanged takes the caller's address from `lr`, whereas the comment "RET = *CFA" places it at the CFA, which the CIE sets to `r24`+0, `r24` being the STG stack pointer ([line 59][a14] of `rts/include/stg/MachRegs/ppc.h`). The RTS's libdw-based backtrace code in `rts/Libdw.c` consumes no such CIE: it has no PowerPC case, so building the RTS with libdw for PowerPC stops at `#error` ([lines 418--419][a15]). Even with the rule written, the CIE's rule CFA = `r24`+0 applies across each whole procedure, as the FDEs have no rows, and so is wrong wherever `Sp` has moved; #11261 lists the PowerPC `extractUnwindPoints` among its tasks. #28264 reports another defect of the same entries on this target, the padding seen below as the CIE's length 0xfc.

## Steps to reproduce

`A.hs`:

```haskell
module A (f) where

f :: Int -> Int
f x = x * x + 1
```

```
powerpc64le-linux-gnu-ghc -S -O -g A.hs
powerpc64le-linux-gnu-as A.s -o A.o
powerpc64le-linux-gnu-readelf -x .debug_frame A.o | sed -n 4,5p
powerpc64le-linux-gnu-objdump --dwarf=frames A.o | grep -v DW_CFA_nop | sed -n 7,16p
powerpc64le-linux-gnu-readelf -wF A.o | sed -n 4,6p
llvm-dwarfdump-18 --debug-frame A.o > /dev/null; echo $?
```

```
  0x00000000 fc000000 ffffffff 03000178 410c1800 ...........xA...
  0x00000010 c1001418 00000000 00000000 00000000 ................
00000000 00000000000000fc ffffffff CIE
  Version:               3
  Augmentation:          ""
  Code alignment factor: 1
  Data alignment factor: -8
  Return address column: 65

  DW_CFA_def_cfa: r24 ofs 0
  DW_CFA_restore: r1
  DW_CFA_val_offset: r24 is cfa+0
00000000 00000000000000fc ffffffff CIE "" cf=1 df=-8 ra=65
   LOC           CFA      r1    r24   
0000000000000000 r24+0    u     v+0   
error: decoding the CIE opcodes into rows failed
error: DW_CFA_restore encountered while parsing a CIE
error: decoding the FDE opcodes into rows failed
error: DW_CFA_restore encountered while parsing a CIE
1
```

In the raw bytes the rule is `c1 00`, between `0c 18 00` (`DW_CFA_def_cfa` r24 0) and `14 18 00` (`DW_CFA_val_offset` r24 0). The same assembly with those two bytes replaced by `11 41 00`, `DW_CFA_offset_extended_sf` (0x11) of register 65 at offset 0, states the rule:

```
sed -z 's/\t\.byte 193\n\t\.byte 0\n/\t.byte 17\n\t.byte 65\n\t.byte 0\n/' A.s > A-fix.s
powerpc64le-linux-gnu-as A-fix.s -o A-fix.o
powerpc64le-linux-gnu-readelf -wF A-fix.o | sed -n 4,6p
llvm-dwarfdump-18 --debug-frame A-fix.o | grep 'CFA='
```

```
00000000 00000000000000fc ffffffff CIE "" cf=1 df=-8 ra=65
   LOC           CFA      r24   ra    
0000000000000000 r24+0    v+0   c+0   
  CFA=X24: X24=CFA, LR8=[CFA]
  0x17: CFA=X24: X24=CFA, LR8=[CFA]
```

For RISC-V 64, whose return address register is 1, the byte in that position is 0x81, `DW_CFA_offset` of r1, and the rule is there:

```
riscv64-linux-gnu-ghc -S -O -g A.hs
riscv64-linux-gnu-as A.s -o A.o
riscv64-linux-gnu-readelf -wF A.o | sed -n 4,6p
```

```
00000000 00000000000000fc ffffffff CIE "" cf=1 df=-8 ra=1
   LOC           CFA      ra    s2    
0000000000000000 s2+0     c+0   v+0   
```

For x86-64, `ghc -S -O -g A.hs` and `as A.s -o A.o` give a CIE in which `objdump --dwarf=frames A.o` prints `DW_CFA_offset: r16 (rip) at cfa+0`.

## Expected behavior

On 64-bit PowerPC ELFv2, the CIE states the rule for return address column 65 as the word at the CFA, by an instruction whose register operand is a LEB128, such as `DW_CFA_offset_extended_sf`. `readelf -wF` then gives `ra c+0`, and `llvm-dwarfdump-18 --debug-frame` exits 0 and gives `LR8=[CFA]`, as for `A-fix.o` above.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), as compilers for 64-bit PowerPC ELFv2 (little-endian), RISC-V 64 and x86-64 Linux, with GNU binutils 2.42 for each target and LLVM 18.1.3's `llvm-dwarfdump`.
* **Affected.** 64-bit PowerPC ELFv2 since 9.0.1, as read in the history: 34a45ee600 (2020, 9.0.1) gave `dwarfReturnRegNo` its case of 65 for ELFv2, before which `-g` panicked there.

Optional:

* Operating System: Linux
* System Architecture: ppc64le

[a1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L336-338
[a2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L310
[a3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L248-260
[a5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L326-332
[a7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L479-482
[a8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L518-520
[a9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf.hs#L225-226
[a10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/PPC.hs#L37
[a11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/PPC/CodeGen.hs#L164
[a12]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/x86.h#L121-154
[a13]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L483-486
[a14]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/ppc.h#L59
[a15]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/Libdw.c#L418-419

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
