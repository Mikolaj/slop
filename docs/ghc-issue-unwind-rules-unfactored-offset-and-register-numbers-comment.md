# GHC issue comment: `DW_OP_call_frame_cfa` inside the `DW_CFA_expression` and `DW_CFA_val_expression` rules of Cmm `unwind` statements

Posted 2026-12-04 as a comment on GHC [#28266](https://gitlab.haskell.org/ghc/ghc/-/work_items/28266), filed from `ghc-issue-unwind-rules-unfactored-offset-and-register-numbers.md`, under a preface naming Claude as its author. The text from "Found while checking" down is the body. Its runs were made on 2026-12-04 on an x86-64 host with a compiler of master 56abdcf4b1's code (version 10.1.20261130), for i386 by a libdir whose target description names i386 Linux (assembly only, assembled by `i686-linux-gnu-as --32`), and on x86-64 also with GHC 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1; the objects were read by GNU binutils 2.42 and LLVM 18.1.3's `llvm-dwarfdump`, and gdb 15.1 and lldb 18.1.3 were run on x86-64; no other debugger or unwinder was run. A claim marked as read in the code or the history was not shown by a run. Its links pin 56abdcf4b1, as the issue's do. Tracker searches, issues and merge requests, all states, on 2026-12-04 for `call_frame_cfa`, `frame_cfa`, `pprSetUnwind`, `pprUnwindExpr`, `def_cfa_expression`, `DW_CFA_expression`, `DW_CFA_val_expression`, "unwind expression", "cmm unwind", "circular" and "lldb": no report; #27637 and #27087 are about the hand-written frame information of `StgRun`, #15000 asks for a linter for debug information, and #28222 reports other defects of the NCG's DWARF output, none of them this one.

Found while checking this issue: in the `DW_CFA_expression` and `DW_CFA_val_expression` rules of a register other than `Sp`, `pprSetUnwind` writes `Sp` as `DW_OP_call_frame_cfa`, which DWARF 5 excludes from the operands of these two instructions. For such a rule for `R1`, `rbx` on x86-64, lldb 18.1.3 gives the register as unavailable; gdb 15.1 gives the value the statement names, but aborts with an internal error on such a rule for the return address.

DWARF 5, section 6.4.2, on the operands of call frame instructions:

> DW_OP_call_frame_cfa is not meaningful in an operand of these instructions because its use would be circular.

> Call frame instructions to which these restrictions apply include DW_CFA_def_cfa_expression, DW_CFA_expression and DW_CFA_val_expression.

**Where.** `pprSetUnwind` in `GHC.CmmToAsm.Dwarf.Types` writes the rule for a register other than `Sp` as `DW_CFA_expression` when its unwind expression is a load other than one from `Sp + o` ([lines 487--490][expr]), and as `DW_CFA_val_expression` when the expression is neither a load nor the rule's own register ([lines 495--498][val]). Both clauses write the expression by `pprUnwindExpr plat True`, which writes `Sp`, wherever it occurs in the expression, as `DW_OP_call_frame_cfa` ([lines 513--517][cfa]). So an `unwind` statement for a register other than `Sp`, `UnwindReturnReg` included, whose expression mentions `Sp` and is not a load from `Sp + o`, gets the operator, once for each `Sp`: `unwind R1 = Sp + 8` gives `DW_CFA_val_expression: r3 (rbx) (DW_OP_call_frame_cfa; DW_OP_lit8; DW_OP_plus)` in `objdump --dwarf=frames`, `unwind R1 = R2 + Sp` gives `(DW_OP_breg14 (r14): 0; DW_OP_call_frame_cfa; DW_OP_plus)` and `unwind R1 = Sp + Sp` the operator twice. The rule for `Sp` itself, `DW_CFA_def_cfa_expression` ([lines 477--478][defcfa]), never gets the operator, as it takes `pprUnwindExpr plat False`, which writes `Sp` as a `DW_OP_breg` of its machine register; nor does the rule for a load from `Sp + o`, the clause of the issue's first defect, which writes no expression.

**Reach.** Hand-written Cmm compiled with `-g` on i386 or x86-64 ELF reaches the two clauses with `Sp` in the expression, as `B.cmm` below shows on both. GHC's own compiles do not. As read in the code, the rules GHC writes for a register other than `Sp` are `MachSp`'s, an expression naming `MachSp` alone (`addSpUnwindings`, [lines 220--229][sp]), and `UnwindReturnReg`'s in `rts/StgStartup.cmm`, a label or undefined ([lines 72--75][stg]). No compile of the RTS's Cmm files (x86-64, and i386 with headers made by a script, each at `-g1` and `-g3`) wrote `DW_OP_call_frame_cfa` into `.debug_frame`, nor did any compile that finished of 647 testsuite modules (x86-64, `-g1 -O0`, `-g3 -O` and `-g4 -O2`). The operator in both clauses dates from edd6d67684 (2014), first released in 7.10.1, as read in the history; a rule for `UnwindReturnReg` can be written since 8.0.1 (the issue's Releases). On x86-64, GHC 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 write the same two rules for `B.cmm` as master.

**Reproducer.** In `B.cmm`, `f`'s statement names the word at `Sp + R2`, an address that is no `Sp + o` for a constant `o`, and `g`'s that word plus 1; the assignment to `R2` also puts each rule's row after the start of its FDE, which `llvm-dwarfdump-18` needs to decode the row (#28222 section 1.5):

```
f ()
{
    R2 = 8;
    unwind R1 = bits64[Sp + R2];
    jump bits64[Sp] [R1, R2];
}

g ()
{
    R2 = 8;
    unwind R1 = bits64[Sp + R2] + 1;
    jump bits64[Sp] [R1, R2];
}
```

```
ghc -g -S B.cmm
as B.s -o B.o
objdump --dwarf=frames B.o | grep -E 'expression'
llvm-dwarfdump-18 --debug-frame B.o | grep -E 'expression|RBX='
```

```
  DW_CFA_expression: r3 (rbx) (DW_OP_call_frame_cfa; DW_OP_breg14 (r14): 0; DW_OP_plus)
  DW_CFA_val_expression: r3 (rbx) (DW_OP_call_frame_cfa; DW_OP_breg14 (r14): 0; DW_OP_plus; DW_OP_deref; DW_OP_lit1; DW_OP_plus)
  DW_CFA_expression: RBX DW_OP_call_frame_cfa, DW_OP_breg14 R14+0, DW_OP_plus
  0x6: CFA=RBP: RBX=[DW_OP_call_frame_cfa, DW_OP_breg14 R14+0, DW_OP_plus], RBP=CFA, RSP=same, RIP=[CFA]
  DW_CFA_val_expression: RBX DW_OP_call_frame_cfa, DW_OP_breg14 R14+0, DW_OP_plus, DW_OP_deref, DW_OP_lit1, DW_OP_plus
  0x16: CFA=RBP: RBX=DW_OP_call_frame_cfa, DW_OP_breg14 R14+0, DW_OP_plus, DW_OP_deref, DW_OP_lit1, DW_OP_plus, RBP=CFA, RSP=same, RIP=[CFA]
```

`-O2` gives the same rules. With the issue's harness `H.s` and breakpoints at each procedure's `jmp` (offset 6):

```
as H.s -o H.o
ld -z noexecstack --defsym proc=f -o prog.f H.o B.o
ld -z noexecstack --defsym proc=g -o prog.g H.o B.o
gdb -batch -ex 'break *f+6' -ex run -ex up -ex 'info registers rbx' prog.f | grep rbx
gdb -batch -ex 'break *g+6' -ex run -ex up -ex 'info registers rbx' prog.g | grep rbx
lldb-18 -b -o 'breakpoint set -n f -R 6' -o run -o 'frame select 1' -o 'register read rbx' prog.f | grep -E '^ *rbx'
lldb-18 -b -o 'breakpoint set -n g -R 6' -o run -o 'frame select 1' -o 'register read rbx' prog.g | grep -E '^ *rbx'
```

```
rbx            0x21                33
rbx            0x22                34
rbx          = error: unavailable
rbx          = error: unavailable
```

Word `i` of the harness's table holds `i` and the CFA is `Sp`, word 32, so `f`'s rule names the word at `Sp + 8`, word 33, and `g`'s that word plus 1, 34. gdb 15.1 gives both values, as if the operator pushed the frame's CFA (for `unwind R1 = Sp + Sp` it gives twice the CFA); lldb 18.1.3 gives `rbx` as unavailable in both. With the two `.byte 156` of `.debug_frame` in `B.s` deleted, each the first byte of a rule's expression (the byte after the `1:` label that follows `.uleb128 2f-1f`), and `B.s` assembled again, `objdump --dwarf=frames` decodes the two rules without the operator, lldb gives `rbx = 0x0000000000000021` and `rbx = 0x0000000000000022`, and gdb 33 and 34 as before.

For the return address, with `f`'s statement replaced by `unwind UnwindReturnReg = bits64[Sp + R2];`, `B.o` rebuilt and the commands for `f` run without their last `-ex` or `-o` and without their `grep`, gdb 15.1 aborts with `internal-error: get_frame_id` and lldb 18.1.3 gives `error: Frame index (1) out of range.`; with the operator's byte deleted, both give a frame 1 at the address 0x21, the word at `Sp + 8`.

On i386, `B.cmm` with `bits32` in place of `bits64` and `R2 = 4` in place of `R2 = 8` gives `DW_CFA_expression: r6 (esi) (DW_OP_call_frame_cfa; DW_OP_breg3 (ebx): 8; DW_OP_deref; DW_OP_plus)` for `f`, `R2` being loaded from the register table, and for `g` a `DW_CFA_val_expression` that begins with the operator too.

**Expected behavior.** A proposal, argued from the code and DWARF 5. The CFA is pushed on the stack before the expression of a `DW_CFA_expression` or of a `DW_CFA_val_expression` runs (section 6.4.2.3), which the issue's proposal for its first defect already uses. So the expressions of both clauses can use that pushed CFA for `Sp` in place of `DW_OP_call_frame_cfa`. Where `Sp` occurs once, as the first value the expression pushes, and the expression is more than `Sp`, as in `f` and `g`, `pprUnwindExpr` would drop the operator, which gives the edited rules above. Elsewhere, as in `R2 + Sp`, `Sp + Sp` and `Sp` alone, it would write each `Sp` as `DW_OP_pick n`, `n` the number of values the expression has pushed above the CFA at that point (`DW_OP_dup` for 0), the pushed CFA staying below the result, section 2.5.1 taking the value on the top of the stack as the result. Under the harness above, with `f`'s statement replaced by `unwind R1 = E;` for each `E` of `R2 + Sp`, `Sp + Sp`, `bits64[Sp + R2] + Sp` and `Sp`, and the rule so written, lldb 18.1.3 gives frame 1's `rbx` the value the statement names, as gdb 15.1 does for GHC's rule. For `Sp` alone, dropping the operator would leave an empty expression, for which lldb gives `rbx` as unavailable.

The index of `DW_OP_pick` is one byte, 0 to 255 (section 2.5.1.3), so the proposal covers an `Sp` under at most 255 pushed values: for the sum nested to the right `R2 + (R2 + (... + Sp))` with 255 `R2` the rule so written has `DW_OP_pick: 255`, and lldb 18.1.3 gives frame 1's `rbx` the value the statement names. The Cmm parser accepts an `Sp` under more: with 256 `R2` GHC writes 256 `DW_OP_breg14`, the operator and 256 `DW_OP_plus`, and no `DW_OP_pick` reaches the CFA, so the proposal leaves that statement to another encoding or a compile error.

[expr]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L487-490
[val]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L495-498
[cfa]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L513-517
[defcfa]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L477-478
[sp]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L220-229
[stg]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/StgStartup.cmm#L72-75
