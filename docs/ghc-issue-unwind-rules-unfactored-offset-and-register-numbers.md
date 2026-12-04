# GHC issue: NCG: i386 and x86-64: four defects of Cmm `unwind` statements under `-g`: an unfactored offset, DWARF register 0, and panics in `dwarfRegNo` and `baseRegOffset`

Filed as GHC [#28266](https://gitlab.haskell.org/ghc/ghc/-/work_items/28266) on 2026-12-04. The body begins below this paragraph, as drafted for filing, under a preface of Mikolaj's naming Claude as its author, which is not carried here; from "## Summary" down it follows the tracker's bug template. Title as drafted, its length and the labels left to him: **NCG: i386 and x86-64: four defects of Cmm `unwind` statements under `-g`: an unfactored offset, DWARF register 0, and panics in `dwarfRegNo` and `baseRegOffset`**. The body rests on a reading of master 56abdcf4b1's code and history and on runs of a compiler of master's code on an x86-64 host, for x86-64 and, by a libdir whose target description names the target, for i386 (assembly only, assembled by `i686-linux-gnu-as --32`) and, for the fourth defect, AArch64 (assembly only), the objects read by binutils 2.42 and by LLVM 18's `llvm-dwarfdump`; the body gives the i386 runs as rows of the tables and, for the panic, as the commands of a compiler for i386 (`i386-linux-gnu-ghc`). The fourth defect was run also on the releases 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1. gdb 15.1 was run on x86-64, for the first two defects; no other debugger or unwinder was run. A claim marked as read in the code was not shown by a run, except that "nothing GHC compiles reaches" the defects was also shown by compiles, run for this issue, of the RTS's Cmm files for x86-64 and, with headers made by a script and not built for it, i386, at `-g1` and `-g3`, and of 647 testsuite modules for x86-64 at `-g1`, `-g3` and `-g4`, 165 of whose 1941 compiles failed, none with a panic. The links pin 56abdcf4b1. Tracker searches, issues and merge requests, all states: on 2026-12-03 for `offset_extended_sf`, `DW_CFA_offset_extended`, `pprSetUnwind`, "data alignment factor", "unwind offset", "debug_frame offset", `offset_extended`, `DW_CFA_offset`, "debug_frame unwind", "unwind statement", "factored offset", "unwind UnwindReturnReg", "cmm unwind", "debug_frame wrong offset", `data_alignment_factor` and "unwind R1", and on 2026-12-04 for `dwarfGlobalRegNo`, "globalRegMaybe dwarf", "unwind R7", "DWARF register 0", "debug_frame rax", "unwind rax", "register table unwind", `dwarfRegNo`, "Unsupported platform or unknown register", "unwind XMM", "unknown register", "dwarf xmm", "i386 dwarf", "debug_frame xmm", "XMM1 unwind", `UnwindReturnReg`, `baseRegOffset`, `fixStgRegisters`, "unwind panic", "UnwindReturnReg panic", `get_GlobalReg_addr`, `CmmUnwind`, "unwind expression", `DW_CFA_expression`, "xmm0 dwarf", "Cmm unwind statement" and "unwind register table": no report of any of the four defects; #5422, closed, reports the panic of `baseRegOffset` for `R11`, a register past the register table, #11337 and #11353, closed, report wrong call frame information around an Sp adjustment and an unsafe foreign call, #27637, closed, a wrong rule for `rsp` in `StgRun`, #15000 asks for a linter for debug information (`-g`), #27087 reports the hand-written frame information of `StgRun` on x86, #12948 asks for unwind rules on other architectures, #11261 reports a panic of `dwarfReturnRegNo` on 64-bit PowerPC, and #28222 reports other defects of the NCG's DWARF output, among them its section 1.5, which the body names; none reports any of the four. The body uses no placeholder.

Compile `A.cmm` with `ghc -g -S A.cmm`, assemble it with `as A.s -o A.o` and decode its frames with `readelf -wF A.o`, compile `X.cmm` with a compiler for i386, `i386-linux-gnu-ghc -g -S X.cmm`, and compile `U.cmm` with `ghc -g -S U.cmm`:

`A.cmm`:

```
f ()
{
    unwind R1 = bits64[Sp + 8];
    R1 = bits64[Sp + 8];
    jump bits64[Sp] [R1];
}

g ()
{
    unwind R7 = bits64[Sp - 8];
    R7 = bits64[Sp - 8];
    jump bits64[Sp] [R7];
}
```

`X.cmm`:

```
h ()
{
    unwind XMM1 = bits32[Sp - 4];
    jump bits32[Sp] [R1];
}
```

`U.cmm`:

```
u ()
{
    unwind R1 = UnwindReturnReg;
    jump bits64[Sp] [R1];
}
```

`readelf` puts `R1` (`rbx`) at `c-64`, the CFA minus 64, but `f` loads `R1` from `Sp + 8`; `readelf` puts `rax` at `c-8` for the statement about `R7`, but `R7` lives in the register table and `rax` is a scratch register; the i386 compile panics with "dwarfRegNo: Unsupported platform or unknown register!"; and `ghc -g -S U.cmm` panics with "GHC.StgToCmm.CgUtils.baseRegOffset:UnwindReturnReg", though `ghc -S U.cmm` compiles it.

<details>

## Summary

Under `-g` (`-g1` to `-g4` give the same rules and the same panics), on i386 and x86-64 ELF, GHC compiles Cmm `unwind` statements with four defects, all reached only by hand-written Cmm: in two only the `.debug_frame` rule that GHC writes for the statement is wrong, and in two the compiler panics.

1. **Unfactored offset.** For a register other than `Sp`, `UnwindReturnReg` included, whose `unwind` expression is the word at `Sp + o`, with `o >= 0` or `o` not a multiple of the word size, the rule is `DW_CFA_offset_extended_sf` with operand `o`, the offset in bytes. DWARF 5 (section 6.4.2.3) defines that operand as a factored offset, multiplied by the CIE's data alignment factor, which GHC sets to minus the word size. So `readelf`, `objdump` and `llvm-dwarfdump` place the register at CFA - wordSize * o, where the statement names CFA + o (`Sp` is the CFA in such a rule): the rule is wrong for every `o /= 0` and harmless at `o = 0`.
2. **Register 0.** For a global register that has no machine register on the target, such as `R7` on x86-64 and `R2` to `R10` on i386, the rule is written for DWARF register 0, `rax` on x86-64 and `eax` on i386.
3. **i386 vector registers.** On i386, an `unwind` statement for a vector register that has a machine register, `XMM1` to `XMM4`, `YMM1` to `YMM4` or `ZMM1` to `ZMM4`, stops the compile with the panic "dwarfRegNo: Unsupported platform or unknown register!", as `dwarfRegNo` has no case for i386's `xmm` registers.
4. **`UnwindReturnReg` on the right.** On i386 and x86-64, an `unwind` statement whose right-hand side names `UnwindReturnReg` stops the compile with the panic "GHC.StgToCmm.CgUtils.baseRegOffset:UnwindReturnReg": `fixStgRegisters` rewrites the register as a load from the register table, where it has no slot.

### 1. Unfactored offset

**Where.** The clause of `pprSetUnwind` in `GHC.CmmToAsm.Dwarf.Types` at [lines 479--486][b2] writes the rule for a register `g`, not `Sp`, whose unwind expression is `UwDeref (UwReg Sp o)`, the word at `Sp + o`; `toUnwindExpr` in `GHC.Cmm.DebugBlock` turns `bits64[Sp + 8]` into `UwDeref (UwReg Sp 8)` ([lines 554--557][b7]). The clause's first guard, which its comment calls the expected case, holds for `o < 0` with `-o` a multiple of the word size and writes `DW_CFA_offset + reg` with the factored operand `(-o) / wordSize`. Its `otherwise` case writes `DW_CFA_offset_extended_sf`, the register and `pprLEBInt o`, the raw byte offset. The CIE's data alignment factor is `128 - wordSize` as a one-byte signed LEB128, so -8 on x86-64 and -4 on i386 ([lines 329--331][b4]).

**Documentation.** The comment above `pprSetUnwind` ([lines 454--456][b1]) reads:

```haskell
-- | Generate code for setting the unwind information for a register,
-- optimized using its known old value in the table. Note that "Sp" is
-- special: We see it as synonym for the CFA.
```

As read in the code, `Sp` stands for the CFA in a rule for another register: the expected case writes `DW_CFA_offset`, which is CFA-relative, and `pprUnwindExpr plat True` writes `UwReg Sp 0` as `DW_OP_call_frame_cfa` ([lines 513--517][b6]). In `Sp`'s own rule `Sp` is the value of `Sp`'s register at that point, which `DW_CFA_def_cfa` names ([lines 465--476][b5]). In the reproducer the procedure `f` has no `unwind Sp`, so the CFA is the current `Sp` (the CIE sets `CFA = Sp + 0`), and `Sp` taken as the CFA or as the current `Sp` places `R1` at `Sp + 8`.

### 2. Register 0

**Where.** `dwarfGlobalRegNo` in `GHC.CmmToAsm.Dwarf.Types` ([lines 449--452][c1]) maps a global register to a DWARF register number by `maybe 0 (dwarfRegNo p . RegReal) $ globalRegMaybe p reg`, `UnwindReturnReg` apart, so a register for which `globalRegMaybe` returns `Nothing` gets 0. `rts/include/stg/MachRegs/x86.h` gives the global registers their machine registers, for x86-64 at [lines 93--154][c2] and for i386 at [lines 19--62][c3]. As read there, for a build whose flags leave `STOLEN_X86_REGS` at its default of 4 and `not_doing_dynamic_linking` undefined, nothing else in the tree setting either, the registers that get none and have a slot in the register table (`baseRegOffset`, [lines 50--114][c8] of `GHC.StgToCmm.CgUtils`) are `R7` to `R10` on x86-64; `R2` to `R10`, `F1` to `F6`, `D1` to `D6`, `SpLim` and vector registers 5 and 6 on i386; `L1`, `HpLim`, `CurrentTSO`, `CurrentNursery` and the other registers with a slot on both. Such a register lives in the register table, and `fixStgRegisters` in the same module rewrites each read and write of it in Cmm into a load or store at `BaseReg` plus its offset ([lines 158--210][c4]), inside an unwind expression too, though not where it is the register a rule is for. A register with no slot, which the Cmm lexer still accepts, such as `F7`, gets 0 too: `unwind F7 = bits64[Sp - 8]` on x86-64 gives `DW_CFA_offset: r0 (rax) at cfa-8`.

**Which rules.** As read in the code, the register numbers inside expressions, the base register in a rule for `Sp` ([lines 465--476][b5]) and `pprUnwindExpr`'s `DW_OP_breg0 + reg` ([lines 518--520][c5]), therefore never get 0 for a register that has a slot and no machine register; `objdump --dwarf=frames` shows `unwind R1 = R7 + 8` as `DW_CFA_val_expression: r3 (rbx) (DW_OP_breg13 (r13): 48; DW_OP_deref; DW_OP_lit8; DW_OP_plus)`, a load of `R7` from the register table at `0x30(%r13)`. The register a rule is for does get 0, in every clause of `pprSetUnwind` for a register other than `Sp` that an input reaches, and in `pprUndefUnwind` ([lines 532--536][c6]), as the second table below shows; the `DW_CFA_same_value` clause ([lines 491--494][c7]) is not reached for such a register, since the right-hand side `R7` of `unwind R7 = R7` has become a load.

**Documentation.** The haddock of `dwarfGlobalRegNo` reads `-- | Get DWARF register ID for a given GlobalReg`. It holds for `UnwindReturnReg` and for a register whose machine register `dwarfRegNo` maps, not for a register with no machine register.

### 3. i386 vector registers

**Where.** `dwarfRegNo` in `GHC.CmmToAsm.Dwarf.Constants` ([lines 196--245][d1]) gives a DWARF number for `ArchX86` to the eight registers `eax` to `edi` alone, and its last alternative calls `error` for any other register. `dwarfGlobalRegNo` passes it the machine register that `globalRegMaybe` returns ([lines 843--902][d2] of `compiler/CodeGen.Platform.h`), and on i386 that is `xmm0` to `xmm3` for `XMM1` to `XMM4`, `YMM1` to `YMM4` and `ZMM1` to `ZMM4` ([lines 41--54][d3] of `rts/include/stg/MachRegs/x86.h`), registers 16 to 19 of `GHC.CmmToAsm.X86.Regs` ([lines 313--316][d4]). As read in the code, every other register that `globalRegMaybe` maps on i386 or on x86-64 has a case. A vector register inside an unwind expression reaches `dwarfRegNo` too, through `pprUnwindExpr`'s `DW_OP_breg0 + reg` ([lines 518--520][c5]), as `fixStgRegisters` leaves a register with a machine register in place: `unwind R1 = XMM1;` in place of `X.cmm`'s statement panics the same way on i386 and gives `DW_CFA_val_expression: r3 (rbx) (DW_OP_breg18 (xmm1): 0)` on x86-64.

**Documentation.** The haddock of `dwarfRegNo` ([line 196][d5]) reads `-- | Mapping of registers to DWARF register numbers`. On i386 it holds for the eight integer registers only.

### 4. `UnwindReturnReg` on the right

**Where.** The Cmm parser's `unwind` statement ([lines 758--766][b8] of `GHC.Cmm.Parser`) passes its pairs to `emitUnwind` in `GHC.StgToCmm.Monad` ([lines 722--726][e1]), which emits a `CmmUnwind` node only when `stgToCmmEmitDebugInfo` holds, that is under `-g`. `cmmNativeGen` in `GHC.CmmToAsm` runs `fixStgRegisters` on each procedure ([lines 458--459][e2]), and `fixStgRegStmt` in `GHC.StgToCmm.CgUtils` ([lines 158--210][c4]) maps `fixExpr` over every expression of a node, the right-hand sides of a `CmmUnwind` among them. `fixExpr` ([lines 175--194][e3]) leaves `MachSp` and the registers of `activeStgRegs`, `BaseReg` among them on these targets, in place and turns any other global register into a load from the address that `get_GlobalReg_addr` returns ([lines 125--132][e4]), which calls `baseRegOffset` ([lines 50--114][c8]). `UnwindReturnReg` has neither a machine register nor a slot in the register table, and `baseRegOffset`'s case for it ([line 114][e5]) is

```haskell
   UnwindReturnReg      -> panic "GHC.StgToCmm.CgUtils.baseRegOffset:UnwindReturnReg"
```

The panic comes for `UnwindReturnReg` bare, plus a constant (`UnwindReturnReg + 8`) or under a load (`bits64[UnwindReturnReg]`). An assignment `R1 = UnwindReturnReg;` panics the same way, with or without `-g`.

**When the panic fires.** It fires where the rewritten expression is forced. The x86 NCG's conversion of `CmmUnwind` into an `UNWIND` pseudo-instruction ([lines 298--305][b13] of `GHC.CmmToAsm.X86.CodeGen`) does not force it: on x86-64 with `-ddump-asm`, the assembly of every procedure is dumped before the panic. As read in the code, the first forcing is the writing of the DWARF sections after the last procedure, in `finishNativeGen` ([lines 231--238][e8] of `GHC.CmmToAsm`), unless a dump that prints the expression comes first: `-ddump-opt-cmm` and `-ddump-debug` panic the same way on x86-64. GHC prints no rule for the statement, and on x86-64 the `.s` file it leaves is truncated, empty for a module of a few procedures. On AArch64, whose NCG drops `CmmUnwind`, `-g -S` exits 0 and `-g -S -ddump-opt-cmm` panics the same way; on x86-64, `-g -fllvm -S` exits 0.

**Documentation.** The comment above `get_GlobalReg_addr` ([lines 125--132][e4]) reads:

```haskell
-- | We map STG registers onto appropriate CmmExprs.  Either they map
-- to real machine registers or stored as offsets from BaseReg.  Given
-- a GlobalReg, get_GlobalReg_addr always produces the
-- register table address for it.
```

As read in the code, for `UnwindReturnReg`, `MachSp` and `PicBaseReg`, which have no slot in the register table, the function panics in `baseRegOffset` instead.

### Reach

As read in the code, nothing GHC compiles reaches any of the four defects, the RTS included. Every NCG but x86's, the LLVM back end and the C back end drop `CmmUnwind` nodes. The tree's own producers of unwind expressions name `Sp` or `MachSp` only: `GHC.Cmm.LayoutStack` adds `CmmUnwind` nodes for `Sp` ([lines 888--902][b9]), `addSpUnwindings` in `GHC.CmmToAsm.X86.CodeGen` adds `MachSp` as a `UwReg`, never a load ([lines 220--229][b10]), and the CIE's initial table holds `Sp` alone ([lines 225--226][b12] of `GHC.CmmToAsm.Dwarf`). The Cmm parser's `unwind` statement takes any global register ([lines 758--766][b8] of `GHC.Cmm.Parser`), but the tree's `unwind` statements for a register other than `Sp` are the two in `rts/StgStartup.cmm` ([lines 72--75][b11]). They are for `UnwindReturnReg`, which `dwarfReturnRegNo` maps, and give a label on x86-64 and an undefined value elsewhere; no `unwind` statement of the tree names `UnwindReturnReg` on the right. `git grep UnwindReturnReg` finds it otherwise only in `GHC.Cmm.Reg`, which declares and prints it, the lexer, `dwarfGlobalRegNo` and `baseRegOffset`. Compiles under `-g` of the RTS's Cmm for x86-64 and i386 and of testsuite modules for x86-64 showed none of the four either. Hand-written Cmm, in a `.cmm` file or a package's `cmm-sources`, reaches each.

### Consequence

A debugger or unwinder that follows a rule of the first defect takes the register's value in the previous frame from the word at CFA - wordSize * o; for `UnwindReturnReg` that value is the return address, so the backtrace continues from a wrong address. One that follows a rule of the second defect takes the previous frame's `rax` or `eax` from the word the statement names, though that word is not a saved `rax` (the procedure uses `rax` as a scratch register) and the statement's own register, `R7`, is no DWARF register. gdb 15.1 on x86-64 does both, for `f` and for `UnwindReturnReg` with the first defect and for `g` with the second (the run under `Steps to reproduce`). On i386 and for other debuggers and unwinders nothing was run: there this follows from DWARF 5 (sections 6.4.1 and 6.4.2.3) and the decodes in the tables below.

## Steps to reproduce

`A.cmm`, a procedure for each of the first two defects:

```
f ()
{
    unwind R1 = bits64[Sp + 8];
    R1 = bits64[Sp + 8];
    jump bits64[Sp] [R1];
}

g ()
{
    unwind R7 = bits64[Sp - 8];
    R7 = bits64[Sp - 8];
    jump bits64[Sp] [R7];
}
```

```
ghc -g -S A.cmm
as A.s -o A.o
objdump -d A.o | grep -E '>:|mov'
objdump --dwarf=frames A.o | sed -n '/FDE/,$p' | grep -E 'FDE|offset'
readelf -wF A.o | sed -n '/FDE/,$p'
```

```
0000000000000000 <f>:
   0:	48 8b 5d 08          	mov    0x8(%rbp),%rbx
0000000000000008 <g>:
   8:	48 8b 45 f8          	mov    -0x8(%rbp),%rax
   c:	49 89 45 30          	mov    %rax,0x30(%r13)
00000018 0000000000000024 00000000 FDE cie=00000000 pc=0000000000000000..0000000000000007
  DW_CFA_offset_extended_sf: r3 (rbx) at cfa-64
00000040 0000000000000024 00000000 FDE cie=00000000 pc=0000000000000008..0000000000000013
  DW_CFA_offset: r0 (rax) at cfa-8
00000018 0000000000000024 00000000 FDE cie=00000000 pc=0000000000000000..0000000000000007
   LOC           CFA      rbx   rbp   rsp   ra    
0000000000000000 rbp+0    u     v+0   s     c+0   
0000000000000000 rbp+0    c-64  v+0   s     c+0   

00000040 0000000000000024 00000000 FDE cie=00000000 pc=0000000000000008..0000000000000013
   LOC           CFA      rax   rbp   rsp   ra    
0000000000000008 rbp+0    u     v+0   s     c+0   
0000000000000008 rbp+0    c-8   v+0   s     c+0   
```

`Sp` is `rbp`, `R1` is `rbx` (DWARF register 3) and `BaseReg` is `r13`. In `f`, the FDE holds `17 3 8` after its `DW_CFA_set_loc` (`DW_CFA_offset_extended_sf`, register 3, operand 8), and the code loads `R1` from `0x8(%rbp)`, CFA + 8, not CFA - 64. In `g`, the offset is in the expected case and right, but the rule is for register 0, while the code stores `R7` at `0x30(%r13)` in the register table and uses `rax` as a scratch register.

More statements follow, each decoded by `readelf -wF`, `objdump --dwarf=frames` and `llvm-dwarfdump-18 --debug-frame`. Their programs begin with `R2 = 0;` and pass `R2` to the jump, so that the rows lie after the FDE's start: `llvm-dwarfdump-18` builds no rows from an FDE whose first instruction is a `DW_CFA_set_loc` to its own start (#28222 section 1.5). For i386, `bits32` and offsets of 4 replace `bits64` and 8.

The first defect, where the last column is the address of the word the `unwind` statement names, as the code's load of it into `R1` shows (`R1` is `esi`, register 6, on i386):

| target | `unwind` | bytes | `readelf -wF` | `objdump --dwarf=frames` | `llvm-dwarfdump-18` | load |
|---|---|---|---|---|---|---|
| x86-64 | `R1 = bits64[Sp + 8]` | `17 3 8` | `rbx c-64` | `r3 (rbx) at cfa-64` | `RBX=[CFA-64]` | `0x8(%rbp)` |
| x86-64 | `UnwindReturnReg = bits64[Sp + 16]` | `17 16 16` | `ra c-128` | `r16 (rip) at cfa-128` | `RIP=[CFA-128]` | `0x10(%rbp)` |
| x86-64 | `R1 = bits64[Sp - 2]` | `17 3 126` | `rbx c+16` | `r3 (rbx) at cfa+16` | `RBX=[CFA+16]` | `-0x2(%rbp)` |
| x86-64 | `R1 = bits64[Sp + 0]` | `17 3 0` | `rbx c+0` | `r3 (rbx) at cfa+0` | `RBX=[CFA]` | `0x0(%rbp)` |
| x86-64, expected case | `R1 = bits64[Sp - 8]` | `131 1` | `rbx c-8` | `r3 (rbx) at cfa-8` | `RBX=[CFA-8]` | `-0x8(%rbp)` |
| i386 | `R1 = bits32[Sp + 4]` | `17 6 4` | `esi c-16` | `r6 (esi) at cfa-16` | `ESI=[CFA-16]` | `0x4(%ebp)` |
| i386 | `UnwindReturnReg = bits32[Sp + 8]` | `17 8 8` | `ra c-32` | `r8 (eip) at cfa-32` | `EIP=[CFA-32]` | `0x8(%ebp)` |
| i386, expected case | `R1 = bits32[Sp - 4]` | `134 1` | `esi c-4` | `r6 (esi) at cfa-4` | `ESI=[CFA-4]` | `-0x4(%ebp)` |

In each row the CFA is the current `Sp`, so the register is at CFA + o; the three tools place it there in the expected case and at o = 0, and at CFA - wordSize * o in the others. The operand 126 is -2 as a signed LEB128.

The second defect, one row a clause of `pprSetUnwind` or `pprUndefUnwind`, with `R7` in the register table at `0x30(%r13)` on x86-64, as the code's stores show:

| target | `unwind` | clause | `readelf -wF` | `objdump --dwarf=frames` | `llvm-dwarfdump-18` |
|---|---|---|---|---|---|
| x86-64 | `R7 = bits64[Sp - 8]` | expected case | `rax c-8` | `DW_CFA_offset: r0 (rax) at cfa-8` | `RAX=[CFA-8]` |
| x86-64 | `R7 = bits64[Sp + 8]` | `otherwise`, both defects | `rax c-64` | `DW_CFA_offset_extended_sf: r0 (rax) at cfa-64` | `RAX=[CFA-64]` |
| x86-64 | `R7 = R7` | `DW_CFA_expression` | `rax exp` | `DW_CFA_expression: r0 (rax) (DW_OP_breg13 (r13): 48)` | `RAX=[DW_OP_breg13 R13+48]` |
| x86-64 | `R7 = Sp + 8` | `DW_CFA_val_expression` | `rax vexp` | `DW_CFA_val_expression: r0 (rax) (DW_OP_call_frame_cfa; DW_OP_lit8; DW_OP_plus)` | `RAX=DW_OP_call_frame_cfa, DW_OP_lit8, DW_OP_plus` |
| x86-64 | `R7 = bits64[Sp - 8]`, later `R7 = return` | `pprUndefUnwind` | `rax c-8`, then `rax u` | `DW_CFA_undefined: r0 (rax)` | `RAX=undefined` |
| i386 | `R7 = bits32[Sp - 4]` | expected case | `eax c-4` | `DW_CFA_offset: r0 (eax) at cfa-4` | `EAX=[CFA-4]` |
| i386 | `R2 = bits32[Sp - 4]` | expected case | `eax c-4` | `DW_CFA_offset: r0 (eax) at cfa-4` | `EAX=[CFA-4]` |

`unwind HpLim = bits64[Sp - 8]` on x86-64 gives `DW_CFA_offset: r0 (rax) at cfa-8` too.

The first two defects under gdb 15.1 on x86-64. The harness `H.s` fills 64 words at `stk` with their indices, sets `Sp` to word 32 and the register table pointer `r13` to `stk`, stores at `Sp` the address of `stop`, the target of the procedures' jump, and jumps to `proc`:

```
    .globl _start
_start:
    lea stk(%rip), %rdi
    xor %ecx, %ecx
1:  mov %rcx, (%rdi,%rcx,8)
    inc %rcx
    cmp $64, %rcx
    jne 1b
    mov %rdi, %r13
    lea 256(%rdi), %rbp
    lea stop(%rip), %rax
    mov %rax, (%rbp)
    jmp proc
stop:
    int3
    .bss
stk:
    .skip 512
```

```
as H.s -o H.o
ld -z noexecstack --defsym proc=f -o prog.f H.o A.o
gdb -batch -ex 'break *f+4' -ex run -ex up -ex 'info registers rbx' prog.f
ld -z noexecstack --defsym proc=g -o prog.g H.o A.o
gdb -batch -ex 'break *g+8' -ex run -ex up -ex 'info registers rax' prog.g
```

The breakpoints are at the `jmp` that follows the last `mov` of each procedure in the `objdump -d` listing above, after the load of `R1` and the store of `R7`. `up` selects the caller's frame, where gdb has applied the rule of the procedure's FDE. For `f` it gives `rbx` the value 0x18 (24), the word at CFA - 64 (the CFA is `Sp`, word 32), not 33, the word at `Sp + 8` that `f` loaded into `R1`. For `g` it gives `rax` the value 0x1f (31), the word at CFA - 8, the word that `g` stored as `R7`. With `f`'s `unwind R1 = bits64[Sp + 8];` replaced by `unwind UnwindReturnReg = bits64[Sp + 16];`, the commands for `f` with `-ex bt` in place of `-ex up -ex 'info registers rbx'`, after rebuilding `A.o` and `prog.f`, show frame 1 at the address 0x10, word 16, the word at CFA - 128, not at the address of `stop`, which the word at `Sp` holds.

The third defect, with a compiler for i386, `X.cmm`:

```
h ()
{
    unwind XMM1 = bits32[Sp - 4];
    jump bits32[Sp] [R1];
}
```

```
i386-linux-gnu-ghc -g -S X.cmm; echo $?
```

```
panic! (the 'impossible' happened)
  GHC version 10.1.20261130:
	dwarfRegNo: Unsupported platform or unknown register!

Please report this as a GHC bug:  https://www.haskell.org/ghc/reportabug

1
```

Without `-g`, `i386-linux-gnu-ghc -S X.cmm` exits 0. `YMM1`, `ZMM1` and `XMM4` give the same panic. With `bits64` and `Sp - 8`, x86-64 compiles the same statements, giving `DW_CFA_offset: r18 (xmm1) at cfa-8` for `XMM1`, `YMM1` and `ZMM1`, and `DW_CFA_offset: r21 (xmm4) at cfa-8` for `XMM4`.

The fourth defect, `U.cmm`:

```
u ()
{
    unwind R1 = UnwindReturnReg;
    jump bits64[Sp] [R1];
}
```

```
ghc -g -S U.cmm; echo $?
ghc -S U.cmm; echo $?
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261130:
	GHC.StgToCmm.CgUtils.baseRegOffset:UnwindReturnReg

Please report this as a GHC bug:  https://www.haskell.org/ghc/reportabug

1
0
```

With `bits32` in place of `bits64`, `i386-linux-gnu-ghc -g -S U.cmm` panics the same way, and so do GHC 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 on x86-64, each exiting 0 without `-g`.

## Expected behavior

Each of the four is a proposal, argued from the code.

**1. Unfactored offset.** The rule would place the register at CFA + o, the word the `unwind` statement names. For `o` a multiple of the word size the `otherwise` case would write the operand `o / -wordSize`, the factored offset that the expected case writes in the unsigned form of `DW_CFA_offset` for `o < 0`; for `o = 8` on x86-64 it is -1, the byte 127. For any other `o` no factored operand can say CFA + o, and the `otherwise` case would write a `DW_CFA_expression` whose expression `DW_OP_consts o; DW_OP_plus` computes CFA + o, as DWARF 5 (section 6.4.2.3) pushes the CFA on the stack before the expression runs. Such an `o` cannot be left to the next clause of `pprSetUnwind` ([lines 487--490][b3]) as it is. That clause writes `DW_CFA_expression` for any other load, but through `pprUnwindExpr plat True`, which writes `Sp` as `DW_OP_call_frame_cfa` ([lines 513--517][b6]): `unwind R1 = bits64[bits64[Sp]]` gives `DW_CFA_expression: r3 (rbx) (DW_OP_call_frame_cfa; DW_OP_deref)` in `objdump --dwarf=frames`. DWARF 5 (section 6.4.2) calls `DW_OP_call_frame_cfa` not meaningful in a `DW_CFA_expression`, its use being circular.

The assembly above, with `f`'s operand byte replaced by 127, gives `rbx` at CFA + 8:

```
sed -z 's/\t\.byte 17\n\t\.byte 3\n\t\.byte 8\n/\t.byte 17\n\t.byte 3\n\t.byte 127\n/' A.s > A-fix.s
as A-fix.s -o A-fix.o
readelf -wF A-fix.o | sed -n '/FDE/,$p' | head -4
```

```
00000018 0000000000000024 00000000 FDE cie=00000000 pc=0000000000000000..0000000000000007
   LOC           CFA      rbx   rbp   rsp   ra    
0000000000000000 rbp+0    u     v+0   s     c+0   
0000000000000000 rbp+0    c+8   v+0   s     c+0   
```

In the gdb harness above, `f` with the operand byte 127 gives `rbx` the value 0x21 (33), the word at `Sp + 8`. With `Sp + 4` in both statements of `f`, GHC's rule `17 3 4` gives `rbx` the value 0x1c (28), the word at CFA - 32; the bytes `16 3 3 17 4 34` in its place (`DW_CFA_expression`, register 3, a block of three bytes: `DW_OP_consts 4`, `DW_OP_plus`) make `objdump --dwarf=frames` decode `DW_CFA_expression: r3 (rbx) (DW_OP_consts: 4; DW_OP_plus)` and gdb give `rbx` the eight bytes at `Sp + 4`, 0x2100000000.

**2. Register 0.** A global register with no machine register has no DWARF register number, so no rule of `.debug_frame` can be for it, and none can name `rax` or `eax` for it, which are no global register's machine register on these targets. `dwarfGlobalRegNo` would return no number for such a register, and `pprSetUnwind` and `pprUndefUnwind` would leave its rule out, or the compiler would reject the `unwind` statement with an error naming the register. Expressions need no change, `fixStgRegisters` having turned a register with a slot into a load from the register table.

**3. i386 vector registers.** `dwarfRegNo` would give `xmm0` to `xmm3` on i386 their DWARF numbers, those GNU as writes for them (21 for `%xmm0` and 24 for `%xmm3` in `.cfi_offset`), so that `unwind XMM1 = bits32[Sp - 4]` compiles under `-g` as it does on x86-64; and a register that `dwarfRegNo` cannot number would give a compile error naming it rather than this panic.

**4. `UnwindReturnReg` on the right.** The haddock of `UnwindReturnReg` in `GHC.Cmm.Reg` ([lines 247--249][e7]) calls it "A dummy register used to indicate to the stack unwinder where a routine would return to", and `dwarfGlobalRegNo` maps it to the return-address column ([lines 449--452][c1]): it names the register a rule is for and has no value that a Cmm expression can read. So the Cmm parser would reject `UnwindReturnReg` wherever an expression reads it, on the right-hand side of an `unwind` statement and of an assignment, with or without `-g`, with an error naming the register, rather than leave it to `baseRegOffset`'s panic; the left-hand side of an `unwind` statement stays as it is.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; for i386 Linux and, for the fourth defect, AArch64 Linux, it was run with a libdir whose target description names that target, to assembly only; for the fourth defect also GHC 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 on x86-64 Linux; GNU binutils 2.42, LLVM 18.1.3's `llvm-dwarfdump` and gdb 15.1.
* **Releases**, as read in the history and the code of each release's tag: `pprSetUnwind`'s `otherwise` case has written the same operands, and `dwarfGlobalRegNo` has returned 0 for a register with no machine register, since edd6d67684 (2014), which 7.10.1 is the first release to contain; 7.10.1 already parsed `unwind R1 = ...`. So the first two defects are in every release since 7.10.1, but for `UnwindReturnReg` since 8.0.1, the first release whose Cmm lexer has that token ([line 126][e6] of `GHC.Cmm.Lexer`, 159a1a2b75, 2015). In 7.10.1 to 8.0.2, the releases before 3eb737ee3f (2017), they are reached by an `unwind` statement at the start of a block alone. The third defect is in every release since 9.12.1, the first to contain 10e431ef6f (2024), which lets a `.cmm` file name `XMM1`, `YMM1` and `ZMM1`. The fourth defect's token and `baseRegOffset`'s case for it are in every release since 8.0.1, the first to contain 159a1a2b75. No release was run for the first three defects, and none of 8.0.1 to 9.4 for the fourth.

Optional:

* Operating System: Linux
* System Architecture: x86_64, i386

[b1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L454-456
[b2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L479-486
[b3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L487-490
[b4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L329-331
[b5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L465-476
[b6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L513-517
[b7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/DebugBlock.hs#L554-557
[b8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Parser.y#L758-766
[b9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/LayoutStack.hs#L888-902
[b10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L220-229
[b11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/StgStartup.cmm#L72-75
[b12]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf.hs#L225-226
[b13]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L298-305
[c1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L449-452
[c2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/x86.h#L93-154
[c3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/x86.h#L19-62
[c4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/CgUtils.hs#L158-210
[c5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L518-520
[c6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L532-536
[c7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L491-494
[c8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/CgUtils.hs#L50-114
[d1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L196-245
[d2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/CodeGen.Platform.h#L843-902
[d3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/x86.h#L41-54
[d4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Regs.hs#L313-316
[d5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L196
[e1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Monad.hs#L722-726
[e2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L458-459
[e3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/CgUtils.hs#L175-194
[e4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/CgUtils.hs#L125-132
[e5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/CgUtils.hs#L114
[e6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Lexer.x#L126
[e7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Reg.hs#L247-249
[e8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L231-238

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
