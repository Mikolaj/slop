# GHC issue: NCG: bugs that have no issue of their own

Filed as GHC [#28222](https://gitlab.haskell.org/ghc/ghc/-/work_items/28222) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **NCG: bugs that have no issue of their own**. The body rests on a reading of master 56bb91d95f's code, on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for i386, AArch64, 32-bit and 64-bit PowerPC, RISC-V 64, LoongArch 64, wasm32, x86-64 Darwin and x86-64 Windows, on runs of the released compilers 9.6.7 to 9.14.1 that sections 1.1, 1.2, 1.3, 1.8, 1.9, 1.10, 1.11, 2.10 and 2.18 name, and on runs of the debuggers gdb 15.1 and lldb-18 on x86-64 programs where a section says so. Sections 2.8, 2.9 and 2.13 rest also on a reading of !16891's diff and on runs of a compiler built from ddf1dcfe06, which differs from its tip 49d347d753 in comments alone, on the same host. Output for those other targets was assembled where a section says so, with GNU as 2.42, clang-18 or `llvm-mc-18`, and inspected with `nm`, `objdump`, `llvm-objdump-18`, `readelf` or `llvm-dwarfdump-18`. Only sections 3.7 and 4.5 link such output into shared libraries, by GNU ld for i386, RISC-V 64 and LoongArch 64 and by GNU gold for i386; no compiler built for them was used. A section whose reproducer says "None known" rests on the code alone, and a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-28 and 2026-11-29, issues and merge requests, all states, for each bug's functions and the words of its symptom: no issue reports any of the bugs as its section states it, and sections 1.7, 1.8, 1.9, 1.10, 1.11, 2.2, 2.3, 2.4, 2.9, 2.10, 2.11, 2.14, 2.17, 2.18, 3.1, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 4.1, 4.3, 4.4, 4.5, 4.6 and 4.7 name the reports that touch them. Two closed PowerPC issues, #7598 and #7830, report an assembler's "operand out of range" like that of section 3.3, their causes not being examined. #28127 states some of the bugs' symptoms, which the sections concerned say.

## Summary

The bugs below are in GHC's native code generator. Each holds at master 56bb91d95f, and none has an issue of its own.

**Contents**

* **1.** [Panics, toolchain errors, wrong results, crashes or wrong debugger output on x86-64 or AArch64, from Haskell code](#1-panics-toolchain-errors-wrong-results-crashes-or-wrong-debugger-output-on-x86-64-or-aarch64-from-haskell-code)
  * 1.1. [Under `-g`, a procedure whose entry block holds only meta instructions gets no DWARF from GHC, with every block and procedure nested under it, through `cmmDebugLink`](#11-under--g-a-procedure-whose-entry-block-holds-only-meta-instructions-gets-no-dwarf-from-ghc-with-every-block-and-procedure-nested-under-it-through-cmmdebuglink)
  * 1.2. [A malformed `-fblock-layout-weights` panics in `parseWeights`, or where the NCG first uses a weight whose value does not parse](#12-a-malformed--fblock-layout-weights-panics-in-parseweights-or-where-the-ncg-first-uses-a-weight-whose-value-does-not-parse)
  * 1.3. [Under `-g`, the frame description entry of a procedure of several blocks ends after its first block, through `procToFrame` and `pprFrameProc`](#13-under--g-the-frame-description-entry-of-a-procedure-of-several-blocks-ends-after-its-first-block-through-proctoframe-and-pprframeproc)
  * 1.4. [i386 and x86-64 on ELF: under `-g`, `addDefaultUnwindings` gives the rows around a C call the CIE's initial rule for Sp, `Sp+0`](#14-i386-and-x86-64-on-elf-under--g-adddefaultunwindings-gives-the-rows-around-a-c-call-the-cies-initial-rule-for-sp-sp0)
  * 1.5. [i386 and x86-64 on ELF: under `-g`, `pprFrameBlock` opens a frame description entry with a `DW_CFA_set_loc` to its own initial location, which `llvm-dwarfdump` rejects](#15-i386-and-x86-64-on-elf-under--g-pprframeblock-opens-a-frame-description-entry-with-a-dw_cfa_set_loc-to-its-own-initial-location-which-llvm-dwarfdump-rejects)
  * 1.6. [The linear allocator's `regAlloc` compares a count of spill slots with the highest slot number, adding stack to a procedure whose spills fit the preallocated area](#16-the-linear-allocators-regalloc-compares-a-count-of-spill-slots-with-the-highest-slot-number-adding-stack-to-a-procedure-whose-spills-fit-the-preallocated-area)
  * 1.7. [`-fproc-alignment` is not checked, so a value that is not a power of 2 or is over 512 panics in `mkAlignment`](#17--fproc-alignment-is-not-checked-so-a-value-that-is-not-a-power-of-2-or-is-over-512-panics-in-mkalignment)
  * 1.8. [DWARF: every subprogram DIE's `DW_AT_linkage_name` is its entry block's label in C style, `_blk_<unique>`, which no object defines, and its `DW_AT_external` is 0, so gdb names and lists each Haskell function by a name that is no symbol](#18-dwarf-every-subprogram-dies-dw_at_linkage_name-is-its-entry-blocks-label-in-c-style-_blk_unique-which-no-object-defines-and-its-dw_at_external-is-0-so-gdb-names-and-lists-each-haskell-function-by-a-name-that-is-no-symbol)
  * 1.9. [DWARF: a subprogram DIE's `DW_AT_low_pc` is the procedure's entry minus 1, inside its info table, so a gdb breakpoint on the function overwrites the table's last byte, and the program crashes in the garbage collector or takes a wrong branch](#19-dwarf-a-subprogram-dies-dw_at_low_pc-is-the-procedures-entry-minus-1-inside-its-info-table-so-a-gdb-breakpoint-on-the-function-overwrites-the-tables-last-byte-and-the-program-crashes-in-the-garbage-collector-or-takes-a-wrong-branch)
  * 1.10. [i386 and x86-64: `pprFormatOpReg` prints the destination of a 256-bit or 512-bit vector square root or integer absolute value as an `xmm` register, which the assembler rejects](#110-i386-and-x86-64-pprformatopreg-prints-the-destination-of-a-256-bit-or-512-bit-vector-square-root-or-integer-absolute-value-as-an-xmm-register-which-the-assembler-rejects)
  * 1.11. [i386 and x86-64: `getRegister'` can compile a 256-bit or 512-bit vector square root or integer absolute value to SSE instructions, which the assembler rejects](#111-i386-and-x86-64-getregister-can-compile-a-256-bit-or-512-bit-vector-square-root-or-integer-absolute-value-to-sse-instructions-which-the-assembler-rejects)
* **2.** [Other effects on x86-64 or AArch64, and severe ones reached only from Cmm outside the RTS](#2-other-effects-on-x86-64-or-aarch64-and-severe-ones-reached-only-from-cmm-outside-the-rts)
  * 2.1. [Under `-g`, `-fobject-determinism` leaves the order of `.debug_info` to the unique supply, through `cmmDebugGen`'s maps keyed by `CmmTickScope`](#21-under--g--fobject-determinism-leaves-the-order-of-debug_info-to-the-unique-supply-through-cmmdebuggens-maps-keyed-by-cmmtickscope)
  * 2.2. [i386 and x86-64: under `-g` with `-fasm-shortcutting`, `build_mapping` does not shortcut a jump-only block that also holds a `LOCATION` or an `UNWIND`](#22-i386-and-x86-64-under--g-with--fasm-shortcutting-build_mapping-does-not-shortcut-a-jump-only-block-that-also-holds-a-location-or-an-unwind)
  * 2.3. [i386 and x86-64: under `-fasm-shortcutting`, `shortcutWeightMap` deletes the edge to a block shortcut to a tail call's label](#23-i386-and-x86-64-under--fasm-shortcutting-shortcutweightmap-deletes-the-edge-to-a-block-shortcut-to-a-tail-calls-label)
  * 2.4. [i386 and x86-64: under `-fasm-shortcutting`, `shortcutWeightMap` merges two edges that come to share a target and keeps only one edge's weight](#24-i386-and-x86-64-under--fasm-shortcutting-shortcutweightmap-merges-two-edges-that-come-to-share-a-target-and-keeps-only-one-edges-weight)
  * 2.5. [i386 and x86-64: under `-fcmm-static-pred`, `getCfg` tags a test of `CurrentTSO` as `HeapStackCheck`, so a loop with that test is left unpredicted](#25-i386-and-x86-64-under--fcmm-static-pred-getcfg-tags-a-test-of-currenttso-as-heapstackcheck-so-a-loop-with-that-test-is-left-unpredicted)
  * 2.6. [i386 and x86-64: under `-fcmm-static-pred`, `staticBranchPrediction` predicts a back edge taken against a `likely: False` annotation](#26-i386-and-x86-64-under--fcmm-static-pred-staticbranchprediction-predicts-a-back-edge-taken-against-a-likely-false-annotation)
  * 2.7. [i386 and x86-64: under `-fcmm-static-pred`, `ohPredicts` predicts a constructor-tag test unlikely where its true side stays in the loop](#27-i386-and-x86-64-under--fcmm-static-pred-ohpredicts-predicts-a-constructor-tag-test-unlikely-where-its-true-side-stays-in-the-loop)
  * 2.8. [i386 and x86-64: under `-fcmm-static-pred`, `ohPredicts` swaps a branch's two predictions where its true edge has been redirected to the successor with the smaller label](#28-i386-and-x86-64-under--fcmm-static-pred-ohpredicts-swaps-a-branchs-two-predictions-where-its-true-edge-has-been-redirected-to-the-successor-with-the-smaller-label)
  * 2.9. [i386 and x86-64: under `-fcmm-static-pred`, `calcFreqs` gives a loop nest weights that depend on which latch has the larger label](#29-i386-and-x86-64-under--fcmm-static-pred-calcfreqs-gives-a-loop-nest-weights-that-depend-on-which-latch-has-the-larger-label)
  * 2.10. [Under `-g`, `procToDwarf` names the subprogram DIE of a procedure with no source note by its label's unique as a decimal number](#210-under--g-proctodwarf-names-the-subprogram-die-of-a-procedure-with-no-source-note-by-its-labels-unique-as-a-decimal-number)
  * 2.11. [Under `-fregs-graph` or `-fregs-iterative`, `buildGraph` adds each instruction's whole live set as conflicts of each member, so compile time grows as the cube of the number of live values](#211-under--fregs-graph-or--fregs-iterative-buildgraph-adds-each-instructions-whole-live-set-as-conflicts-of-each-member-so-compile-time-grows-as-the-cube-of-the-number-of-live-values)
  * 2.12. [i386 and x86-64: the linear allocator's `joinToTargets` makes two identical fixup blocks for a floating-point `==` or `/=` whose two jumps to one target need fixups, the path through one of them having an extra jump](#212-i386-and-x86-64-the-linear-allocators-jointotargets-makes-two-identical-fixup-blocks-for-a-floating-point--or--whose-two-jumps-to-one-target-need-fixups-the-path-through-one-of-them-having-an-extra-jump)
  * 2.13. [The linear allocator's `expandNode` stores a value into the spill slot that already holds it, for a vreg in a register and its slot at both ends of a jump](#213-the-linear-allocators-expandnode-stores-a-value-into-the-spill-slot-that-already-holds-it-for-a-vreg-in-a-register-and-its-slot-at-both-ends-of-a-jump)
  * 2.14. [i386 and x86-64: `add_int` and `assignMem_IntCode` emit an `add` whose immediate is wider than its operand, so the assembler warns as it truncates it](#214-i386-and-x86-64-add_int-and-assignmem_intcode-emit-an-add-whose-immediate-is-wider-than-its-operand-so-the-assembler-warns-as-it-truncates-it)
  * 2.15. [x86-64: an atomic bitwise operation whose result register is the address's overwrites the address inside the `cmpxchg` loop of `genAtomicRMW`](#215-x86-64-an-atomic-bitwise-operation-whose-result-register-is-the-addresss-overwrites-the-address-inside-the-cmpxchg-loop-of-genatomicrmw)
  * 2.16. [x86-64: an atomic exchange whose result register is the address's overwrites the address before the `xchg` in `genXchg`](#216-x86-64-an-atomic-exchange-whose-result-register-is-the-addresss-overwrites-the-address-before-the-xchg-in-genxchg)
  * 2.17. [i386 and x86-64: `pprFormatOpReg` prints the register of an exchange narrower than the word at the word's width, so the assembler rejects the `xchg`](#217-i386-and-x86-64-pprformatopreg-prints-the-register-of-an-exchange-narrower-than-the-word-at-the-words-width-so-the-assembler-rejects-the-xchg)
  * 2.18. [i386 and x86-64: `condIntCode` compiles an integer comparison of two floating-point values in Cmm, which `-dcmm-lint` accepts, to a `ucomisd` read by integer conditions, so a NaN compares equal to 1.0](#218-i386-and-x86-64-condintcode-compiles-an-integer-comparison-of-two-floating-point-values-in-cmm-which--dcmm-lint-accepts-to-a-ucomisd-read-by-integer-conditions-so-a-nan-compares-equal-to-10)
  * 2.19. [AArch64: `genCondJump` compiles an integer comparison of two floating-point values in Cmm to an `fcmp` read by integer conditions, so `%lt` is true for a NaN, or to a `cbnz` on a floating-point register that the assembler rejects](#219-aarch64-gencondjump-compiles-an-integer-comparison-of-two-floating-point-values-in-cmm-to-an-fcmp-read-by-integer-conditions-so-lt-is-true-for-a-nan-or-to-a-cbnz-on-a-floating-point-register-that-the-assembler-rejects)
* **3.** [Panics, toolchain errors, wrong results, crashes or wrong debugger output on i386, PowerPC, LoongArch or wasm32, from Haskell code](#3-panics-toolchain-errors-wrong-results-crashes-or-wrong-debugger-output-on-i386-powerpc-loongarch-or-wasm32-from-haskell-code)
  * 3.1. [LoongArch 64: `getRegister'` sign-extends a sub-word operand in place, so a conditional branch on `x < x + 5` compares a sign-extended `x`, and a larger offset panics in `GHC.CmmToAsm.LA64.Ppr`](#31-loongarch-64-getregister-sign-extends-a-sub-word-operand-in-place-so-a-conditional-branch-on-x--x--5-compares-a-sign-extended-x-and-a-larger-offset-panics-in-ghccmmtoasmla64ppr)
  * 3.2. [LoongArch 64: `makeFarBranches` leaves a conditional branch beyond its reach, which LLVM's assembler rejects](#32-loongarch-64-makefarbranches-leaves-a-conditional-branch-beyond-its-reach-which-llvms-assembler-rejects)
  * 3.3. [PowerPC: `makeFarBranches` counts each instruction as one, leaving a conditional branch beyond its reach, which GNU as rejects and LLVM's assembler encodes wrapped](#33-powerpc-makefarbranches-counts-each-instruction-as-one-leaving-a-conditional-branch-beyond-its-reach-which-gnu-as-rejects-and-llvms-assembler-encodes-wrapped)
  * 3.4. [wasm32: `lower_CmmRegOff` does not truncate a sub-word register plus a literal to the register's width, so a comparison of the sum can give a wrong result](#34-wasm32-lower_cmmregoff-does-not-truncate-a-sub-word-register-plus-a-literal-to-the-registers-width-so-a-comparison-of-the-sum-can-give-a-wrong-result)
  * 3.5. [i386: a broadcast, an insert or a pack of a 64-bit integer lane panics in `getRegister'` or emits a `movq` or `pinsrq` that the assembler rejects](#35-i386-a-broadcast-an-insert-or-a-pack-of-a-64-bit-integer-lane-panics-in-getregister-or-emits-a-movq-or-pinsrq-that-the-assembler-rejects)
  * 3.6. [i386: extracting a 64-bit integer lane of a SIMD vector panics in `iselExpr64` or emits a `pextrq` that the assembler rejects](#36-i386-extracting-a-64-bit-integer-lane-of-a-simd-vector-panics-in-iselexpr64-or-emits-a-pextrq-that-the-assembler-rejects)
  * 3.7. [i386: under `-dynamic` and `-falignment-sanitisation`, `addAlignmentCheck` jumps to `stg_badAlignment_entry` by a bare label, which makes a text relocation in a shared object](#37-i386-under--dynamic-and--falignment-sanitisation-addalignmentcheck-jumps-to-stg_badalignment_entry-by-a-bare-label-which-makes-a-text-relocation-in-a-shared-object)
  * 3.8. [LoongArch 64: `sbcond` sign-extends the first operand of an equality or a signed comparison in place, so a second operand whose code zero-extends the same register, as in `x < x + y` on `Int16`, makes the branch compare a zero-extended `x`](#38-loongarch-64-sbcond-sign-extends-the-first-operand-of-an-equality-or-a-signed-comparison-in-place-so-a-second-operand-whose-code-zero-extends-the-same-register-as-in-x--x--y-on-int16-makes-the-branch-compare-a-zero-extended-x)
  * 3.9. [LoongArch 64: under `-mla664`, `genCmpxchg`'s `amcas_db` writes the memory's old value into the expected value's own register, so the success test of a compare-and-swap after it always passes](#39-loongarch-64-under--mla664-gencmpxchgs-amcas_db-writes-the-memorys-old-value-into-the-expected-values-own-register-so-the-success-test-of-a-compare-and-swap-after-it-always-passes)
  * 3.10. [LoongArch 64: under `-mla664`, the register allocator can give `genXchg`'s `amswap_db` its address's or its new value's register as its destination, which GNU as rejects](#310-loongarch-64-under--mla664-the-register-allocator-can-give-genxchgs-amswap_db-its-addresss-or-its-new-values-register-as-its-destination-which-gnu-as-rejects)
* **4.** [Other effects on i386, 32-bit PowerPC, RISC-V 64 or LoongArch, and severe ones reached only from Cmm outside the RTS](#4-other-effects-on-i386-32-bit-powerpc-risc-v-64-or-loongarch-and-severe-ones-reached-only-from-cmm-outside-the-rts)
  * 4.1. [LoongArch 64: a 32-bit `MO_S_MulMayOflo` panics in `GHC.CmmToAsm.LA64.Ppr`, `do_mul_may_oflo` giving `MULW` 64-bit operands](#41-loongarch-64-a-32-bit-mo_s_mulmayoflo-panics-in-ghccmmtoasmla64ppr-do_mul_may_oflo-giving-mulw-64-bit-operands)
  * 4.2. [32-bit PowerPC: `iselExpr64` panics on a 64-bit conversion from fewer than 32 bits and on most 64-bit arithmetic](#42-32-bit-powerpc-iselexpr64-panics-on-a-64-bit-conversion-from-fewer-than-32-bits-and-on-most-64-bit-arithmetic)
  * 4.3. [i386: `getAmode` passes a `CmmRegOff`'s offset to a scaled-index address without narrowing it to 32 bits, so the assembler warns as it shortens the displacement](#43-i386-getamode-passes-a-cmmregoffs-offset-to-a-scaled-index-address-without-narrowing-it-to-32-bits-so-the-assembler-warns-as-it-shortens-the-displacement)
  * 4.4. [i386: `getAmode` admits any offset at shifts 0 to 2 of `x + ((y << shift) + offset)`, so the assembler warns as it shortens the displacement](#44-i386-getamode-admits-any-offset-at-shifts-0-to-2-of-x--y--shift--offset-so-the-assembler-warns-as-it-shortens-the-displacement)
  * 4.5. [RISC-V 64 and LoongArch 64: `pprNatCmmDecl` prints the procedure's alignment before its section directive, so `-fproc-alignment` pads the section before it and leaves the procedure unaligned](#45-risc-v-64-and-loongarch-64-pprnatcmmdecl-prints-the-procedures-alignment-before-its-section-directive-so--fproc-alignment-pads-the-section-before-it-and-leaves-the-procedure-unaligned)
  * 4.6. [LoongArch 64: an 8- or 16-bit `MO_S_MulMayOflo` sign-extends its operands in place, so an unsigned branch on one of them compares a sign-extended value](#46-loongarch-64-an-8--or-16-bit-mo_s_mulmayoflo-sign-extends-its-operands-in-place-so-an-unsigned-branch-on-one-of-them-compares-a-sign-extended-value)
  * 4.7. [LoongArch 64: the `MO_XX_Conv` case of `getRegister'` returns a global register itself, so a sub-word comparison or operation that extends its operand in place, as `ubcond` does, overwrites the global's upper bits](#47-loongarch-64-the-mo_xx_conv-case-of-getregister-returns-a-global-register-itself-so-a-sub-word-comparison-or-operation-that-extends-its-operand-in-place-as-ubcond-does-overwrites-the-globals-upper-bits)
* **5.** [No observable effect](#5-no-observable-effect)
  * 5.1. [RISC-V 64: `makeFarBranches` keeps a conditional branch up to twice a B-type branch's reach, and counts a 64-bit `li` as two instructions](#51-risc-v-64-makefarbranches-keeps-a-conditional-branch-up-to-twice-a-b-type-branchs-reach-and-counts-a-64-bit-li-as-two-instructions)
  * 5.2. [Under `-dasm-lint`, the graph allocator's `regAlloc_spin` never validates the graph of a spilling round](#52-under--dasm-lint-the-graph-allocators-regalloc_spin-never-validates-the-graph-of-a-spilling-round)
  * 5.3. [`pprSpillCostRecord` binds a spill-cost record's counts of writes and reads under each other's names](#53-pprspillcostrecord-binds-a-spill-cost-records-counts-of-writes-and-reads-under-each-others-names)
  * 5.4. [i386 and x86-64: a cyclic fixup of the linear allocator spills a value at 8 bytes and reloads its slot at 16, in `handleComponent`](#54-i386-and-x86-64-a-cyclic-fixup-of-the-linear-allocator-spills-a-value-at-8-bytes-and-reloads-its-slot-at-16-in-handlecomponent)
  * 5.5. [i386 and x86-64: an acyclic fixup of the linear allocator reloads at 16 bytes a slot written at 8, in `makeMove`](#55-i386-and-x86-64-an-acyclic-fixup-of-the-linear-allocator-reloads-at-16-bytes-a-slot-written-at-8-in-makemove)
  * 5.6. [Under `-fregs-graph` or `-fregs-iterative`, `slurpReloadCoalesce` starts every block with no known slot contents, its `getSlotMap` intersecting the predecessors' maps with the empty map](#56-under--fregs-graph-or--fregs-iterative-slurpreloadcoalesce-starts-every-block-with-no-known-slot-contents-its-getslotmap-intersecting-the-predecessors-maps-with-the-empty-map)
  * 5.7. [i386 and x86-64: in compilers built with `DEBUG`, `verifyBasicBlock` accepts a block whose last instruction is not a jump](#57-i386-and-x86-64-in-compilers-built-with-debug-verifybasicblock-accepts-a-block-whose-last-instruction-is-not-a-jump)

## 1. Panics, toolchain errors, wrong results, crashes or wrong debugger output on x86-64 or AArch64, from Haskell code

### 1.1. Under `-g`, a procedure whose entry block holds only meta instructions gets no DWARF from GHC, with every block and procedure nested under it, through `cmmDebugLink`

**What happens.** Under `-g`, a procedure whose entry block holds only meta instructions gets no DIE and no FDE, nor does anything nested under its entry block; where that drops every top-level debug block, as in the reproducer, the module's assembly carries no `.debug_*` section of GHC's own, and the object keeps only what the assembler makes of the `.loc` lines. A debugger then gives a wrong backtrace: in the reproducer's program built by `ghc -g M5.hs F.hs`, gdb at `F_f_info` gives `saved rip = 0x0` and `#1 0x0000000000000000 in ?? ()` where the stack's top holds `stg_bh_upd_frame_info`, while the control built with `-fcmm-control-flow` gives `saved rip = 0x496a08` and `#1 0x0000000000496a08`. This was shown on x86-64 at `-O0 -g` and at `-O1 -g -fno-cmm-control-flow`, and for a loop at `-O1 -g -fno-block-layout-cfg` and under a 64-bit PowerPC ELFv2 target description at `-O1 -g`, while `-O0 -g -fcmm-control-flow` and `-O1 -g` keep the reproducer's sections.

**Where.** `cmmDebugLabels` in `GHC.Cmm.DebugBlock` ([lines 236--248][u02a]) drops from its list every block whose instructions are all meta, and `cmmDebugLink` ([lines 252--265][u02b]) drops every `DebugBlock` whose label is not in that list. `cmmDebugGen`'s `blocksForScope` ([lines 160--164][u02c]) nests a scope's other blocks and nested scopes under its first block, and `dwarfGen` in `GHC.CmmToAsm.Dwarf` ([lines 34--91][u02d]) emits nothing for an empty list of blocks.

**Reproducer.**

```haskell
module F where
f x = x
```

```
ghc -S -O0 -g -o F.s F.hs; grep -c 'section .debug' F.s
```

This prints `0`, and with `-fcmm-control-flow` it prints `5`. Linked with a main module, `M5.hs`:

```haskell
import F
main = f (pure ())
```

```
ghc -g M5.hs F.hs
cat > gdb.cmds <<'EOF'
set debuginfod enabled off
break F_f_info
run
info frame
bt 4
x/gx $rbp
info symbol *(long*)$rbp
EOF
gdb -batch -nx -x gdb.cmds ./M5
```

```
 rip = 0x4088d8 in F_f_info (F.hs:2); saved rip = 0x0
...
#0  F_f_info () at F.hs:2
#1  0x0000000000000000 in ?? ()
0x4200405340:	0x0000000000496a08
```

`info symbol` names `stg_bh_upd_frame_info` as the stack's top. Built with `-fcmm-control-flow` on both modules, the same run gives `saved rip = 0x496a08` and `#1 0x0000000000496a08 in ?? ()`, and gdb and the program exit 0 in both builds.

A loop reaches the case at `-O1`:

```haskell
{-# LANGUAGE MagicHash #-}
module L1 where
import GHC.Exts
f :: Int# -> Int# -> Int#
f 0# acc = acc
f n acc = f (n -# 1#) (acc +# n)
```

Its entry block holds only a jump to the loop's header, which has two predecessors, and at `-O1 -g -fno-block-layout-cfg` the header comes right after it with the jump gone and the output of `ghc -S` has no `.debug_*` section, as under a 64-bit PowerPC ELFv2 target description at `-O1 -g`, `f` importing `GHC.Prim` alone, while at `-O1 -g` on x86-64 the jump and the sections stay.

**What goes wrong.** `cmmDebugLink` looks each `DebugBlock`'s label up in the list `cmmDebugLabels` returns and returns `Nothing` for a missing one. The block's subtree, which `mapMaybe link (dblBlocks block)` would have linked, goes with it. Since `cmmDebugGen` hangs a procedure's other blocks and nested scopes, other procedures among them, under the scope's first block, they all go with a dropped entry block, and where that leaves no top-level block, `dwarfGen`'s first equation emits nothing. #28127 states this symptom in its item on the users' guide's description of `-g`, against a comment in `cmmDebugLabels`.

**Affected.** Every target that emits DWARF, under `-g`, `-g1` included, since 9.12.1, 9.12.4 and 9.14.1 giving the reproducer's `.debug` section count 0 at `-O0` where 9.10.3 gives 5, shown on x86-64 at `-O0`, at `-O1 -fno-cmm-control-flow` and, for a loop, at `-O1 -fno-block-layout-cfg`, and on 64-bit PowerPC ELFv2 for a loop at `-O1` in the assembly, and read in the code for the others.

### 1.2. A malformed `-fblock-layout-weights` panics in `parseWeights`, or where the NCG first uses a weight whose value does not parse

**What happens.** A setting of `-fblock-layout-weights` with no `=` of its own, as `1` in `-fblock-layout-weights=1`, panics with "Invalid CFG weight parameters.", and one of an unknown name, as in `foo=1`, panics with "foo is not a CFG weight parameter." A value that does not parse, as in `uncondWeight=x`, panics with "Prelude.read: no parse" where the NCG uses the weight, and passes unnoticed where it does not. This was shown on x86-64 at `-O0`.

**Where.** `parseWeights` in `GHC.CmmToAsm.CFG.Weight` ([lines 36--77][u12a]) calls `panic` for an unknown name in `update`'s fallback ([lines 57--60][u12b]) and for a setting without `=` in `assignment` ([lines 68--72][u12c]), where `read val` is stored unevaluated. The flag's definition in `GHC.Driver.Session`, a `HasArg` ([lines 1850--1853][u12d]), calls `parseWeights` inside the `DynFlags` update.

**Reproducer.** `E.hs` is the one line `module E where`:

```
ghc -c -fblock-layout-weights=1 E.hs
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	Invalid CFG weight parameters.Example parameters: uncondWeight=1000,condBranchWeight=800,switchWeight=0,callWeight=300,likelyCondWeight=900,unlikelyCondWeight=300,infoTablePenalty=300,backEdgeBonus=400
```

With `-fblock-layout-weights=foo=1` the compile panics with "foo is not a CFG weight parameter. Example parameters: ...", and both compiles exit 1. The pragma alone does it: `ghc -c P.hs` panics alike on

```haskell
{-# OPTIONS_GHC -fblock-layout-weights=1 #-}
module P where
```

With `-fblock-layout-weights=uncondWeight=x` the compile exits 0 on `E.hs`, and panics with "Prelude.read: no parse", exit 1, on the two-line `F1.hs`:

```haskell
module F1 where
f x = x
```

**What goes wrong.** The flag's `HasArg` stores `parseWeights`'s result unevaluated in the `DynFlags` update, which has no way to report an error, and as read in the code, `initNCGConfig` forces it into `ncgCfgWeights`, a strict field of the NCG's configuration, which a compile under `-fllvm` does not build. `parseWeights` calls `panic` for a setting without `=` and for an unknown name. `read val` is a thunk stored in the `Weights` record and forced only where the NCG uses that weight.

**Affected.** Every NCG target at every optimisation level, the flag given on the command line or in an `OPTIONS_GHC` pragma, but not under `-fllvm`, since 8.8.1 as read in the code, as `parseCfgWeights` in `DynFlags` with other messages before 9.2.1, shown at `-O0`, on x86-64 by the compiler of master's code and by 9.6.7 to 9.14.1.

### 1.3. Under `-g`, the frame description entry of a procedure of several blocks ends after its first block, through `procToFrame` and `pprFrameProc`

**What happens.** Under `-g`, the frame description entry of a procedure of more than one block ends after the procedure's first block, and its later rows lie past its end. gdb stopped in such a procedure past its first block then loses every frame above it, giving `#1 0x0000000000000000 in ?? ()` where the same assembly with the FDE ended at the procedure's end by hand gives the caller's frame. This was shown on x86-64 at `-O0` and `-O1`, where the subprogram DIE's `DW_AT_high_pc`, the same label, also makes `llvm-dwarfdump-18 --verify` exit 1 with "error: DIE address ranges are not contained in its parent's ranges".

**Where.** `procToFrame` in `GHC.CmmToAsm.Dwarf` ([lines 229--258][u14a]) names the FDE by `dblCLabel blk`, the label of the procedure's entry block, and `pprFrameProc` in `GHC.CmmToAsm.Dwarf.Types` ([lines 360--377][u14b]) ends it at `mkAsmTempProcEndLabel` of that label, as `pprDwarfInfoOpen`'s `DwarfSubprogram` case ([line 194][u14d]) ends the subprogram DIE. On i386 and x86-64, `pprBasicBlock` in `GHC.CmmToAsm.X86.Ppr` ([lines 165--176][u14c]) prints that end label right after the block itself.

**Reproducer.**

```haskell
module T2 where
f x = x + 1
```

`Main1.hs` is `import T2` and `main = print (f 3)`:

```
ghc -S -g T2.hs -o T2.s
ghc -c -g T2.s -o T2.o
ghc -c Main1.hs
ghc T2.o Main1.o -o exe
readelf --debug-dump=frames T2.o | grep FDE | sed -n 2p; readelf -s T2.o | grep T2_f_info
cat > gdb.cmds <<'EOF'
set debuginfod enabled off
break *((char*)T2_f_info+0x9)
run
bt
x/gx $rbp
info symbol *(long*)$rbp
EOF
gdb -batch -nx -x gdb.cmds ./exe
```

```
00000048 000000000000002c 00000000 FDE cie=00000000 pc=000000000000008f..0000000000000099
     9: 0000000000000090    87 FUNC    GLOBAL DEFAULT    1 T2_f_info
...
#0  0x0000000000408831 in T2_f_info ()
#1  0x0000000000000000 in ?? ()
0x4200405308:	0x000000000049aa98
```

`T2_f_info+0x9` is the first address past the FDE's end, and `info symbol` names the word on the stack `stg_bh_upd_frame_info`. With `T2.s` edited by hand so that `f`'s FDE ends at the procedure's end, `.quad .LT2_f_info_proc_end-.LczV+1` for `.quad .LczV_proc_end-.LczV+1`, `.LczV` being the entry block's label, the same run gives `#1 0x000000000049aa98 in ?? ()`. A breakpoint inside the FDE gives the right frames in both builds.

**What goes wrong.** `procToFrame` gives the FDE the `DebugBlock`'s `dblCLabel`, which is the entry block's label, and `pprFrameProc` computes the FDE's length as `procEnd` less its start, `procEnd` being that label's end label. Each target's printer emits the end label right after the block, so the FDE covers the first block alone. `dblCLabel` became the entry block's label with eebe1658cc, which also gives section 1.8's DIE its linkage name, and 9.10.3's FDE for `f` ends at the procedure's end where 9.12.4's ends after the first block. #28127 states this symptom in passing, in its item on the users' guide's description of `-g`.

**Affected.** Every target that emits DWARF, under `-g`, `-g1` included, for every procedure of more than one block, since 9.12.1, shown on x86-64 and in the assembly under RISC-V 64.

### 1.4. i386 and x86-64 on ELF: under `-g`, `addDefaultUnwindings` gives the rows around a C call the CIE's initial rule for Sp, `Sp+0`

**What happens.** Under `-g`, the frame rows around a C call give the canonical frame address by the CIE's initial table, `Sp+0`, which is `rbp+0` on x86-64, where by the disassembly the procedure's own rule at entry holds, which differs where an argument is on the stack, `rbp+8` in the reproducer. gdb then gives a wrong backtrace: in a program built with `ghc -g -O`, right after a C call in a function with an argument on the stack it gives `#1 0x0000000000000006 in ?? ()`, the argument 6 read as the return address. This was shown on x86-64 at `-O`.

**Where.** `addSpUnwindings` in `GHC.CmmToAsm.X86.CodeGen` ([lines 220--229][u15a]) turns each `DELTA` into an `UNWIND` whose table names `MachSp` alone, where `ncgDwarfUnwindings` holds, on ELF under `-g`. `addDefaultUnwindings` in `GHC.CmmToAsm.Dwarf` ([lines 266--271][u15b]) completes every table by a left-biased `mappend` with `debugFrame`'s `initUws` ([lines 225--226][u15c]), the CIE's initial table, in which `Sp` is `Sp+0`.

**Reproducer.**

```haskell
foreign import ccall unsafe "labs" labs :: Int -> IO ()
f a b c d e g = labs (a + b + c + d + e + g)
{-# NOINLINE f #-}
main = f 1 2 3 4 5 6
```

```
ghc -g -O S7.hs -o exe
gdb -batch -nx -ex 'set debuginfod enabled off' -ex 'break *0x4087e0' -ex 'break *0x4087fe' -ex run -ex bt -ex c -ex bt exe
```

The two addresses are `$wf`'s entry and the instruction right after its `call labs`, taken from `objdump -d`:

```
#0  0x00000000004087e0 in _blk_c1g9 ()
#1  0x0000000000408888 in Main_main1_info () at S7.hs:4
#2  0x0000000000000000 in ?? ()
...
#0  0x00000000004087fe in _blk_c1g9 ()
#1  0x0000000000000006 in ?? ()
#2  0x0000000000000000 in ?? ()
```

After the call the stack argument 6 is read as the return address. `$wf` is one block whose table at entry is `rbp+8`, so its FDE covers all its rows, `0047 rbp+8`, `005c rbp+0` and `006a rbp+0` among them. With five arguments, all in registers, the backtrace is right.

**What goes wrong.** The table that `addSpUnwindings` emits for a `DELTA` has no rule for Sp. `addDefaultUnwindings` takes Sp's rule from the CIE's initial table, `Sp+0`, instead of from the preceding point's, and the frame program then resets the offset of the canonical frame address to 0. That table differs here from the procedure's own table at entry, `rbp+8`, as it does for section 1.5's `f`. #28127 states this symptom in passing, in its item on the users' guide's description of `-g`.

**Affected.** i386 and x86-64 on ELF targets, under `-g`, `-g1` included, since 8.2.1, shown on x86-64 at `-O`.

### 1.5. i386 and x86-64 on ELF: under `-g`, `pprFrameBlock` opens a frame description entry with a `DW_CFA_set_loc` to its own initial location, which `llvm-dwarfdump` rejects

**What happens.** Under `-g`, a procedure whose unwinding table at entry differs from the CIE's gets a frame description entry that opens with a `DW_CFA_set_loc` to the FDE's own initial location. `llvm-dwarfdump-18 --debug-frame` exits 1 on the object, with "error: DW_CFA_set_loc with adrress 0x17 which must be greater than the current row address 0x17", while GNU `readelf` 2.42 prints it without complaint. This was shown on x86-64 at `-O0` and `-O` and under an i386 target description at `-O0` and `-O1`, and on x86-64 at `-O0` lldb-18 stopped at the procedure's entry gives the stack argument at `rbp+0` as the return address, while gdb accepts the `DW_CFA_set_loc` and gives the true caller.

**Where.** `pprFrameProc` in `GHC.CmmToAsm.Dwarf.Types` runs `pprFrameBlock` ([lines 383--413][u16a]) over the blocks, starting from the CIE's table ([lines 360--377][u16b]). `pprFrameBlock`'s `pprFrameDecl` compares each point's table with the one before and, where they differ, emits a `DW_CFA_set_loc` to the point's label whether or not it is the procedure's first.

**Reproducer.**

```haskell
module C3 where
f _ _ _ _ _ _ = ()
```

```
ghc -c -g C3.hs; readelf --debug-dump=frames C3.o; llvm-dwarfdump-18 --debug-frame C3.o
```

`readelf` shows `DW_CFA_set_loc: 0000000000000017` and `DW_CFA_def_cfa_offset: 8`, and `llvm-dwarfdump-18` exits 1, printing on its standard error:

```
error: decoding the FDE opcodes into rows failed
error: DW_CFA_set_loc with adrress 0x17 which must be greater than the current row address 0x17
```

The same holds at `-O`. Under an i386 target description, `f :: Int# -> Int# -> Int# -> Int# -> Int# -> Int# -> Int#` with `f _ _ _ _ _ x = x`, importing `GHC.Prim` alone, compiled by `ghc -S -g` at `-O0` and `-O1` and assembled by `i686-linux-gnu-as --32`, makes `llvm-dwarfdump-18 --debug-frame` exit 1 alike, with "DW_CFA_set_loc with adrress 0x0 which must be greater than the current row address 0x0". Linked with `Main3.hs`, `import C3` and `main = print (f () () () () () ())`, from `C3.s` written by `ghc -S -g`:

```
ghc -S -g -fforce-recomp C3.hs -o C3.s
ghc -c -g C3.s -o C3.o; ghc -c Main3.hs; ghc C3.o Main3.o -o exe
cat > lldb.cmds <<'EOF'
breakpoint set -s exe -a 0x00000000004087b0
run
bt
register read rip rbp
image show-unwind -a 0x00000000004087b0
thread step-inst
bt
EOF
lldb-18 -b -o 'settings set interpreter.stop-command-source-on-error false' -s lldb.cmds exe
```

```
    frame #1: 0x00000000004e0441 exe`ghczminternal_GHCziInternalziTuple_Z0T_closure + 1
```

The address is `C3_f_info`'s, from `nm exe`, and lldb-18 gives the stack argument at `rbp+0` as the return address, by its plan from `.debug_frame`, `row[0]: 0: CFA=rbp +0` and `row[1]: -1: CFA=rbp +8`. On `C3fix.s`, `C3.s` with the FDE's first `.byte 1` and `.quad .Ln0-1`, the `DW_CFA_set_loc`, deleted by hand, `llvm-dwarfdump-18` exits 0, and lldb-18 gives `frame #1: 0x000000000049a908`, `stg_bh_upd_frame_info` at `rbp+8`, the true caller, by `row[0]: 0: CFA=rbp +8`. gdb gives `#1 0x000000000049a908` on both, accepting the `DW_CFA_set_loc`.

**What goes wrong.** The first point of a procedure sits at the FDE's initial location, its label less 1 where there is an info table (`needsOffset = firstDecl && hasInfo`). Where the procedure's table at entry differs from the CIE's, as with arguments on the stack, `pprFrameDecl` emits a `DW_CFA_set_loc` to that address. DWARF requires the address of a `DW_CFA_set_loc` to be greater than the current row's.

**Affected.** i386 and x86-64 on ELF targets, the only targets whose `extractUnwindPoints` returns unwinding points, under `-g`, `-g1` included, since 8.2.1, shown on x86-64 and, by `llvm-dwarfdump-18` on the assembled output, under an i386 target description at `-O0` and `-O1`.

### 1.6. The linear allocator's `regAlloc` compares a count of spill slots with the highest slot number, adding stack to a procedure whose spills fit the preallocated area

**What happens.** With the linear allocator, a procedure whose spill slots exactly fill the preallocated C stack area still gets a stack adjustment at its entry and exit, and a procedure that outgrows the area gets one slot more than it needs. On i386 and x86-64 under `-falignment-sanitisation`, that adjustment makes GHC panic with `insert_dealloc: cannot handle JXX_GBL` on a procedure whose spills fit the area. This was shown on x86-64 from Haskell, the first case at `-O0` and `-O`, the second at `-O0`, and the panic at `-O0` under `-falignment-sanitisation`.

**Where.** `regAlloc` in `GHC.CmmToAsm.Reg.Linear` ([lines 150--194][u27a]) computes `extra_stack` ([lines 182--187][u27b]) as `stack_use - max_spill_slots` where `stack_use > max_spill_slots`, `stack_use` coming from `getStackUse` ([line 258][u27c]). `getStackUse` in `GHC.CmmToAsm.Reg.Linear.StackMap` ([line 73][u27d]) returns the next free slot counted from 0, and `maxSpillSlots` in `GHC.CmmToAsm.X86.Instr` ([lines 1192--1194][u27e]) is the highest slot number in the area.

**Reproducer.** This script writes a function that evaluates a lifted `Int` and then reads N `DoubleX8#` values, eight slots each, all before writing any:

```
# usage: python3 genw.py N MODULE > FILE.hs : as gena.py with DoubleX8#, but f first evaluates a lifted Int y
import sys
n = int(sys.argv[1]); m = sys.argv[2]
print("{-# LANGUAGE MagicHash, UnboxedTuples #-}")
print("module %s where" % m)
print("import GHC.Exts")
print("f :: MutableByteArray# s -> MutableByteArray# s -> Int -> State# s -> State# s")
print("f a b y s0 = case y of { I# _ ->")
for i in range(n):
    print("  case readDoubleX8Array# a %d# s%d of { (# s%d, x%d #) ->" % (i, i, i + 1, i))
print("  " + " (".join("writeDoubleX8Array# b %d# x%d" % (i, i) for i in range(n))
      + " s%d" % n + ")" * (n - 1) + " " + "}" * (n + 1))
```

```
python3 genw.py 271 W271 > W271.hs
ghc -O0 -S -fforce-recomp -mavx512f -falignment-sanitisation W271.hs
```

GHC exits 1 with:

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	insert_dealloc: cannot handle JXX_GBL
```

Without `-falignment-sanitisation` the highest store is `vmovupd %zmm14,16320(%rsp)`, slots 2032 to 2039, which fit the area, and the code has `subq $16,%rsp` all the same. With 270 values, 2032 slots, the module compiles under the flag.

This script writes a function that reads N `Int`s and then writes them:

```
# usage: python3 gen.py N > FILE.hs : f copies N words from a to b, reading all before writing any
import sys
n = int(sys.argv[1]); m = sys.argv[2] if len(sys.argv) > 2 else "B"
print("{-# LANGUAGE MagicHash, UnboxedTuples #-}")
print("module %s where" % m)
print("import GHC.Exts")
print("f :: MutableByteArray# s -> MutableByteArray# s -> State# s -> State# s")
print("f a b s0 =")
for i in range(n):
    print("  case readIntArray# a %d# s%d of { (# s%d, x%d #) ->" % (i, i, i + 1, i))
print("  " + " (".join("writeIntArray# b %d# x%d" % (i, i) for i in range(n))
      + " s%d" % n + ")" * (n - 1) + " " + "}" * n)
```

```
python3 gen.py 2048 B2048O0 > B2048O0.hs
ghc -O0 -S -fforce-recomp B2048O0.hs
```

The highest spill offset in the output is `16376(%rsp)`, slot 2039, which is `maxSpillSlots` and the last slot inside the area of 16384 bytes, and 2040 distinct `N(%rsp)` offsets are used. The code has `subq $16,%rsp` at its entry all the same, and `addq $16,%rsp` before the return, while with 2047 reads, 2039 slots, it has no adjustment. With 2050 reads, 2042 slots, it has `subq $32,%rsp` where 16 bytes suffice. At `-O` the first case needs 2050 reads, which use 2040 slots and get `subq $16,%rsp`.

Under `-falignment-sanitisation`, `addAlignmentCheck` in `GHC.CmmToAsm.X86.CodeGen` emits a `JXX_GBL` at each load of an info pointer, on which `allocMoreStack` in `GHC.CmmToAsm.X86.Instr` panics, and, as read in the code, `allocMoreStack` runs only where `extra_stack` is `Just`. This script is `gen.py` with a lifted `Int` evaluated first, whose entry loads an info pointer:

```
# usage: python3 gena.py N MODULE > FILE.hs : as gen.py, but f first evaluates a lifted Int y
import sys
n = int(sys.argv[1]); m = sys.argv[2]
print("{-# LANGUAGE MagicHash, UnboxedTuples #-}")
print("module %s where" % m)
print("import GHC.Exts")
print("f :: MutableByteArray# s -> MutableByteArray# s -> Int -> State# s -> State# s")
print("f a b y s0 = case y of { I# _ ->")
for i in range(n):
    print("  case readIntArray# a %d# s%d of { (# s%d, x%d #) ->" % (i, i, i + 1, i))
print("  " + " (".join("writeIntArray# b %d# x%d" % (i, i) for i in range(n))
      + " s%d" % n + ")" * (n - 1) + " " + "}" * (n + 1))
```

```
python3 gena.py 2047 A2047 > A2047.hs
ghc -O0 -S -fforce-recomp -falignment-sanitisation A2047.hs
```

With 2047 reads, 2040 slots, which fit the area, GHC exits 1 with the same panic, and with 2046 reads, 2039 slots, it exits 0. From 2041 slots on, the panic is a limitation of `allocMoreStack` under that flag, apart from this bug.

**What goes wrong.** Slots 0 to `maxSpillSlots` fit the area, so `stack_use` slots need extra stack only past `maxSpillSlots + 1`. `extra_stack` compares the count with the highest slot number and returns 1 at 2040 slots, where 0 is needed, and one slot too many above. `allocMoreStack` in `GHC.CmmToAsm.X86.Instr` rounds the 8 bytes up to 16. The graph allocator's extra stack comes not from `extra_stack` but from #28214's `regAlloc`, which reserves the area a second time.

**Affected.** The linear allocator on every NCG target but wasm32, since 7.8.1, shown on x86-64 from Haskell at `-O0` and `-O`, the panic under `-falignment-sanitisation`.

### 1.7. `-fproc-alignment` is not checked, so a value that is not a power of 2 or is over 512 panics in `mkAlignment`

**What happens.** On x86-64, `-fproc-alignment=N` with N 0, 3, 1024 or -4 stops the compile of the one-line program `main = main` with the panic "mkAlignment: received either a non power of 2 argument or > 512", while N 16 compiles, giving `.align 16`. A module defining `f x = x` panics alike at N 3 under the x86-64 Darwin and Windows (mingw), i386, RISC-V 64 and LoongArch 64 target descriptions. Under the AArch64, 64-bit PowerPC ELFv1 and ELFv2, 32-bit PowerPC and wasm32 ones it compiles at N 3, and N 64 gives the same assembly as no flag, these targets ignoring the flag, which #23947 reports.

**Where.** The flag's parser in `GHC.Driver.Session`, an `intSuffix` ([lines 1848--1849][u51a]), accepts any `Int`, which `initNCGConfig` in `GHC.Driver.Config.CmmToAsm` ([line 22][u51b]) copies into `ncgProcAlignment`. `pprProcAlignment` in `GHC.CmmToAsm.X86.Ppr` ([lines 69--70][u51c]), `GHC.CmmToAsm.RV64.Ppr` ([lines 30--32][u51d]) and `GHC.CmmToAsm.LA64.Ppr` ([lines 33--35][u51e]) passes it to `mkAlignment` in `GHC.Types.Basic` ([lines 173--185][u51f]), which panics on any value but a power of 2 from 1 to 512, while b56d737974 deleted `GHC.CmmToAsm.AArch64.Ppr`'s `pprProcAlignment` and its one live call, leaving two calls commented out ([line 44][u51g]) ([line 55][u51h]) and `GHC.CmmToAsm.PPC.Ppr` and `GHC.CmmToAsm.Wasm` use no `ncgProcAlignment`.

**Reproducer.**

```haskell
main = main
```

```
ghc -fproc-alignment=3 M.hs
```

```
<no location info>: error:
    panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	mkAlignment: received either a non power of 2 argument or > 512
```

The compile exits 1, and so it does with `-fproc-alignment=0`, `=1024` and `=-4`, while `=16` exits 0. With `module F where f x = x` at `-S`, `=3` panics alike under the RISC-V 64, LoongArch 64, x86-64 Linux, x86-64 Darwin, x86-64 Windows (mingw) and i386 target descriptions, and under the AArch64, 64-bit PowerPC ELFv1 and ELFv2, 32-bit PowerPC and wasm32 ones `=3` exits 0 and `=64` gives assembly identical to that without the flag. For i386, 32-bit PowerPC and wasm32 the module is compiled under `NoImplicitPrelude`.

**What goes wrong.** The flag accepts any `Int`, and `initNCGConfig` copies it unchecked. `pprProcAlignment` passes it to `mkAlignment`, which accepts only the powers of 2 from 1 to 512 and panics otherwise.

**Affected.** x86-64 (Linux, Darwin, Windows), i386, RISC-V 64 and LoongArch 64 by the panic, and AArch64, PowerPC and wasm32 by the ignored flag, shown from Haskell, AIX as read in the code, the flag unchecked since 8.6.1 and the panic since 8.10.1, AArch64 panicking alike from 9.2.1 and ignoring the flag since 9.8.1, by b56d737974, as read in the code.

### 1.8. DWARF: every subprogram DIE's `DW_AT_linkage_name` is its entry block's label in C style, `_blk_<unique>`, which no object defines, and its `DW_AT_external` is 0, so gdb names and lists each Haskell function by a name that is no symbol

**What happens.** Under `-g`, gdb names each Haskell function by a `_blk_` name that no object defines, as in `#0  _blk_cyK ()` for a stop at `Main_main_info`, lists it as a `static void` function of that name, and reports that the function's own symbol is in a file compiled without debugging. Every subprogram DIE carries such a name and `DW_AT_external` 0, at `-O0` and `-O1`, exported or not, for split-off closures and for a Cmm procedure without an info table, and under `-g1`. gdb's `Function "f" not defined.` for `break f` and lldb's showing no function are not this bug's, the first coming whatever the name and going only without the attribute, and the second coming under `DW_LANG_Haskell` whatever the name.

**Where.** `mkBlock` in `cmmDebugGen` in `GHC.Cmm.DebugBlock` ([lines 166--170][u55a]) sets `dblCLabel = blockLbl label`, a `mkLocalBlockLabel` by `blockLbl` in `GHC.Cmm.BlockId` ([lines 45--46][u55b]), and `procToDwarf` in `GHC.CmmToAsm.Dwarf` ([lines 176--182][u55c]) makes it the subprogram's `dwLabel`. The `DwarfSubprogram` case of `pprDwarfInfoOpen` in `GHC.CmmToAsm.Dwarf.Types` ([lines 186--191][u55d]) prints the linkage name by `pprLabelString` and the external flag by `externallyVisibleCLabel`. The `LocalBlockLabel` case of `pprCLabelStyle` in `GHC.Cmm.CLabel` ([lines 1483--1485][u55e]) spells the label `.L` and the unique in assembly style, and `_blk_` and the unique in C style.

**Reproducer.**

```haskell
main = pure ()
```

```
ghc -O0 -g M.hs -o m; llvm-dwarfdump-18 --debug-info M.o; nm --defined-only M.o
```

```
0x000000ae:   DW_TAG_subprogram
                DW_AT_name	("main")
                DW_AT_linkage_name	("_blk_cyK")
                DW_AT_external	(0x00)
                DW_AT_low_pc	(0x000000000000000f)
```

The DIE's offset varies with the length of the directory's path, and `nm` lists no `_blk_` symbol:

```
0000000000000000 D Main_main_closure
0000000000000010 T Main_main_info
0000000000000040 D ZCMain_main_closure
0000000000000078 T ZCMain_main_info
```

```
gdb -batch -ex 'break Main_main_info' -ex run -ex bt ./m
```

```
Thread 1 "m" hit Breakpoint 1, _blk_cyK () at M.hs:1
1	main = pure ()
#0  _blk_cyK () at M.hs:1
```

With `W.hs`, the lines `module W where` and `f True = ()`, and a `Main.hs` that prints `f True`, built at `-O0 -g`, gdb's `bt` in `f` gives `#0  _blk_cwA ()`, `info functions _blk_` lists `static void _blk_cwA(void);`, and `info address W_f_info` gives `Symbol "W_f_info" is at 0x4088d8 in a file compiled without debugging.`. With the attribute edited to `W_f_info` in the assembly, each of the three gives `W_f_info`, and with `DW_AT_external` set to 1 as well, `info functions` lists it without the `static`. Under a RISC-V 64 target description the object's DIE for `f` has the linkage name `_blk_cwA` and external 0, and under an AArch64 one no DWARF is emitted, `ncgDwarfEnabled` excluding that target.

**What goes wrong.** The DIE's label is the entry block's local label, which the NCG defines right after the info label, so the `DW_AT_low_pc`, that label minus 1, is the address the info label gave, while the linkage name is the label's C spelling, which no object defines, and a local block label is not externally visible, hence external 0. eebe1658cc ("X86/DWARF: support no tables-next-to-code and asm-shortcutting (#22792)", 2024-05-15) replaced `dblCLabel`'s info label by `blockLbl label`, by which section 1.3's FDE also ends after the procedure's first block. `DebugBlock` keeps no info-table or entry symbol, so the right name is not at hand where the DIE is printed, and a procedure whose info label is an assembler temporary has no symbol to name. A fix that names the entry symbol alone gives `break W_f_info` a second location at the DIE's low_pc, as under 9.10.3, and so brings the crash of section 1.9, which that command does not reach under master's wrong name. The same DIE's `DW_AT_name` is section 2.10's bug, for a procedure with no source note.

**Affected.** A regression in 9.12.1, by eebe1658cc, shown by 9.12.4 and 9.14.1 (`_blk_` names, external 0) against 9.6.7, 9.8.4 and 9.10.3 (`Main_main_info` and `ZCMain_main_info`, external set), on every target whose NCG emits DWARF, AArch64 emitting none and 32-bit PowerPC and 64-bit PowerPC ELFv1 panicking in `dwarfReturnRegNo` instead, the panic #11261 reports for 64-bit PowerPC, shown by gdb on x86-64, in an object under RISC-V 64 and in the assembly under LoongArch 64 and 64-bit PowerPC ELFv2.

### 1.9. DWARF: a subprogram DIE's `DW_AT_low_pc` is the procedure's entry minus 1, inside its info table, so a gdb breakpoint on the function overwrites the table's last byte, and the program crashes in the garbage collector or takes a wrong branch

**What happens.** Under gdb, a breakpoint set on a Haskell function by `break`, `tbreak` or `rbreak` with the DIE's name, or by `rbreak FILE:.`, lands at the function's entry minus 1, inside its info table, where the `int3` overwrites the table's last byte, while `break FILE:LINE` never puts it there. A program built by `ghc -g M.hs -o m` then crashes with a SIGSEGV in `evacuate` once a major collection reaches the function's closure, or, where the byte holds a constructor's tag, as for a family of eight constructors, prints `False` where `True` is meant, before any garbage collection. This was shown on x86-64 on master and on 9.10.3 at `-O0` and `-O1`, for a static function with or without an SRT, one of three arguments, a thunk and a CAF with an SRT, a case continuation having no subprogram DIE.

**Where.** The `DwarfSubprogram` case of `pprDwarfInfoOpen` in `GHC.CmmToAsm.Dwarf.Types` prints the `DW_AT_low_pc` as the label and `-1` ([line 193][u56a]). It does so following Note [Info Offset] ([lines 415--445][u56b]), which says that the instruction pointer is expected never to end up inside the info table.

**Reproducer.**

```haskell
import System.Mem
f True = ()
{-# NOINLINE f #-}
main = performMajorGC >> print (f True)
```

```
ghc -g M.hs -o m; ./m
gdb -batch -ex 'break *0x4087af' -ex run -ex 'bt 2' ./m
```

The program alone prints `()`. The address `0x4087af` is the low_pc of `f`'s DIE, and gdb gives:

```
Breakpoint 1 at 0x4087af
Thread 1 "m" received signal SIGSEGV, Segmentation fault.
0x0000000000407e5a in evacuate ()
#0  0x0000000000407e5a in evacuate ()
#1  0x0000000000490f89 in scavenge_loop ()
```

The same SIGSEGV comes under `rbreak M.hs:.`, which sets a breakpoint at that address among others, and under 9.10.3, while `break *0x4087b0`, at the entry itself, stops there and the program prints `()`. With `set breakpoint always-inserted on`, gdb shows the byte at `0x4087af` as `0x00`, while the process's memory, read from `/proc/PID/mem`, holds `0xcc`:

```
gdb -batch -ex 'set breakpoint always-inserted on' -ex 'break *0x4087af' -ex starti -ex 'x/xb 0x4087af' -ex 'python f = open("/proc/%d/mem" % gdb.selected_inferior().pid, "rb"); f.seek(0x4087af); print(f.read(1).hex())' ./m
```

```
0x4087af <_blk_cFY>:	0x00
cc
```

```haskell
data E = A | B | C | D | E | F | G | H
isH H = True
isH _ = False
{-# NOINLINE isH #-}
main = print (isH H)
```

Built the same way, the program prints `True`, and under gdb after `rbreak M.hs:.` it prints `False`, on master and on 9.10.3 alike. Under 9.10.3 `break Main_H_con_info` sets two locations and the program prints `False`, while master's sets one, at the symbol, and the program prints `True`, that command not reaching the bug under the wrong name of section 1.8. With seven constructors the program prints `True`, and the wrong result comes before any garbage collection. Under 9.6.7 and 9.8.4, `ghc -g` on section 1.8's `W.hs` and a `Main.hs` of `import System.Mem`, `import W` and `main = performMajorGC >> print (f True)` gives a program that crashes alike in `evacuate` under `break W_f_info`, which sets two locations.

**What goes wrong.** The offset lets gdb's lookup of a return address minus 1 find the function, and it is applied to every subprogram DIE. gdb uses a function's low_pc as a breakpoint's address when no line row starts there, so its `int3` lands in the info table's last field, which the garbage collector and a case on a constructor of a large family read. In the crash the `int3` is the top byte of the 32-bit srt field, which becomes negative, and `scavenge_fun_srt` evacuates the closure at `f`'s info label plus that offset, faulting at `mov (%rbx),%r9`, and a constructor's tag sits in the same field. With only the subprogram DIE's `-1` removed, the compile unit's low_pc, the aranges and the FDE keeping theirs, every command gives one location at the entry and the program exits normally, and whether that removal costs gdb its backtraces through return addresses, which the Note guards, was not shown.

**Affected.** x86-64, since 9.2.1, by a4a6dc2a90 (!4442) as read in the code, shown by gdb from Haskell on master and 9.10.3, and under 9.6.7 and 9.8.4 by `break W_f_info`, and read in the assembly under i386, where the entry minus 1 is the high byte of the 16-bit srt or tag field, and under RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2, as on x86-64, not run there, AArch64 emitting no DWARF and 32-bit PowerPC and 64-bit PowerPC ELFv1 panicking in `dwarfReturnRegNo` instead, the panic #11261 reports for 64-bit PowerPC.

### 1.10. i386 and x86-64: `pprFormatOpReg` prints the destination of a 256-bit or 512-bit vector square root or integer absolute value as an `xmm` register, which the assembler rejects

**What happens.** On x86-64, `sqrtDoubleX4#` under `-mavx2` compiles to `vsqrtpd %ymm1,%xmm1` and `absInt64X4#` under `-mavx512f -mavx512vl` to `vpabsq %ymm1,%xmm1`, which GNU as 2.42 and `llvm-mc-18` reject, so that `ghc -c` fails in the assembler, shown at `-O0` and `-O`. The other 256-bit and 512-bit vector square roots and integer absolute values tried compile to instructions that GNU as rejects, shown at `-O`, among them the SSE instructions that section 1.11's bug gives them, such as `pabsd %ymm1,%xmm1`, whose destination is printed as an `xmm` register as well. On i386 the primops tried compile likewise, `sqrtDoubleX4#` to `vsqrtpd %ymm0,%xmm0`, which GNU as rejects, shown under an i386 target description at `-O0` and `-O`.

**Where.** The cases for `VPABS` and `VSQRT` of `pprInstr` in `GHC.CmmToAsm.X86.Ppr` ([lines 1061--1062][u57a]), like those for `PSUB`, `PABS` and `PCMPGT` ([lines 1052--1064][u57b]), print the instruction by `pprFormatOpReg` ([lines 1381--1388][u57c]), which prints its register operand at `archWordFormat (target32Bit platform)` ([line 1387][u57d]). `ppr_reg_float` ([lines 421--456][u57e]) prints a vector register as `%ymm` or `%zmm` at a format of 256 or 512 bits alone, and as `%xmm` at any other, the word's format included. In `GHC.CmmToAsm.X86.CodeGen`, the cases of `getRegister'` for `MO_VS_Abs` and `MO_VF_Sqrt` ([lines 1056--1069][u57f]) reach `vector_int64_abs_avx512` and `vector_float_sqrt_avx` and, by section 1.11's bug, SSE functions at 256 and 512 bits too ([lines 1250--1336][u57g]), each of which forms its instructions' format from the vector's length and lane width.

**Reproducer.** On x86-64:

```haskell
{-# LANGUAGE MagicHash #-}
module Sq where
import GHC.Prim (DoubleX4#, sqrtDoubleX4#)
f :: DoubleX4# -> DoubleX4#
f x = sqrtDoubleX4# x
```

```
ghc -S -fforce-recomp -O -mavx2 Sq.hs -o Sq.s; as Sq.s -o Sq-as.o; llvm-mc-18 -filetype=obj Sq.s -o Sq-mc.o
```

The output has `vsqrtpd %ymm1,%xmm1`, and GNU as stops with:

```
Sq.s:14: Error: register type mismatch for `vsqrtpd'
```

and `llvm-mc-18` with `Sq.s:14:16: error: invalid operand for instruction`. `ghc -c` fails with the GNU as error at `-O` and at `-O0`, where the output has `vsqrtpd %ymm1,%xmm0`. The module `Ab`, the same with `Int64X4#` and `absInt64X4#`, has `vpabsq %ymm1,%xmm1` at `-O -mavx512f -mavx512vl`, which GNU as rejects with ``Error: register type mismatch for `vpabsq'`` and `llvm-mc-18` with `error: invalid operand for instruction`, and `ghc -c` fails at `-O` and `-O0`. GNU as rejects likewise `vsqrtps %ymm1,%xmm1` for `sqrtFloatX8#` under `-mavx`, `vsqrtps %zmm1,%xmm1` and `vsqrtpd %zmm1,%xmm1` for `sqrtFloatX16#` and `sqrtDoubleX8#` under `-mavx512f`, and `vpabsq %zmm1,%xmm1` for `absInt64X8#` under `-mavx512f -mavx512vl`. The 128-bit `sqrtDoubleX2#` and `absInt64X2#` give `vsqrtpd %xmm1,%xmm1` and `vpabsq %xmm1,%xmm1`, which assemble. Where section 1.11's bug emits SSE instructions at 256 and 512 bits, the destination of those printed by `pprFormatOpReg` is an `xmm` register too, as in `pabsb %ymm1,%xmm1` for `absInt8X32#` under `-mavx2`, `psubq %ymm0,%xmm1` for `absInt64X4#` under `-mavx2` and `sqrtpd %ymm1,%xmm1` for `sqrtDoubleX4#` at `-O` without a flag. Under an i386 target description, with `NoImplicitPrelude`, at `-O0` and `-O`, `sqrtDoubleX4#` under `-mavx2` gives `vsqrtpd %ymm0,%xmm0` and `sqrtDoubleX8#` under `-mavx512f` `vsqrtpd %zmm0,%xmm0`. There `absInt64X4#` under `-mavx512f -mavx512vl` gives `vpabsq %ymm0,%xmm0`, and `i686-linux-gnu-as --32` rejects each of the three.

**What goes wrong.** `pprFormatOpReg` prints its first operand at the instruction's format and its register at the word's format, at which `ppr_reg_float` prints a vector register as an `xmm` one. At a scalar floating-point or 128-bit vector format the destination is an `xmm` register anyway, so the register printed is the right one. At 256 or 512 bits the source is printed as a `ymm` or `zmm` register and the destination as an `xmm` one, a pairing that no form of `vsqrtpd` or `vpabsq` has; !16836, the open draft that section 1.11 names, would cure this bug, as read in its files, printing the destination at the instruction's format. The cases for the SSE instructions named above print likewise where section 1.11's bug gives them a 256-bit or 512-bit format. As read in the code, of the other cases that print by `pprFormatOpReg`, `PSRA` gets a 256-bit format only through section 1.11's bug, the case for `XCHG` is section 2.17's, and the rest get a scalar or 128-bit format alone, while a wide division without AVX, which would reach `FDIV`, stops at a sorry such as `256-bit wide vectors require -mavx2`, as shown for `divideDoubleX4#`.

**Affected.** i386 and x86-64, for the 256-bit and 512-bit vector square roots and integer absolute values, shown at `-O` and, for those tried, at `-O0`, in no release, as those primops came with 476c4cdf25 and 709448c02a, first in the pre-release 10.0.1-alpha1, 9.6.7 to 9.14.1 exporting neither `sqrtDoubleX4#` nor `absInt32X8#`.

### 1.11. i386 and x86-64: `getRegister'` can compile a 256-bit or 512-bit vector square root or integer absolute value to SSE instructions, which the assembler rejects

**What happens.** On x86-64, `absInt64X4#` under `-mavx2` compiles at `-O` to `pcmpgtq %ymm1,%xmm0`, `pxor %ymm0,%ymm1` and `psubq %ymm0,%xmm1`, SSE instructions that GNU as 2.42 and `llvm-mc-18` reject, and `ghc -c` fails in the assembler, shown at `-O0` and `-O`. The other 256-bit and 512-bit integer absolute values tried, at 32-bit lanes and at 64-bit lanes without `-mavx512vl`, and the square roots tried without AVX compile to SSE instructions that both reject, shown at `-O` and, under `-mavx2` and `-mavx512f`, at `-O0`, where the others stop at a sorry first. On i386 the primops tried compile likewise, shown under an i386 target description at `-O0` and `-O`, and `i686-linux-gnu-as --32` and `llvm-mc-18` reject the output.

**Where.** In `GHC.CmmToAsm.X86.CodeGen`, the cases of `getRegister'` for `MO_VS_Abs` and `MO_VF_Sqrt` ([lines 1056--1069][u58a]) test the lane width and the extensions bound above them ([lines 957--961][u58b]) but not the vector's length, and so not its width in bits. At lanes of 8 to 32 bits they reach `vector_int_abs_ssse3` under SSSE3 and `vector_int_abs_sse2` otherwise, at 64-bit lanes without AVX-512VL `vector_int64_abs_sse42` under SSE4.2 and `vector_int64_abs_sse2` otherwise, and without AVX `vector_float_sqrt` ([lines 1250--1336][u58c]), each of which emits its SSE instructions at a format formed from the vector's length. `GHC.CmmToAsm.X86.Ppr` prints `MOVDQU` ([line 1081][u58d]) and `PXOR` ([line 1099][u58e]) with both operands at that format, and `PABS`, `PCMPGT`, `PSUB` and others by section 1.10's `pprFormatOpReg`.

**Reproducer.** On x86-64:

```haskell
{-# LANGUAGE MagicHash #-}
module AbsQ where
import GHC.Prim (Int64X4#, absInt64X4#)
f :: Int64X4# -> Int64X4#
f x = absInt64X4# x
```

```
ghc -S -fforce-recomp -O -mavx2 AbsQ.hs -o AbsQ.s; as AbsQ.s -o AbsQ-as.o; llvm-mc-18 -filetype=obj AbsQ.s -o AbsQ-mc.o
```

The output has `pcmpgtq %ymm1,%xmm0`, `pxor %ymm0,%ymm1` and `psubq %ymm0,%xmm1` at its lines 15 to 17, and GNU as prints:

```
AbsQ.s:15: Error: operand size mismatch for `pcmpgtq'
AbsQ.s:16: Error: operand type mismatch for `pxor'
AbsQ.s:17: Error: operand type mismatch for `psubq'
```

and `llvm-mc-18` prints `error: invalid operand for instruction` for each of the three lines. `ghc -c` fails with the GNU as errors at `-O` and at `-O0`, where the output also has `movdqu %ymm1,%ymm2`, which both assemblers reject. At `-O`, under `-mavx2` `absInt32X8#` gives `pabsd %ymm1,%xmm1`, and under `-mavx512f` `absInt32X16#` gives `pabsd %zmm1,%xmm1` and `absInt64X8#` `pcmpgtq %zmm1,%xmm0`, `pxor %zmm0,%zmm1` and `psubq %zmm0,%xmm1`, which both reject, and at `-O0` these three are rejected likewise. Without a flag, at `-O`, `absInt32X8#` gives `pcmpgtd %ymm1,%xmm0`, `pxor %ymm0,%ymm1` and `psubd %ymm0,%xmm1`, `absInt64X4#` `pxor %ymm0,%ymm1` and `psubq %ymm0,%xmm1` after a `pshufd` and a `psrad` at `xmm`, and `sqrtDoubleX4#` `sqrtpd %ymm1,%xmm1`, and both assemblers reject the instructions named at `ymm` and the output for the 512-bit forms of the three. At `-O0` each of those six stops with the sorry `256-bit wide vectors require -mavx2` or `512-bit wide vectors require -mavx512f`. Written by hand with both operands at 256 or at 512 bits, each SSE instruction these functions emit, such as `pabsd %ymm0,%ymm1`, `pcmpgtq %zmm0,%zmm1` and `sqrtpd %ymm0,%ymm1`, is rejected by GNU as and `llvm-mc-18`, which assemble the VEX and EVEX forms tried at the same widths, such as `vpabsd %ymm0,%ymm1` and `vpsubq %zmm0,%zmm1,%zmm1`. GNU as under `-march=generic64+avx512f` assembles `vpabsq %zmm0,%zmm1` and rejects its 256-bit and 128-bit forms. Under an i386 target description, with `NoImplicitPrelude`, `absInt32X8#` under `-mavx2` gives `pabsd %ymm0,%xmm0` at `-O0` and `-O`, and `absInt64X4#` under `-mavx2` gives at `-O` `pcmpgtq %ymm0,%xmm1`, `pxor %ymm1,%ymm0` and `psubq %ymm1,%xmm0`, which `i686-linux-gnu-as --32` and `llvm-mc-18` reject. They reject likewise the output at `-O0` of `absInt64X4#` under `-mavx2` and at both levels that of `absInt32X16#` and `absInt64X8#` under `-mavx512f`, and at `-O` that of `absInt32X8#`, `absInt64X4#` and `sqrtDoubleX4#` without a flag.

**What goes wrong.** As read in the code, at lanes of 8 to 32 bits both branches of the case for `MO_VS_Abs` reach SSE code at any length, `PABS` or the `PCMPGT` sequence, and the case for `MO_VF_Sqrt` reaches the SSE `SQRT` wherever `avx` is false. At 64-bit lanes the case reaches `VPABS` only under `avx512vl`, which the 512-bit `vpabsq` does not need, so that `absInt64X8#` under `-mavx512f` gets the SSE4.2 sequence. This holds apart from section 1.10's bug, by which `pprFormatOpReg` prints the destination of `PABS`, `PCMPGT`, `PSUB` and others as an `xmm` register: `MOVDQU` and `PXOR`, printed with both operands at the vector's width, are rejected too, as `movdqu %ymm1,%ymm2` and `pxor %ymm0,%ymm1` show, and with section 1.10 fixed the others would be rejected likewise, as the lines written by hand show. As read in the code, at `-O0` the sorry of `movInstr` ([lines 1125--1137][u58f]) stops a 256-bit vector without `-mavx2` and a 512-bit one without `-mavx512f`, flags under which `ssse3`, `sse42` and `avx` hold, so that there, of the SSE functions, `vector_int_abs_ssse3` and `vector_int64_abs_sse42` alone are reached. #27767 reports another 256-bit operation accepted and miscompiled, `fmaddDoubleX4#` under `-mavx2`, and !16836, an open draft naming it, as read in its files, would cure this bug, keeping the SSE code for 128-bit vectors alone and stopping a wider one that the enabled extensions cannot compile with a sorry.

**Affected.** i386 and x86-64, for the 256-bit and 512-bit vector integer absolute values at lanes of 8 to 32 bits and, without `-mavx512vl`, at 64-bit lanes, and for the square roots without AVX, shown at `-O` and, under `-mavx2` and `-mavx512f`, at `-O0`, in no release, as the cases and their primops came with 476c4cdf25 and 709448c02a, first in the pre-release 10.0.1-alpha1, 9.6.7 to 9.14.1 exporting none of `sqrtDoubleX4#`, `absInt32X8#` and `absInt64X4#`.

## 2. Other effects on x86-64 or AArch64, and severe ones reached only from Cmm outside the RTS

### 2.1. Under `-g`, `-fobject-determinism` leaves the order of `.debug_info` to the unique supply, through `cmmDebugGen`'s maps keyed by `CmmTickScope`

**What happens.** Under `-g -fobject-determinism`, the object's `.debug_info` section differs between a compile with `-dinitial-unique=16777215 -dunique-increment=-1` and a default one, the same DIE names coming in another order. This was shown on x86-64 at `-O0`, `-O1` and `-O2`, where every other code, data and DWARF section compared is identical between the two objects. Without `-g`, the two objects are identical at each of these levels.

**Where.** `cmmDebugGen` in `GHC.Cmm.DebugBlock` ([lines 106--194][u01a]) takes its top-level scopes and its `scopeMap` from `blockCtxs`, a `Map` keyed by `CmmTickScope` that `blockContexts` ([lines 201--228][u01b]) builds. The `Ord CmmTickScope` instance in `GHC.Cmm.Node` ([lines 900--907][u01c]) compares the scopes' uniques by `nonDetCmpUnique`, and `GHC.Cmm.UniqueRenamer` leaves tick scopes as they are, `detRenameCmmTick = pure` ([lines 256--258][u01d]).

**Reproducer.**

```haskell
module W where
f True = ()
```

```
for g in -g nog; do for v in d p; do
  X=""; [ $v = p ] && X="-dinitial-unique=16777215 -dunique-increment=-1"
  G=$g; [ $g = nog ] && G=""
  rm -rf w$g$v; mkdir w$g$v
  ghc -c $G -fobject-determinism $X -odir w$g$v -hidir w$g$v W.hs
done; done
cmp wnogd/W.o wnogp/W.o && echo "no -g: objects identical"
for s in .text .data .debug_info .debug_line .debug_frame .debug_aranges; do
  objcopy --dump-section $s=wgd.bin w-gd/W.o x.o; objcopy --dump-section $s=wgp.bin w-gp/W.o x.o
  cmp -s wgd.bin wgp.bin && echo "-g $s same" || echo "-g $s DIFFER"; rm -f wgd.bin wgp.bin x.o
done
for v in d p; do readelf --debug-dump=info w-g$v/W.o | grep DW_AT_name | sed 's/.*: //' > names$v.txt; done
cmp -s namesd.txt namesp.txt || echo "names unsorted differ"
sort namesd.txt > sd.txt; sort namesp.txt > sp.txt; cmp -s sd.txt sp.txt && echo "names sorted equal"
```

```
no -g: objects identical
-g .text same
-g .data same
-g .debug_info DIFFER
-g .debug_line same
-g .debug_frame same
-g .debug_aranges same
names unsorted differ
names sorted equal
```

At `-O0`, the default, the two `-g` objects differ in `.debug_info` alone, and their 8 `DW_AT_name` values differ in order only, `_blk_Q16` and `_blk_Q13` being swapped.

**What goes wrong.** The renamer renames labels and local registers but not tick scopes, so the scopes' uniques still follow the unique supply. `Map.toList blockCtxs` follows their `Ord`, and so do `topScopes`, the list of top-level `DebugBlock`s that `cmmDebugGen` returns, and each scope's list of children in `scopeMap`. `dwarfGen` orders the procedures by their renamed entry labels but keeps the order of the `DebugBlock`s nested in each, so the lexical-block DIEs follow the scopes' uniques, and `-g1`, which drops the nested blocks, leaves the two objects identical. #28127 gives this symptom as an exception, under `-g`, to the determinism that `-fobject-determinism` provides and that a comment at `Ord CmmTickScope` says is not supported.

**Affected.** Every target that emits DWARF, under `-g` or `-g3` with `-fobject-determinism`, not `-g1`, since 9.12.1, the first release with the renaming pass and the flag, as read in the code, shown on x86-64 at `-O0`, `-O1` and `-O2`.

### 2.2. i386 and x86-64: under `-g` with `-fasm-shortcutting`, `build_mapping` does not shortcut a jump-only block that also holds a `LOCATION` or an `UNWIND`

**What happens.** Under `-g` with `-fasm-shortcutting`, which is on by default at `-O2`, a block holding only a jump is not shortcut where `-g` gives it a `LOCATION` or an `UNWIND`, so the code jumps through it and, unless `-finfo-table-map` drops the CFG, the CFG differs from the one without `-g`. This was shown at `-S -O2` on x86-64 Linux and under an x86-64 Windows (mingw) target description, where without `-g` `-fasm-shortcutting` changes the assembly and with `-g` it changes nothing. The cost is in speed and code size alone, on i386 and x86-64 but not Darwin.

**Where.** `shortcutBranches` in `GHC.CmmToAsm` ([lines 819--838][u03a]) calls `build_mapping` ([lines 840--875][u03b]), whose `split` shortcuts a block only where it is `BasicBlock id [insn]`, a single instruction. `basicBlockCodeGen` in `GHC.CmmToAsm.X86.CodeGen` puts a `LOCATION` at the head of a block with a source note ([lines 188--195][u03c]), and a `CmmUnwind` becomes an `UNWIND` ([lines 298--305][u03d]).

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module G where
import GHC.Exts
g :: Int -> Int -> State# RealWorld -> (# State# RealWorld, Int #)
g x y s = case (case x of 1 -> touch# y s; 2 -> touch# x s; _ -> s) of
  s1 -> (# s1, div x y + mod x y #)
```

```
for v in "" -g; do for s in -fasm-shortcutting -fno-asm-shortcutting; do
  ghc -S -O2 $v $s -o G-linux$v$s.s G.hs
done
cmp -s G-linux$v-fasm-shortcutting.s G-linux$v-fno-asm-shortcutting.s && echo "linux$v: -fasm-shortcutting changes nothing" || echo "linux$v: -fasm-shortcutting changes the assembly"
done
```

```
linux: -fasm-shortcutting changes the assembly
linux-g: -fasm-shortcutting changes nothing
```

Without `-g`, `-fasm-shortcutting` leaves no jump-only block, the `jne` going to `.LcTe` directly. With `-g`, under either flag, the block stays after `jne .LcTl`:

```
.LcVL:
	.loc 1 6 9

.Ln1l:
	jmp .LcTl
```

Under an x86-64 Windows (mingw) target description the same commands, with `mingw` for `linux`, print the same two verdicts, and the block carries an `UNWIND` alone, `.LcVL:`, `.Ln1t:` and `jmp .LcTl` with no `.loc`.

**What goes wrong.** `split`'s first two equations match a block of exactly one instruction that `canShortcut` accepts. Under `-g`, `basicBlockCodeGen` prepends a `LOCATION` to a block with a source note, and a `CmmUnwind` becomes an `UNWIND`, neither of which emits code. A jump-only block then holds two instructions and falls to `split`'s third equation, which keeps it, and the CFG update in `shortcutWeightMap` finds no cut for it. #27687 reports `-g1` changing the code through another cause, at `-O1`, where `-fasm-shortcutting` is off. The draft !17008, as read in its diff, lets `shortcutBranches` run on Darwin and leaves `split`'s equations as they are.

**Affected.** i386 and x86-64, the only targets whose `canShortcut` accepts a jump, under `-g` with `-fasm-shortcutting`, since 7.10.1, the first release in which `-g` emits `LOCATION`, the shortcutting running at `-O` and above before 8.6.1, which added the flag, but not on Darwin from 9.4.5, nor in 9.6.5 to 9.6.7, which disable the flag, shown on x86-64 Linux and Windows at `-O2 -g` and read in the code for i386.

### 2.3. i386 and x86-64: under `-fasm-shortcutting`, `shortcutWeightMap` deletes the edge to a block shortcut to a tail call's label

**What happens.** Under `-fasm-shortcutting`, where a block B whose only instruction is a tail call's jump to a label is shortcut away, the CFG loses the edge from its predecessor A, while A's branch in the code now jumps to the label, so the CFG lacks an edge the code has. This was shown on x86-64 from Haskell at `-O2`, where `-dasm-lint` passes, no cost in speed being shown. Another edge lost in `update_from_edge` is section 2.4's, where two edges that come to share a target become one.

**Where.** `canShortcut` in `GHC.CmmToAsm.X86.Instr` ([lines 1515--1518][u05a]) accepts `JMP (OpImm imm)` as a jump to `DestImm imm`, and `shortcutBranches` in `GHC.CmmToAsm` ([lines 819--838][u05b]) passes the cuts to `shortcutWeightMap` in `GHC.CmmToAsm.CFG` ([lines 319--368][u05c]) through `getJumpDestBlockId`, which gives `Nothing` for an immediate. `shortcutWeightMap`'s `update_from_edge` ([lines 358--368][u05d]) deletes an edge whose target is cut to `Nothing`, as Note [Updating the CFG during shortcutting] ([lines 302--309][u05e]) says it does.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash #-}
module S where
import GHC.Exts
g x = x +# 1#
{-# NOINLINE g #-}
f x = case x of 0# -> 1#; _ -> g x
```

```
ghc -S -O2 -dasm-lint -ddump-cfg-weights -ddump-to-file -dumpdir ds/ -o S.s S.hs
```

In `ds/S.dump-cfg-weights`, `f`'s Native CFG has the edges `cwL -> cwJ` and `cwL -> cwK`, and its Final CFG `cwL -> cwJ` alone, while the code branches to `g`:

```
S_f_info:
.LcwL:
	testq %r14,%r14
	jne S_g_info
.LcwJ:
	movl $1,%ebx
	jmp *(%rbp)
```

With `-fno-asm-shortcutting` the Final CFG keeps both edges, and the code has `je .LcwJ` and `.LcwK: jmp S_g_info`. Under `-g1` or `-g` the Final CFG keeps both edges as well, the block `.LcwO:` holding an `UNWIND` before its `jmp S_g_info`, which section 2.2's bug keeps from being shortcut.

**What goes wrong.** With tables next to code a tail call's jump to a label, unless it goes through a symbol pointer, is a `JMP (OpImm imm)`, which `canShortcut` accepts, so `build_mapping` makes it a cut to `DestImm`. `getJumpDestBlockId` gives `Nothing` for that destination, so `shortcutWeightMap` maps B to `Nothing` and `update_from_edge` drops the edge A -> B, while the code's branch now targets the label. B had no out-edges, so no edge replaces the one dropped. The Note's paragraph on an immediate target expects this case only without tables next to code. #28138 reports another consequence of the same cut, an assembler error under `-fPIC` where a jump table's entry is shortcut to such a label, and its draft fix !17008, as read in its diff, keeps a relative jump table's targets as blocks and lets `shortcutBranches` run on Darwin, leaving the deletion of this edge as it is.

**Affected.** i386 and x86-64, the only targets whose `canShortcut` accepts a jump, under `-fasm-shortcutting`, the default at `-O2`, since 8.8.1, where `applyMapping` did before 9.0.2 what `update_from_edge` does, but not on Darwin from 9.4.5, in 9.6.5 to 9.6.7, which disable the flag, or under `-finfo-table-map` from 9.4.1, which drops the CFG, shown on x86-64 from Haskell at `-O2`.

### 2.4. i386 and x86-64: under `-fasm-shortcutting`, `shortcutWeightMap` merges two edges that come to share a target and keeps only one edge's weight

**What happens.** Under `-fasm-shortcutting`, where an edge A -> B is redirected to A -> C and A already has an edge to C, or another edge redirected to C, the two edges become one that keeps the weight of only one of them, not their sum. The cost is in speed alone, through the block layout that follows the CFG. This was shown on x86-64 from Haskell at `-O2` as a missing edge, and the lost weight under `-O2 -fno-cmm-static-pred`.

**Where.** `shortcutWeightMap` in `GHC.CmmToAsm.CFG` ([lines 319--368][u06a]) rebuilds each kept block's edges in `update_edge` ([lines 350--356][u06b]) by folding `update_from_edge` ([lines 358--368][u06c]) over the block's targets. Both of `update_from_edge`'s cases that keep an edge insert by `mapInsert` into the same map.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module Sc (f) where
import GHC.Exts
f n x s = (# if isTrue# n then touch# x s else s, 0# #)
```

```
ghc -c -O2 -ddump-cfg-weights -ddump-asm -ddump-to-file -dumpdir D-O2/ Sc.hs
```

The `touch#` side is a bare jump after allocation, and `f`'s final CFG is:

```
Sc.f_entry:
digraph {
	cxU -> cxO[label="1.00000",weight="1.00000"];
}
```

With `-fno-asm-shortcutting` it has three edges, `cxU -> cxO`, `cxU -> cxP` and `cxP -> cxO`. With `-fno-cmm-static-pred` it has `cxU -> cxO[label="800.00000",weight="800.00000"]` alone, where `-fno-cmm-static-pred -fno-asm-shortcutting` gives `cxU -> cxO` at 799, `cxU -> cxP` at 801 and `cxP -> cxO` at 1000. Under `-g1` or `-g` the final CFG keeps three edges, the block that `-fasm-shortcutting` cuts without `-g` holding an `UNWIND`, which section 2.2's bug keeps from being shortcut.

**What goes wrong.** A target in the cuts is inserted under its new target C with its own `EdgeInfo`, and a target left alone is inserted under itself with its own. Where C is already a key, the later `mapInsert` replaces the earlier one, so the weights are not summed and the fold's order over A's targets determines which `EdgeInfo` stays. Under static prediction, the default at `-O1` and `-O2`, a block whose edges all merge gets probability 1, the right value, so there the bug shows as a missing edge only, like section 2.3's, where `update_from_edge` deletes the edge to a block shortcut to a tail call's label. The draft !17008, as read in its diff, lets `shortcutBranches` run on Darwin and leaves `update_from_edge` as it is.

**Affected.** i386 and x86-64, the only targets whose `canShortcut` accepts a jump, under `-fasm-shortcutting`, the default at `-O2`, since 8.8.1, where `applyMapping` did before 9.0.2 what `update_from_edge` does, but not on Darwin from 9.4.5, in 9.6.5 to 9.6.7, which disable the flag, or under `-finfo-table-map` from 9.4.1, which drops the CFG, shown on x86-64 from Haskell at `-O2`, the lost weight under `-fno-cmm-static-pred`.

### 2.5. i386 and x86-64: under `-fcmm-static-pred`, `getCfg` tags a test of `CurrentTSO` as `HeapStackCheck`, so a loop with that test is left unpredicted

**What happens.** Under `-fcmm-static-pred`, a loop whose test uses `CurrentTSO` is left unpredicted, every edge of it at weight 1, while the same loop testing a load through an argument is predicted. The cost is in speed alone. This was shown on x86-64 from Haskell at `-O1` and `-O2`.

**Where.** `GHC.CmmToAsm` runs `fixStgRegisters` ([lines 458--459][u07a]) before `getCfgProc` ([line 471][u07b]), and `fixStgRegisters` in `GHC.StgToCmm.CgUtils` ([lines 148--210][u07c]) turns a global register with no machine register into a load at an offset from `BaseReg`. `getCfg` in `GHC.CmmToAsm.CFG` ([lines 664--732][u07d]) tags a branch `HeapStackCheck` where its condition uses `SpLim`, `HpLim` or `BaseReg` ([lines 704--709][u07e]), and `staticBranchPrediction` ([lines 1098--1233][u07f]) skips a branch so tagged, through `isHeapOrStackCheck` ([lines 160--162][u07g]).

**Reproducer.** The two functions are the same counting loop, `gt` on `myThreadId#` and `gm` on `readMutVar#`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module Tt (gt, gm) where
import GHC.Exts
gt t i s = case myThreadId# s of
  (# s1, me #) -> if isTrue# (reallyUnsafePtrEquality# me t) then i else gt t (i +# 1#) s1
gm m t i s = case readMutVar# m s of
  (# s1, me #) -> if isTrue# (reallyUnsafePtrEquality# me t) then i else gm m t (i +# 1#) s1
```

```
ghc -c -O1 -ddump-cmm -ddump-cfg-weights -ddump-to-file -dumpdir D-O1/ Tt.hs
```

`gt`'s test in the Cmm dump is `if (CurrentTSO != _tz5::P64) goto czy; else goto czx;`, and the final CFGs are:

```
Tt.gt_entry:
digraph {
	czr -> czx[label="1.00000",weight="1.00000"];
	czr -> czy[label="1.00000",weight="1.00000"];
	czy -> czr[label="1.00000",weight="1.00000"];
	czz -> czr[label="1.00000",weight="1.00000"];
}
...
Tt.gm_entry:
digraph {
	czO -> czV[label="1.00000",weight="1.00000"];
	czX -> czO[label="1.00000",weight="1.00000"];
	czO -> czW[label="3.00000",weight="3.00000"];
	czW -> czO[label="3.00000",weight="3.00000"];
}
```

At `-O2` the same holds, every edge of `gt`'s loop at 1 and `gm`'s loop edges at 3 and 3.

**What goes wrong.** As read in the code, `fixStgRegisters` makes the loop's test a load at an offset from `BaseReg`, `CurrentTSO` having no machine register on x86-64. `getCfg`'s `branchInfo` folds over the registers the condition uses and tags the branch `HeapStackCheck` on `BaseReg`. `staticBranchPrediction` then skips such a branch in its back-edge case, in its case of two successors and in `applyHeuristic`. The tag was not dumped, so its part in leaving the loop unpredicted is read in the code.

**Affected.** i386 and x86-64, the only targets that keep the CFG after instruction selection, under `-fcmm-static-pred`, the default at `-O1` and `-O2`, and not under `-finfo-table-map` from 9.4.1, which drops the CFG, since 9.0.1, the first release with the flag, and as read in the code in 8.10.1 to 8.10.7, where block layout runs the prediction with no flag, shown on x86-64 from Haskell at `-O1` and `-O2`.

### 2.6. i386 and x86-64: under `-fcmm-static-pred`, `staticBranchPrediction` predicts a back edge taken against a `likely: False` annotation

**What happens.** Under `-fcmm-static-pred`, a latch's branch annotated `(likely: False)` towards its back edge has the back edge predicted taken all the same, its weight above the exit's. The cost is in speed alone. This was shown on x86-64 from Haskell at `-O2 -fregs-graph` and from Cmm at `-O1`.

**Where.** `staticBranchPrediction` in `GHC.CmmToAsm.CFG` ([lines 1098--1233][u08a]), in its case for a mix of back edges and other successors ([lines 1114--1124][u08b]), tests no likelihood, its only exemption being a heap or stack check. Note [Static Branch Prediction] ([lines 1056--1087][u08c]) describes the prediction.

**Reproducer.** A loop on `compareByteArrays#`, whose test carries `(likely: False)`:

```haskell
{-# LANGUAGE MagicHash #-}
module Lk (go) where
import GHC.Exts
go a n = if isTrue# n then go a (compareByteArrays# a 0# a 0# 1#) else 0#
```

```
ghc -c -O2 -fregs-graph -ddump-cmm -ddump-cfg-weights -ddump-asm -ddump-to-file -dumpdir D-O2-fregs-graph/ Lk.hs
```

The test is `if (_cxK::P64 == _cxL::P64) (likely: False) goto cxM; else goto cxN;`, and `cxM`, holding only a move that `-fregs-graph` coalesces away, is shortcut into the back edge `cxF -> cxx` of the final CFG:

```
Lk.go_entry:
digraph {
	cxF -> cxN[label="0.37500",weight="0.37500"];
	cxN -> cxx[label="0.37500",weight="0.37500"];
	cxx -> cxG[label="1.00000",weight="1.00000"];
	cxH -> cxx[label="1.00000",weight="1.00000"];
	cxF -> cxx[label="2.62500",weight="2.62500"];
	cxx -> cxF[label="3.00000",weight="3.00000"];
}
```

With `-fno-asm-shortcutting` the branch has `cxF -> cxM` at 0.75000 against `cxF -> cxN` at 2.25000. With the linear allocator a fixup block stays on that edge, so the back edge leaves the fixup block and not the branch. At `-O1` with the linear allocator the bug shows from Cmm:

```
#include "Cmm.h"
fl (W_ x, W_ y) { loop: if (x > 100) { x = x - 1; } else { x = x + 2; } if (x != W_[y]) (likely: False) { goto loop; } else { goto out; } out: return (x); }
```

```
ghc -c -O1 -fcmm-static-pred -ddump-cfg-weights -ddump-cmm -ddump-to-file -dumpdir D/ lk.cmm
```

The latch's branch is `if (_c1::I64 != I64[_c2::I64]) (likely: False) goto c3; else goto c9;`, for which `getCfg` gives the back edge `c5 -> c3` weight 300 and the exit `c5 -> c9` weight 900. Under `-fcmm-static-pred` the final CFG has `c5 -> c3` at 7 and `c5 -> c9` at 1, and under `-fno-cmm-static-pred` at 700 and 900.

**What goes wrong.** For a node with back edges and other successors, the case's guard `not (null m) && length m < length successors` holds, and it sets the back edges' weights to shares of `pred_LBH` and the other successors' to the rest. It does so whatever `likelyCondWeight` and `unlikelyCondWeight` `getCfg` gave the edges from the annotation, and only a branch tagged `HeapStackCheck` escapes it.

**Affected.** i386 and x86-64, the only targets that keep the CFG after instruction selection, under `-fcmm-static-pred`, the default at `-O1` and `-O2`, and not under `-finfo-table-map` from 9.4.1, which drops the CFG, since 9.0.1, the first release with the flag, and as read in the code in 8.10.1 to 8.10.7, where block layout runs the prediction with no flag, shown on x86-64 from Haskell at `-O2 -fregs-graph` and from Cmm at `-O1`.

### 2.7. i386 and x86-64: under `-fcmm-static-pred`, `ohPredicts` predicts a constructor-tag test unlikely where its true side stays in the loop

**What happens.** Under `-fcmm-static-pred`, in a lookup over `data M = Bin !Int M | Tip`, the tag test `if (_tFG::P64 & 7 == 1) goto cGC; else goto cGv;`, whose true side, tag 1 being `Bin`, stays in the loop, is predicted unlikely, at 0.3 against 0.7. The cost is in speed alone. This was shown on x86-64 at `-O1` and `-O2`.

**Where.** `staticBranchPrediction` in `GHC.CmmToAsm.CFG` ([lines 1098--1233][u09a]) applies the opcode heuristic `ohPredicts` ([lines 1214--1224][u09b]) through `applyHeuristic` ([line 1151][u09c]). Its guards require a `CmmCondBranch` with no likelihood whose condition is an `MO_Eq` with a literal operand.

**Reproducer.**

```haskell
module Lt where
data M = Bin !Int M | Tip
look !k (Bin kx l) = if k == kx then Just l else look k l
look _ _ = Nothing
```

```
ghc -c -O1 -ddump-cmm -ddump-cfg-weights -ddump-to-file -dumpdir D-O1/ Lt.hs
```

The tag test is `if (_tFG::P64 & 7 == 1) goto cGC; else goto cGv;`, and the final CFG gives its looping side `cGo -> cGC` 114.9985 against 269.0015 for `cGo -> cGv`. At `-O2` the weights are the same. A membership test over the same type, `mem !k (Bin kx l) = k == kx || mem k l` with `mem _ Tip = False`, compiles at `-O1` to the tag test `if (_tFf::P64 & 7 != 1) goto cG4; else goto cG3;`, which `ohPredicts`, as read in the code, leaves alone, an `MO_Ne` failing its guard.

**What goes wrong.** `ohPredicts` treats every unannotated equality with a literal as the heuristic's unlikely case, `if fst s1 == ltrue then Just 0.3 else Just 0.7`, so the true side of `tag == 1` gets 0.3. In a traversal of a type whose first constructor is the recursive one, as `Bin` is, equality is the likely side. Where the true edge has been redirected to the successor with the smaller label, section 2.8's bug in `ohPredicts` gives each side the other's prediction instead.

**Affected.** i386 and x86-64, the only targets that keep the CFG after instruction selection, under `-fcmm-static-pred`, the default at `-O1` and `-O2`, and not under `-finfo-table-map` from 9.4.1, which drops the CFG, since 9.0.1, the first release with the flag, and as read in the code in 8.10.1 to 8.10.7, where block layout runs the prediction with no flag, shown on x86-64 at `-O1` and `-O2`.

### 2.8. i386 and x86-64: under `-fcmm-static-pred`, `ohPredicts` swaps a branch's two predictions where its true edge has been redirected to the successor with the smaller label

**What happens.** Under `-fcmm-static-pred`, where a branch's true edge has been redirected to another block whose label is the smaller of the two successors', `ohPredicts` gives each side the other's prediction. The cost is in speed alone. This was shown on x86-64 from Cmm at `-O0 -fasm-shortcutting -fcmm-static-pred`, and from Haskell at plain `-O2` in nofib's ida and fluid.

**Where.** `ohPredicts` in `GHC.CmmToAsm.CFG` ([lines 1214--1224][u10a]) compares the successor with the smaller label against the `ltrue` of the branch's `CmmSource`. A true edge is redirected, keeping its old `EdgeInfo`, by `addNodesBetween` ([lines 585--609][u10b]) for a fixup block, by `addPreentryBlock` ([lines 386--400][u10c]) and by `shortcutWeightMap` ([lines 319--368][u10d]).

**Reproducer.** In this procedure the true side's block `b` holds a dead assignment and is shortcut to `j`, whose label comes first and so gets the smaller unique:

```
#include "Cmm.h"
f (W_ x, W_ y, W_ z) { W_ t; goto j0; j: R1 = z + 1; jump g [R1]; j0: if (x == 7) { goto b; } else { goto c; } b: t = y; goto j; c: if (y > z) { goto j; } R1 = z + 2; jump g [R1]; }
```

```
ghc -c -O0 -fasm-shortcutting -fcmm-static-pred -ddump-cmm -ddump-cfg-weights -ddump-to-file -dumpdir D/ oh4.cmm
```

The test is `if (_c1::I64 == 7) goto c7; else goto c9;`, and the final CFG gives its true side, shortcut to `c5`, 0.69947 and its false side 0.30053:

```
f:
digraph {
	c9 -> c5[label="0.15007",weight="0.15007"];
	c9 -> ce[label="0.15045",weight="0.15045"];
	cf -> c9[label="0.30053",weight="0.30053"];
	cf -> c5[label="0.69947",weight="0.69947"];
}
```

With `-fno-asm-shortcutting` the true side gets 0.30000 and the false side 0.70000. The same procedure with `j`'s block last, as the control, gives the true side 0.29948 and the false side 0.70052 under `-fasm-shortcutting`.

From Haskell, nofib's spectral/hartel/ida at the commit `d4750745a9` that master 56bb91d95f pins, whose `Main.hs` includes `../Fast2haskell.hs`, compiled in its directory at plain `-O2`, where `-dasm-lint` passes:

```
ghc -c -O2 -dasm-lint -ddump-cmm -ddump-cfg-weights -ddump-asm -ddump-to-file Main.hs
```

The test `if (R1 == (-1)) goto c5ob; else goto n2K;`, from `rem` in `$wf_rnd_shift`, has a true block `_t4FP::P64 = _t4FQ::P64; goto c5k4;` that is shortcut to `c5k4`, and the final CFG gives the true side 0.18375 and the false side 0.07895:

```
.L$wf_rnd_shift_r4BJ_entry:
digraph {
...
	c5o3 -> n2K[label="0.07895",weight="0.07895"];
...
	c5o3 -> c5k4[label="0.18375",weight="0.18375"];
...
}
```

Under `-O2 -fno-asm-shortcutting` the true side gets 0.07867 and the false side 0.18403. In the same commit's real/fluid `Chl_decomp.hs` at `-O2`, six `& 7 == 1` tests, each true block a single move, each give the true side 0.67726 against 0.29098, the reverse of what section 2.7's tag test gets, and none does so under `-fno-asm-shortcutting`.

**What goes wrong.** `s1` is the successor with the smaller label, and the edge keeps its `CmmSource`, whose `CmmCondBranch` names the original `ltrue`. Once the true edge ends at another block, `fst s1 == ltrue` is `False` whichever successor `s1` is. So the 0.7 goes to `s1` even where `s1` is the true side's new target. !16891, an open draft, fixes the bug by its commit "Use one estimator of block frequencies for the layout and the allocator", which records on the edge that `getCfg` makes for a `CmmCondBranch`'s true target that it is the true side, in `BranchInfo`'s new `NoInfoTrue` and `HeapStackCheckTrue`, a record that every redirection keeps with the `EdgeInfo`, and has `ohPredicts` give the 0.7 or 0.3 by that side rather than by comparing `s1` with `ltrue`; with its compiler `oh4.cmm` under `-fasm-shortcutting` gives the true side 0.29948 and the false side 0.70052, the control's figures.

**Affected.** i386 and x86-64, the only targets that keep the CFG after instruction selection, under `-fcmm-static-pred`, the default at `-O1` and `-O2`, and not under `-finfo-table-map` from 9.4.1, which drops the CFG, since 9.0.1, the first release with the flag, and as read in the code in 8.10.1 to 8.10.7, where block layout runs the prediction with no flag, the redirection by `addPreentryBlock` being master's alone, shown on x86-64 from Cmm at `-O0 -fasm-shortcutting -fcmm-static-pred`, and from Haskell at `-O2` (nofib's ida and fluid).

### 2.9. i386 and x86-64: under `-fcmm-static-pred`, `calcFreqs` gives a loop nest weights that depend on which latch has the larger label

**What happens.** Under `-fcmm-static-pred`, in a loop nest, the weights `calcFreqs` gives depend on which loop's latch has the larger label. Of two forms of one Haskell loop nest, differing only in the inner test, the one whose outer latch has the larger label gets the outer back edge 384, the inner 1152 and the exit 128, and the other gets 3, 9 and 1. This was shown on x86-64 from Haskell at `-O1` and from Cmm at `-O1` and `-O2`, and the cost is in speed alone.

**Where.** `mkGlobalWeights` in `GHC.CmmToAsm.CFG` ([lines 1023--1035][u11a]) takes the back edges and loop bodies from `loopInfo` ([lines 901--970][u11b]), which lists the back edges in `edgeList`'s order, and hands them to `calcFreqs` ([lines 1267--1407][u11c]) in that order. `calcFreqs` runs one pass per loop in that order ([lines 1366--1369][u11d]).

**Reproducer.** Two forms of one loop nest, differing only in the inner test:

```haskell
module A4 where
f :: Int -> Int
f n = if n == 0 then 0 else g n
  where
    g j = if j > 0 then g (j - 1) else f (n - 1)
```

```haskell
module B4 where
f :: Int -> Int
f n = if n == 0 then 0 else g n
  where
    g j = if j <= 0 then f (n - 1) else g (j - 1)
```

```
ghc -c -O1 -ddump-cfg-weights -ddump-to-file -dumpdir D_a4/ a4.hs
```

In the final CFG, `A4.$wf_entry`, whose outer latch `cIy` has the larger label, has the outer back edge `cIy -> cI7` at 384, the inner `cIx -> cIr` at 1152 and the exit `cI7 -> cIc` at 128. `B4.$wf_entry` has the outer `cIx -> cI7` at 3, the inner `cIy -> cIr` at 9 and the exit at 1.

From Cmm, in `c.cmm` the outer latch has the larger label:

```
#include "Cmm.h"
nest (W_ p, W_ n, W_ m) {
    W_ s, j;
    s = 0;
  outer:
    if (n == 0) { goto done; }
    j = m;
  inner:
    if (j != 0) { s = s + I64[p]; j = j - 1; goto inner; }
    n = n - 1;
    goto outer;
  done:
    return (s);
}
```

In `a.cmm`, the same loop nest with the inner test inverted, the inner latch has the larger label:

```
#include "Cmm.h"
nest (W_ p, W_ n, W_ m) {
    W_ s, j;
    s = 0;
  outer:
    if (n == 0) { goto done; }
    j = m;
  inner:
    if (j == 0) { goto inner_done; }
    s = s + I64[p];
    j = j - 1;
    goto inner;
  inner_done:
    n = n - 1;
    goto outer;
  done:
    return (s);
}
```

```
ghc -c -O1 -ddump-cfg-weights -ddump-to-file -dumpdir D/ c.cmm
```

In the final CFG of `nest`, `c.cmm` has the outer back edge `cd -> c6` at 448, the inner `cb -> ca` at 1344 and the exit `c6 -> c7` at 64. `a.cmm` has the outer `cb -> c6` at 7, the inner `cd -> ca` at 49 and the exit `c6 -> c7` at 1. The same holds at `-O2`. Compiled with `-dinitial-unique=16777215 -dunique-increment=-1`, which reverses the uniques, the two programs flip: `c.cmm` gets the outer back edge 7, the inner 21 and the exit 1, and `a.cmm` 448, 3136 and 64.

**What goes wrong.** A loop's pass in `calcFreqs` uses the edge probabilities that the passes of the loops nested in it should already have turned into cycle probabilities. So an outer loop processed first uses the inner back edge's plain branch probability. `edgeList` ([lines 510--522][u11e]) walks `mapToList` in ascending order and prepends each edge, so the edges come out in descending order of source label, and `loopInfo`'s `backEdges` ([line 950][u11f]) keeps that order. The loop whose latch has the larger label is thus processed first, against the comment "Loops, by nesting, inner to outer" ([line 1365][u11g]), which the open !16269, as read in its diff, replaces by a comment ending "FIXME: 'loops' is not ordered inner first", leaving the order as it is, while !16891, an open draft, fixes the bug by its commit "Hand `calcFreqs` a procedure's loops inner first", which orders a loop nest inner first, and its commit "Use one estimator of block frequencies for the layout and the allocator", which keeps that order, by walking the blocks in reverse postorder backwards, in the estimator that replaces `mkGlobalWeights` and `calcFreqs`, an inner loop's head then coming before its enclosing loop's whatever the labels, and with its compiler `A4` and `B4` get the same weights, the outer back edge 7, the inner 21 and the exit 1, and `c.cmm` and `a.cmm`, under reversed uniques too, 7, 49 and 1. `staticPredCfg` runs on the CFG after register allocation, which holds the linear allocator's fixup blocks, and their labels, tagged `n`, sort above the Cmm labels, tagged `c`, so where the outer latch is one the outer loop is processed first under either unique order, as read in the code.

**Affected.** i386 and x86-64, the only targets that keep the CFG after instruction selection, under `-fcmm-static-pred`, the default at `-O1` and `-O2`, and not under `-finfo-table-map` from 9.4.1, which drops the CFG, since 9.0.1, the first release with the flag, and as read in the code in 8.10.1 to 8.10.7, where block layout runs the prediction with no flag, shown on x86-64 from Haskell at `-O1` and from Cmm at `-O1` and `-O2`.

### 2.10. Under `-g`, `procToDwarf` names the subprogram DIE of a procedure with no source note by its label's unique as a decimal number

**What happens.** Under `-g`, a procedure with no source note gets a subprogram DIE whose `DW_AT_name` is `L` and its label's unique as a decimal number, such as `L7133701809754870220`, a name that occurs nowhere else in the assembly. In a program built with `ghc -g -O`, `llvm-symbolizer-18 --functions=short` at the address of `ZCMain_main_info` prints that number, where the default `--functions=linkage` prints `ZCMain_main_info`. This was shown on x86-64 at `-O0` and `-O`, while gdb and `addr2line -f` do not show the number.

**Where.** `procToDwarf` in `GHC.CmmToAsm.Dwarf` ([lines 175--194][u13a]) takes `dwName` from the source note where there is one and otherwise from `show (dblLabel prc)` ([line 181][u13b]). The fallback applies wherever `dblSourceTick prc` is not a `SourceNote`.

**Reproducer.** `X.hs` is the one line `main = return ()`:

```
ghc -g -O X.hs -o Xexe
nm Xexe | grep ZCMain_main_info
llvm-symbolizer-18 --obj=Xexe --functions=short 0x408820
```

```
0000000000408820 T ZCMain_main_info
L7133701809754870220
??:0:0
```

The address `0x408820` is the one `nm` printed, which moves with the flags and the libraries linked, `-threaded` giving `0x40b2c0`. With the default `--functions=linkage` the symbolizer prints `ZCMain_main_info`, the symbol's name and not the DIE's `DW_AT_linkage_name`. All four subprogram DIEs of the program's `X.o` are named `L` and a decimal number, the last `L7133701809754870220` with the `DW_AT_linkage_name` `_blk_c1bu`. At `0x408820` gdb, stopped at a breakpoint, prints `_blk_c1bu`, the DIE's `DW_AT_linkage_name`, whose form is section 1.8's bug, and `addr2line -f` prints `ZCMain_main_info`. Compiled with `-c`, `T8.hs` has one subprogram DIE, named `L7133701809754867607`:

```haskell
module T8 where
f x = x
```

```
ghc -c -g -O T8.hs; readelf --debug-dump=info T8.o
```

**What goes wrong.** `show` of a `Label` prints its unique as a number, where `ppr` gives the form that the assembly's labels carry. No other line of the assembly carries the label in the form `show` gives, and the open !16947, as read in its diff, keeps that name and writes it inline under abbreviations of its own. Since 9.14.1, as #27943 reports, `cmmDebugGen` takes a scope's source note from the ticks of its blocks but the first, so that a procedure of one block, such as `T8.hs`'s `f`, gets none from its block and reaches the fallback, where 9.12.4 names `f`'s DIE `f`.

**Affected.** Every target that emits DWARF, under `-g`, since 9.2.1, shown on x86-64 at `-O0` and `-O`.

### 2.11. Under `-fregs-graph` or `-fregs-iterative`, `buildGraph` adds each instruction's whole live set as conflicts of each member, so compile time grows as the cube of the number of live values

**What happens.** Under `-fregs-graph` and `-fregs-iterative`, a function holding many values live at once compiles slowly and with much memory. On x86-64 at `-O0`, a function of 1000 `Int#` values, all live until their sum, compiles in 86.49 s with a peak of 2850124 KB under `-fregs-graph` and in 127.98 s under `-fregs-iterative`, against 0.33 s with the linear allocator. With 2100 values and `-fregs-graph`, the compile stops after 11.15 s with `ghc: out of memory` at 5400876 KB, under an 8 GB limit on virtual memory, against 1.03 s with the linear allocator.

**Where.** `buildGraph` in `GHC.CmmToAsm.Reg.Graph` ([lines 303--331][u25a]) folds `graphAddConflictSet` ([lines 336--361][u25b]) over the sets that `slurpConflicts` in `GHC.CmmToAsm.Reg.Liveness` ([lines 351--413][u25c]) returns, one for each instruction. `graphAddConflictSet` passes the whole set to `addConflicts` in `GHC.Data.Graph.Ops` ([lines 198--217][u25d]), which adds it to the conflict set of each member.

**Reproducer.** The Haskell is generated by this script:

```
import sys
# gen7.py N: N Int# values a +# i, all live until a final sum
n=int(sys.argv[1])
print('{-# LANGUAGE MagicHash #-}\nmodule H where\nimport GHC.Exts\n')
print('f a =')
for i in range(n): print('  case a +# %d# of { x%d ->' % (i, i))
print('  %s %s' % (' +# '.join('x%d' % i for i in range(n)), '}'*n))
```

```
python3 gen7.py 1000 > T1000.hs
ulimit -v 8000000; /usr/bin/time -f "time %e s rss %M KB" ghc -S -fforce-recomp -fregs-graph -o T1000.s T1000.hs
```

```
time 86.49 s rss 2850124 KB
```

The times of the same command for other N, under `-fregs-graph` and with the linear allocator:

```
N      -fregs-graph    linear
125    0.33 s          0.05 s
250    1.75 s          0.08 s
500    12.20 s         0.13 s
1000   86.49 s         0.33 s
2100   out of memory   1.03 s
```

Each doubling of N from 125 to 1000 multiplies the time under `-fregs-graph` by 5 to 7. The figures are one machine's and move with its load: a second run of N = 1000 took 96.12 s at a peak of 2947452 KB. With `Int` in place of `Int#`, the script's `+#` and `n#` becoming `+` and `n` and `f :: Int -> Int`, 500 values compile in 0.28 s under `-fregs-graph` and 0.27 s with the linear allocator. #12775 reported the testsuite's `T3424`, a `do` block of 600 binds in the list monad, hanging under `-fregs-graph`, and was closed in 2016 as works-for-me; at master it compiles at `-O0` in 1.75 s with the linear allocator and does not finish in 600 s under `-fregs-graph`. Its form with only the first 75, 150 or 300 binds, the guard kept and `return` listing those alone, compiles under `-fregs-graph` in 0.46 s, 5.77 s and 76.03 s, against 0.11 s, 0.19 s and 0.51 s with the linear allocator, the share of `buildGraph` in that time not measured.

**What goes wrong.** `slurpConflicts` returns, for each instruction, the whole set of registers live there, and `buildGraph` passes each set whole to `addConflicts`. With N values live over N instructions, that is N sets of N, each costing N insertions of N elements, about N^3 work for a graph of N^2/2 edges. `regAlloc_spin` rebuilds the graph in every round that spills.

**Affected.** `-fregs-graph` and `-fregs-iterative` on every target they serve, in every release the repository tags from 7.2.1 on as read in the code, shown on x86-64 at `-O0`.

### 2.12. i386 and x86-64: the linear allocator's `joinToTargets` makes two identical fixup blocks for a floating-point `==` or `/=` whose two jumps to one target need fixups, the path through one of them having an extra jump

**What happens.** With the linear allocator, a floating-point `/=` or `==` branch whose block ends in two jumps to one target that needs fixup moves gets two fixup blocks with the same moves. Only one can fall into the target, and the path through the other has an extra `jmp`. This was shown on x86-64 from Haskell at `-O`.

**Where.** `genCondBranch'` in `GHC.CmmToAsm.X86.CodeGen` ([lines 4178--4221][u28a]) ends a block of a floating-point `/=` in `JXX cond id`, `JXX PARITY id` and the jump to the false side ([lines 4207--4210][u28b]), and one of `==` in `JXX PARITY false`, `JXX cond id` and `JXX ALWAYS false` ([lines 4211--4215][u28c]). The linear allocator in `GHC.CmmToAsm.Reg.Linear` calls `joinToTargets` once for each jump instruction ([line 549][u28d]), and `joinToTargets` in `GHC.CmmToAsm.Reg.Linear.JoinToTargets` ([lines 41--70][u28e]) makes one fixup block for each destination of that instruction that needs fixup moves.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash #-}
module M20 where
import GHC.Exts
f :: Int# -> Int# -> Double# -> Int#
f a c x =
  let j () = c
      {-# NOINLINE j #-}
  in case c of
       0# -> j ()
       _ -> case x /=## int2Double# (quotInt# a c) of
              1# -> j ()
              _ -> 0#
```

```
ghc -O -S -fforce-recomp M20.hs
```

GHC exits 0, and the code of `f` has:

```
	ucomisd %xmm0,%xmm1
	jne .Ln1
	jp .Ln2
.Lcxj:
	xorl %ebx,%ebx
	jmp *(%rbp)
.Ln1:
	movq %rbx,%rax
	jmp .LtwH
.Ln2:
	movq %rbx,%rax
.LtwH:
	movq %rax,%rbx
	jmp *(%rbp)
```

The two blocks `.Ln1:` and `.Ln2:` carry the same move, and only `.Ln2:` falls into `.LtwH:`. The `==` form, with `==##` and the two branches swapped, gives `jp .Ln1` and `je .Lcxi` with the same pair of fixup blocks.

**What goes wrong.** For a floating-point `/=` or `==`, two of the block's jumps name one target. `joinToTargets` is called once for each jump instruction, so each of the two jumps gets its own fixup block with the same moves, and only one of those can be placed right before the target. A `/=` whose doubly named target needs no fixups jumps there directly.

**Affected.** i386 and x86-64 with the linear allocator, for floating-point `==` and `/=`, since 7.2.1 for `/=` and 8.8.1 for `==`, on i386 from 8.10.1, where SSE2 became the default, and before it only under `-msse2`, as read in the code, shown on x86-64 from Haskell at `-O`.

### 2.13. The linear allocator's `expandNode` stores a value into the spill slot that already holds it, for a vreg in a register and its slot at both ends of a jump

**What happens.** A fixup block of the linear allocator can store a value into the spill slot that already holds it. The cost is in speed and code size alone. This was shown from Haskell at `-O` on x86-64 and AArch64, and from Cmm at `-O0` on x86-64.

**Where.** `joinToTargets_again` in `GHC.CmmToAsm.Reg.Linear.JoinToTargets` ([lines 151--242][u29a]) makes fixups only where some vreg's location differs ([lines 165--172][u29b]), and `makeRegMovementGraph` ([lines 252--260][u29c]) then makes a node for every vreg live at the target. `expandNode` ([lines 274--306][u29d]) has no case for a vreg `InBoth` at both ends, so its fall-through case ([lines 299--300][u29e]) re-expands the source as `InReg`, and its case from `InReg` to `InBoth` ([lines 281--286][u29f]) emits a move into the slot whichever the register.

**Reproducer.** On x86-64:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module R14 where
import GHC.Exts
f :: MutableByteArray# s -> Int# -> State# s -> Int#
f a q s0 =
  case readIntArray# a 0# s0 of { (# s1, x #) ->
  case readIntArray# a 1# s1 of { (# s2, t0 #) ->
  case readIntArray# a 2# s2 of { (# s3, t1 #) ->
  case readIntArray# a 3# s3 of { (# s4, t2 #) ->
  case readIntArray# a 4# s4 of { (# s5, t3 #) ->
  case readIntArray# a 5# s5 of { (# s6, t4 #) ->
  case readIntArray# a 6# s6 of { (# s7, t5 #) ->
  case readIntArray# a 7# s7 of { (# s8, t6 #) ->
  case readIntArray# a 8# s8 of { (# s9, t7 #) ->
  case readIntArray# a 9# s9 of { (# s10, t8 #) ->
  case writeIntArray# a 0# t0 (writeIntArray# a 1# t1 (writeIntArray# a 2# t2 (writeIntArray# a 3# t3 (writeIntArray# a 4# t4 (writeIntArray# a 5# t5 (writeIntArray# a 6# t6 (writeIntArray# a 7# t7 (writeIntArray# a 8# t8 s10)))))))) of { s ->
  let j y = x +# y
      z = x +# q
  in case z ># 5# of { 1# -> j (z +# 3#); _ -> j (1# -# z) }
  }}}}}}}}}}}
```

```
ghc -S -fforce-recomp -O R14.hs
```

GHC exits 0. The output loads `x` by `movq 16(%r14),%rax`, spills it by `movq %rax,64(%rsp)` at line 23 and reloads it by `movq 64(%rsp),%rax` at line 34, and then has:

```
	cmpq $5,%rbx
	jg .LczI
.LczJ:
	movl $1,%ecx
	subq %rbx,%rcx
.Ln4:
	movq %rcx,%rbx
	movq %rax,64(%rsp)
.Ltzf:
```

`%rax` is not written between line 34 and the fixup block's store, so `.Ln4:` stores into `64(%rsp)` the value it already holds.

On AArch64 the redundant store needs a swap of two join arguments on one path. Under an AArch64 target description:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module Sa18 where
import GHC.Exts
f :: MutableByteArray# s -> Int# -> State# s -> Int#
f a q s0 =
  case readIntArray# a 0# s0 of { (# s1, x #) ->
  case readIntArray# a 1# s1 of { (# s2, t0 #) ->
  case readIntArray# a 2# s2 of { (# s3, t1 #) ->
  case readIntArray# a 3# s3 of { (# s4, t2 #) ->
  case readIntArray# a 4# s4 of { (# s5, t3 #) ->
  case readIntArray# a 5# s5 of { (# s6, t4 #) ->
  case readIntArray# a 6# s6 of { (# s7, t5 #) ->
  case readIntArray# a 7# s7 of { (# s8, t6 #) ->
  case readIntArray# a 8# s8 of { (# s9, t7 #) ->
  case readIntArray# a 9# s9 of { (# s10, t8 #) ->
  case readIntArray# a 10# s10 of { (# s11, t9 #) ->
  case readIntArray# a 11# s11 of { (# s12, t10 #) ->
  case readIntArray# a 12# s12 of { (# s13, t11 #) ->
  case readIntArray# a 13# s13 of { (# s14, t12 #) ->
  case readIntArray# a 14# s14 of { (# s15, t13 #) ->
  case readIntArray# a 15# s15 of { (# s16, t14 #) ->
  case readIntArray# a 16# s16 of { (# s17, t15 #) ->
  case readIntArray# a 17# s17 of { (# s18, t16 #) ->
  case readIntArray# a 18# s18 of { (# s19, t17 #) ->
  case writeIntArray# a 0# t0 (writeIntArray# a 1# t1 (writeIntArray# a 2# t2 (writeIntArray# a 3# t3 (writeIntArray# a 4# t4 (writeIntArray# a 5# t5 (writeIntArray# a 6# t6 (writeIntArray# a 7# t7 (writeIntArray# a 8# t8 (writeIntArray# a 9# t9 (writeIntArray# a 10# t10 (writeIntArray# a 11# t11 (writeIntArray# a 12# t12 (writeIntArray# a 13# t13 (writeIntArray# a 14# t14 (writeIntArray# a 15# t15 (writeIntArray# a 16# t16 (writeIntArray# a 17# t17 s19))))))))))))))))) of { s ->
  let j y w = x +# y *# w
      z = x +# q
      v = x -# q
  in case z ># 5# of { 1# -> j (z +# 1#) v; _ -> j v z }
  }}}}}}}}}}}}}}}}}}}}
```

```
ghc -S -fforce-recomp -O Sa18.hs
```

GHC exits 0. The output loads `x` by `ldr x18, [ x23, 16 ]`, spills it by `str x18, [ sp, 16 ]` at line 31 and reloads it by `ldr x18, [ sp, 16 ]` at line 51, and the fixup block ends with the same store:

```
.Ln4:
	str x15, [ sp, 24 ]
	mov x15, x17
	ldr x17, [ sp, 24 ]
	str x18, [ sp, 16 ]
	b .LtBA
```

With 17 values read in place of 18, the fixup block has the swap only.

From Cmm, `R14.cmm` has the same form at `-O0` on x86-64:

```
f (bits64 p, bits64 q) {
  bits64 x, y, t0, t1, t2, t3, t4, t5, t6, t7, t8, t9, t10, t11;
  x = bits64[p]; t0 = bits64[p + 8]; t1 = bits64[p + 16]; t2 = bits64[p + 24]; t3 = bits64[p + 32]; t4 = bits64[p + 40]; t5 = bits64[p + 48]; t6 = bits64[p + 56]; t7 = bits64[p + 64]; t8 = bits64[p + 72]; t9 = bits64[p + 80]; t10 = bits64[p + 88]; t11 = bits64[p + 96];
  bits64[q] = t0; bits64[q + 8] = t1; bits64[q + 16] = t2; bits64[q + 24] = t3; bits64[q + 32] = t4; bits64[q + 40] = t5; bits64[q + 48] = t6; bits64[q + 56] = t7; bits64[q + 64] = t8; bits64[q + 72] = t9; bits64[q + 80] = t10; bits64[q + 88] = t11;
  y = x + q;
  if (y > 5) { goto la; } else { goto lb; }
la: y = y * 3; goto lt;
lb: y = 100 - y; goto lt;
lt: return (x + y);
}
```

```
ghc -S -O0 -dcmm-lint -fforce-recomp R14.cmm
```

GHC exits 0. The output loads `x` by `movq (%rbx),%rax`, spills it by `movq %rax,80(%rsp)` at line 21 and reloads it by `movq 80(%rsp),%rax` at line 45, and the fixup block ends with the same store:

```
.Ln4:
	movq %rcx,%rbx
	movq %rax,80(%rsp)
```

**What goes wrong.** Once any vreg needs a move at a jump, every vreg live at the target is passed to `expandNode`. For one that is `InBoth r m` at the jump and `InBoth r' m` at the target, `r'` being `r` or another register, the fall-through case drops the source's slot and re-expands the source as `InReg r`. The case from `InReg` to `InBoth` then emits a move of `r` into slot `m`, which already holds the value, nothing comparing the dropped slot with the destination's. !16891, an open draft, fixes the bug by its commit "Store no value into the slot holding it at a join", which makes `expandNode` emit no store where the destination's slot is the source's; with its compiler the fixup blocks `.Ln4` of `R14.hs` and `R14.cmm` have the register move alone.

**Affected.** The linear allocator on every NCG target but wasm32, at every optimisation level, in every release the repository tags from 7.2.1 on as read in the code, shown from Haskell at `-O` on x86-64 and AArch64 and from Cmm at `-O0` on x86-64, the other targets as read in the code.

### 2.14. i386 and x86-64: `add_int` and `assignMem_IntCode` emit an `add` whose immediate is wider than its operand, so the assembler warns as it truncates it

**What happens.** A sum of a value and literals that the Cmm optimiser folds past the operation's width compiles to an `add` whose immediate is wider than its operand, and GNU as truncates the immediate with a warning, such as "Warning: 0xffffffffffff0000 shortened to 0x0" for `addw $-65536,(%r14)`. The code is right, GNU as truncating to the value meant and clang-18 accepting `addw $90000,%ax` silently and encoding 0x5f90, so the consequence is the warning alone. This was shown from Haskell with no flag beyond the optimisation level, on x86-64 at `-O1` and `-O2` and on i386 at `-O1`, a case left by !12901, which narrows the results of folding literals and on which #24914's report of such warnings was closed.

**Where.** `cmmMachOpFoldM` in `GHC.Cmm.Opt` ([lines 279--290][u36a]) folds sums of a register and literals into a `CmmRegOff`, narrowing each literal to its width but not their sum, and `cmmOffset` in `GHC.Cmm.Utils` ([lines 244--246][u36h]) adds such an offset to a load at the load's width. The case of `assignMem_IntCode` in `GHC.CmmToAsm.X86.CodeGen` that adds a literal to a memory operand ([lines 4041--4055][u36g]) emits the literal whole as the immediate of an `ADD` or `SUB`, at 8, 16 or 32 bits. For a 16-bit register, `getRegister'` ([lines 853--854][u36b]) rebuilds an `MO_Add` from a `CmmRegOff` by `mangleIndexTree` ([lines 470--473][u36c]), whose literal keeps the offset whole, and `add_code` ([lines 1783--1788][u36d]) takes `add_int` ([lines 1802--1813][u36e]), which emits an `LEA` that the printer in `GHC.CmmToAsm.X86.Ppr` ([lines 731--733][u36f]) prints as an `ADD` where its base register is its destination.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash #-}
module M6 where
import GHC.Exts
f p = writeWord16OffAddr# p 0# (plusWord16# (int16ToWord16# (plusInt16# (indexInt16OffAddr# p 0#) (intToInt16# -32768#))) (wordToWord16# 32768##))
```

```
ghc -c -fforce-recomp -O1 M6.hs
```

```
     Warning: 0xffffffffffff0000 shortened to 0x0
   |
14 |         addw $-65536,(%r14)
   | ^
```

The compile exits 0, and the same warning comes at `-O2`. The change of type between the two adds keeps Core from folding them, and Cmm's sinking joins them into one expression: under `-fno-cmm-sink` the code keeps two `addw` and no warning comes. Under an i386 target description, the same function, importing `GHC.Prim` alone, gives the same warning at `addw $-65536,(%eax)`.

This program reaches `add_int`, the register form:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples, ExtendedLiterals #-}
module H9 where
import GHC.Exts
f :: Addr# -> State# s -> State# s
f p s = case readWord16OffAddr# p 0# s of
  (# s1, x #) -> case writeWord16OffAddr# p 1# x s1 of
    s2 -> writeWord16OffAddr# p 0# (plusWord16# (int16ToWord16# (plusInt16# (word16ToInt16# (plusWord16# x 30000#Word16)) 30000#Int16)) 30000#Word16) s2
```

```
ghc -c -fforce-recomp -O1 H9.hs
```

```
     Warning: 0x15f90 shortened to 0x5f90
   |
16 |         addw $90000,%ax
   | ^
```

Through the same memory case, `H7.hs` adds 100 three times at 8 bits, the type changing between `Word8` and `Int8`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples, ExtendedLiterals #-}
module H7 where
import GHC.Exts
f :: Addr# -> State# s -> State# s
f p s = case readWord8OffAddr# p 0# s of
  (# s1, x #) -> writeWord8OffAddr# p 0# (plusWord8# (int8ToWord8# (plusInt8# (word8ToInt8# (plusWord8# x 100#Word8)) 100#Int8)) 100#Word8) s1
```

```
ghc -c -fforce-recomp -O1 H7.hs
```

It gives `addb $300,(%r14)` with "Warning: 0x12c shortened to 0x2c", and the same module with 32 in place of 8 and 2000000000 in place of 100 gives `addl $6000000000,(%r14)` with "Warning: 0x165a0bc00 shortened to 0x65a0bc00".

**What goes wrong.** `cmmMachOpFoldM` folds `x + 30000 + 30000 + 30000` into `CmmRegOff x 90000`, without narrowing the sum to 16 bits. `getRegister'` rebuilds an `MO_Add W16` through `mangleIndexTree`, whose literal keeps 90000, and `add_code`, the literal fitting 32 bits and the width not being 8 bits, takes `add_int`. `add_int` emits a 16-bit `LEA` with displacement 90000, which the printer turns into `addw $90000,%ax`, and GNU as truncates the immediate to 0x5f90, which is 90000 mod 2^16. The same unnarrowed sum gives section 4.3's warning on i386, where `getAmode` puts it into an address's displacement.

**Affected.** i386 and x86-64, at 16 bits through `add_int` and at 8, 16 and 32 bits through `assignMem_IntCode`, in every release the repository tags from 7.2.1 on as read in the code, shown from Haskell on x86-64 at `-O1` and `-O2` and on i386 at `-O1`.

### 2.15. x86-64: an atomic bitwise operation whose result register is the address's overwrites the address inside the `cmpxchg` loop of `genAtomicRMW`

**What happens.** On x86-64, a Cmm `(x) = prim %fetch_and64(x, 7)`, its result local being the address, compiles under `-fcmm-sink` to a `cmpxchg` loop that overwrites the address register with the old value before the `lock cmpxchgq` goes through it. The program built at `-O` or at `-O0 -fcmm-sink` crashes with a segmentation fault, and built at `-O0` or at `-O -fno-cmm-sink` it runs and prints the value meant. This was shown for and, nand, or and xor at `-O`, and for a 32-bit and in its assembly alone.

**Where.** `genAtomicRMW` in `GHC.CmmToAsm.X86.CodeGen` ([lines 6255--6334][u45a]) takes the address by `getSimpleAmode` ([lines 3591--3600][u45b]) for every operation but `AMO_Add` and `AMO_Sub`, and its `cmpxchg_code` ([lines 6303--6333][u45c]) copies the old value into the result register `dst_r` inside the loop ([line 6323][u45d]) before the `LOCK (CMPXCHG ...)` through the address ([line 6327][u45e]). On x86-64 `getSimpleAmode` is `getNonClobberedAmode` ([lines 3569--3586][u45f]), which copies the address only where `amodeCouldBeClobbered` ([lines 3658--3659][u45g]) holds, that is where `regClobbered` ([lines 3661--3663][u45h]) holds of one of the amode's registers: a real register that `freeReg` allows, never a virtual one.

**Reproducer.** `f.cmm`:

```
f (bits64 x) {
    if (x != 0) { (x) = prim %fetch_and64(x, 7); }
    return (x);
}
```

`Main.hs`:

```haskell
{-# LANGUAGE MagicHash, GHCForeignImportPrim, UnliftedFFITypes #-}
import GHC.Exts
import Foreign
foreign import prim "f" f :: Addr# -> Word#
main = do
  Ptr a <- new (5 :: Word)
  print (W# (f a))
```

```
ghc -S -O f.cmm -o f-O.s
```

```
	movq (%rax),%rax
.Ln1:
	movq %rax,%rcx
	movq %rax,%rdx
	andq %rbx,%rdx
	lock
	cmpxchgq %rdx,(%rcx)
	jne .Ln1
```

The result register `%rcx`, written with the old value, is the register through which the `cmpxchgq` addresses memory, while at `-O0` the loop addresses `(%rbx)`, which it leaves unchanged.

```
ghc -O -o b-O Main.hs f.cmm; ./b-O
```

The run prints nothing and exits 139, a segmentation fault, and so does the program built at `-O0 -fcmm-sink`. Built at `-O0` or at `-O -fno-cmm-sink`, it prints `5` and exits 0. The program built at `-O2`, and with `%fetch_nand64`, `%fetch_or64` or `%fetch_xor64` in place of `%fetch_and64` built at `-O` or `-O2`, exits 139 likewise, and each prints `5` at `-O0`. With `(bits64 x, bits32 y)` as the parameters, `%fetch_and32(x, y)` in place of `%fetch_and64(x, 7)` and no driver, `ghc -S -O -dcmm-lint` exits 0 and the loop has `movl %eax,%ebx` before `cmpxchgl %ecx,(%rbx)`, the same overwrite in assembly, not run. No Haskell route is known: StgToCmm's `doAtomicAddrRMW` gives the result the case binder's fresh local and builds the address from argument locals, so the two cannot share a register, as a program over `fetchAndWordAddr#` shows at `-O2`, and no RTS Cmm at master calls a `%fetch_*` primitive.

**What goes wrong.** On x86-64 `getSimpleAmode` is `getNonClobberedAmode`, which returns the amode of `getAmode` unchanged where it names only virtual registers. The Cmm front end passes the operation a copy of `x`, and sinking replaces the copy by `x` itself, so that the amode is `x`'s register and the result `dst` is `x` too, making `dst_r` a register that the amode names. `cmpxchg_code` writes the old value into `dst_r` at the loop's head, and the `LOCK CMPXCHG` then addresses memory through the overwritten register. `AMO_Add` and `AMO_Sub` take a separate path, by `XADD`, and on i386 `getSimpleAmode` copies the address into a fresh register, so neither is affected. The same overwrite in `genXchg`, whose `MOV` of the new value into `dst_r` comes before the `XCHG`, is section 2.16's.

**Affected.** x86-64, where Cmm sinking, on at `-O1` and `-O2` or by `-fcmm-sink`, leaves the result local as the address, which only Cmm written by hand is known to do, since 7.10.1 as read in the code and since 9.8.1 for such Cmm, the first release whose Cmm parser reads `%fetch_and64` and its siblings, shown for and, nand, or and xor at `-O`, the 32-bit form in assembly.

### 2.16. x86-64: an atomic exchange whose result register is the address's overwrites the address before the `xchg` in `genXchg`

**What happens.** On x86-64, a Cmm `(x) = prim %xchg64(x, y)`, reached by `x = p` and on one branch by `x = y`, compiles at `-O` to `movq %r14,%rax` followed by `xchgq (%rax),%rax`, so that the exchange goes to the address given by the new value. The program built at `-O` or `-O2` crashes with a segmentation fault, and built at `-O0` it runs and prints the values meant, the Cmm front end there copying the call's arguments into fresh temporaries. Under `-O0 -fcmm-sink` the assembly has the same `xchgq`.

**Where.** `genXchg` in `GHC.CmmToAsm.X86.CodeGen` ([lines 7054--7072][u46a]) takes the address by `getSimpleAmode` ([lines 3591--3600][u46b]), which on x86-64 is `getNonClobberedAmode` ([lines 3569--3586][u46c]). It then emits a `MOV` of the new value into the result register `dst_r` followed by an `XCHG` through the address ([lines 7067--7070][u46d]).

**Reproducer.** `m9.cmm`:

```
sw (bits64 p, bits64 y) {
    bits64 x;
    x = p;
    if (y == 0) { x = y; }
    (x) = prim %xchg64(x, y);
    return (x);
}
```

`M.hs`:

```haskell
{-# LANGUAGE MagicHash, GHCForeignImportPrim, UnliftedFFITypes #-}
import GHC.Exts
import Foreign
foreign import prim "sw" sw# :: Addr# -> Word# -> Word#
main = do
  p <- malloc
  poke p (5 :: Word)
  let !(Ptr a) = p
  print (W# (sw# a 7##))
  peek p >>= print
```

```
ghc -O -o m9-O M.hs m9.cmm; ./m9-O
```

```
Segmentation fault (core dumped)
```

The run exits 139, and so does the program built at `-O2`. Built at `-O0`, it prints `5` and `7` and exits 0. `ghc -S -O m9.cmm` has `movq %r14,%rax` before `xchgq (%rax),%rax`. With `%xchg8(x, %lobits8(y))` in place of `%xchg64(x, y)`, `x` still `bits64`, which `-dcmm-lint` passes, `ghc -S -O` has `movq %r14,%rax` before `xchgb (%rax),%rax`, and likewise `xchgw` and `xchgl` at 16 and 32 bits, each of which GNU as rejects as section 2.17 says. No Haskell route is known: StgToCmm's `MO_Xchg` sites write a fresh result local, as a program over `atomicExchangeAddrAddr#` shows at `-O2`, and no RTS Cmm at master uses `%xchg`, only `%cmpxchg*`.

**What goes wrong.** On x86-64 `getSimpleAmode` returns the amode of `getAmode` unchanged where it names only virtual registers, and after sinking the amode names `x`'s register, which is `dst_r`. The `MOV` of the new value into `dst_r` overwrites the address before the `XCHG` uses it, so the exchange goes to the address given by the new value. The same overwrite inside the `cmpxchg` loop of `genAtomicRMW`, there by the old value, is section 2.15's.

**Affected.** x86-64, where sinking makes the result local the address's, which only Cmm written by hand is known to do, since 9.0.1, shown at 64 bits at `-O` and `-O2` and, in assembly that section 2.17's bug keeps from assembling, at 8, 16 and 32 bits.

### 2.17. i386 and x86-64: `pprFormatOpReg` prints the register of an exchange narrower than the word at the word's width, so the assembler rejects the `xchg`

**What happens.** On x86-64, a Cmm `%xchg8`, `%xchg16` or `%xchg32` compiles to an `xchgb`, `xchgw` or `xchgl` with a 64-bit register, such as `%r14`, which GNU as 2.42 and `llvm-mc-18` reject, so that `ghc -c` fails in the assembler, shown at `-O0` and `-O1`, while `%xchg64` compiles to an `xchgq` that both assemble. On i386 a `%xchg8` or `%xchg16` compiles to an `xchgb` or `xchgw` with a 32-bit register, such as `xchgw (%ecx),%eax`, which GNU as rejects, shown under an i386 target description at `-O0` and `-O1`.

**Where.** The case for `XCHG` of `pprInstr` in `GHC.CmmToAsm.X86.Ppr` ([lines 933--934][u49a]) prints the instruction by `pprFormatOpReg` ([lines 1381--1388][u49b]), which prints its register operand at `archWordFormat (target32Bit platform)` whatever the format ([line 1387][u49c]). The primops in `GHC.StgToCmm.Prim` emit `MO_Xchg` at the word's width alone, for `AtomicSwapMutVarOp` ([line 347][u49d]) and for `InterlockedExchange_Addr` and `InterlockedExchange_Word` ([lines 976--978][u49e]).

**Reproducer.**

```
fr (bits64 p, bits64 y) {
    bits8 r;
    (r) = prim %xchg8(p, %lobits8(y));
    return (%zx64(r));
}
```

```
ghc -c -O1 -dcmm-lint X8m.cmm
```

```
     Error: `%r14' not allowed with `xchgb'
  |
8 |         xchgb (%rax),%r14
  | ^

`gcc' failed in phase `Assembler'. (Exit code: 1)
```

The compile exits 1, and so at `-O0`. With 16 and with 32 bits in place of 8 throughout, `ghc -c -O1` exits 1 likewise, with ``Error: incorrect register `%r14' used with `w' suffix`` and ``Error: incorrect register `%r14' used with `l' suffix``. With `-S` the output has `xchgb (%rbx),%r14` at `-O0` and `xchgb (%rax),%r14` at `-O1`, and `llvm-mc-18 -filetype=obj` rejects the `xchgb`, `xchgw` and `xchgl` at both levels with `error: invalid operand for instruction`. With 64 bits the output has `xchgq (%rbx),%r14` at `-O0` and `xchgq (%rax),%r14` at `-O1`, which both assemble. Under an i386 target description, with `bits32` arguments and `%zx32` in place of `%zx64`, `%xchg8` at `-O1` gives `xchgb (%eax),%ecx`, and `i686-linux-gnu-as --32` stops with ``X8i.s:9: Error: `%ecx' not allowed with `xchgb'``, and at `-O0` `xchgb (%ecx),%eax`, with ``Error: `%eax' not allowed with `xchgb'``. There `%xchg16` gives at `-O0` `xchgw (%ecx),%eax`, which `i686-linux-gnu-as --32` rejects with ``Error: incorrect register `%eax' used with `w' suffix``, and at `-O1` `xchgw (%eax),%ecx` alike. No Cmm in master's `rts`, `libraries` or `testsuite` uses `%xchg`, so only Cmm written by hand reaches it.

**What goes wrong.** `pprFormatOpReg` prints its register operand at the word's format, and its other users, such as `FDIV` and `CVTSI2SD`, give it a floating-point or vector register, which that format prints as an `xmm` one, wrong for the 256-bit and 512-bit destinations of section 1.10. The `XCHG` passes the exchange's format for the mnemonic's suffix and the memory operand, but its register `val` is printed at the word's format too. So the suffix `b` or `w`, and on x86-64 `l`, is paired with a 64-bit register, or on i386 a 32-bit one. At the word's width the two agree, and !16836, the open draft that section 1.10 names, prints the register at the instruction's format, as read in its diff, which with its case for `XCHG` unchanged gives the register the exchange's width. On x86-64, where sinking makes a narrower exchange's result local its address's, the rejected `xchg` also has section 2.16's overwrite.

**Affected.** x86-64 at 8, 16 and 32 bits and i386 at 8 and 16 bits, for Cmm written by hand alone, since 9.0.1, shown at `-O0` and `-O1` on both, and read in the code to hold at every optimisation level.

### 2.18. i386 and x86-64: `condIntCode` compiles an integer comparison of two floating-point values in Cmm, which `-dcmm-lint` accepts, to a `ucomisd` read by integer conditions, so a NaN compares equal to 1.0

**What happens.** On x86-64, a Cmm `if (x != y)` on two `float64` values, Cmm's integer `!=` (`MO_Ne W64`) rather than `%fne`, passes `-dcmm-lint` and compiles at `-O0` and `-O` to a `ucomisd` and one `jne` or `je` with no parity test. A NaN against 1.0 then takes the branch for equal, which neither IEEE's `!=` nor a comparison of the bits gives, and +0.0 against -0.0 takes it too, as IEEE's comparison does though their bits differ. This was shown by a Haskell program calling the procedure, built at `-O0` and `-O` at master and at `-O` by 9.6.7 to 9.14.1, and on i386 in the assembly alone.

**Where.** The Cmm parser in `GHC.Cmm.Parser` builds `x != y` as `MO_Ne` at the width of `x`'s type ([lines 885--890][u64a]), and `lintCmmExpr` in `GHC.Cmm.Lint` ([lines 99--107][u64b]) checks a `MachOp`'s operands against `machOpArgReps` ([lines 571--577][u64c]) by their widths alone. `getCondCode` in `GHC.CmmToAsm.X86.CodeGen` ([lines 3799--3818][u64d]) sends every comparison but `MO_F_Eq` to `MO_F_Le` at 32 and 64 bits to `condIntCode` with the integer condition of `machOpToCond` ([lines 3824--3836][u64e]), and `condIntCode'` emits for two registers a `CMP` at the format of `x`'s type ([lines 3984--3991][u64f]), which `GHC.CmmToAsm.X86.Ppr` prints as `ucomisd` or `ucomiss` for a floating-point format ([lines 875--877][u64g]). `condIntCode` returns its `CondCode` marked not floating-point, so `genCondBranch'` ([lines 4181--4185][u64h]) emits the condition's one jump and no parity test.

**Reproducer.** `ne.cmm`:

```
h (bits64 a, float64 x, float64 y) {
  if (x != y) { goto t; } else { goto e; }
t:
  return (a);
e:
  return (a + 1);
}
```

`fne.cmm`, the control:

```
g (bits64 a, float64 x, float64 y) {
  if (%fne(x, y)) { goto t; } else { goto e; }
t:
  return (a);
e:
  return (a + 1);
}
```

`Main.hs`:

```haskell
{-# LANGUAGE MagicHash, GHCForeignImportPrim, UnliftedFFITypes #-}
import GHC.Exts
foreign import prim "h" h :: Word# -> Double# -> Double# -> Word#
foreign import prim "g" g :: Word# -> Double# -> Double# -> Word#
main :: IO ()
main = mapM_ p [(0/0, 1), (0, -0), (1, 2), (1, 1)]
  where p (D# x, D# y) = putStrLn (unwords [show (D# x), show (D# y), b (h 0## x y), b (g 0## x y)])
        b 0## = "t"
        b _ = "e"
```

```
ghc -S -O -dcmm-lint ne.cmm
```

GHC exits 0, and `ne.s` has:

```
	ucomisd %xmm2,%xmm1
	jne .Lc4
.Lc6:
	incq %rbx
	jmp *(%rbp)
.Lc4:
	jmp *(%rbp)
```

At `-O0` the jump is `je .Lc6`, and `fne.cmm` gives `jne .Lc4` and `jp .Lc4` at both levels.

```
ghc -O -dcmm-lint -o m Main.hs ne.cmm fne.cmm; ./m
```

```
NaN 1.0 e t
0.0 -0.0 e e
1.0 2.0 t t
1.0 1.0 e e
```

Each line gives `x`, `y` and the label that each procedure's branch reaches, `h`'s by `!=` and `g`'s by `%fne`, `t` meaning unequal. The program built at `-O0`, and the programs built at `-O` by 9.6.7 to 9.14.1, print the same lines. Procedures of the same form, run alike, show that `x == y` takes the branch for equal for a NaN against 1.0, that `%lt(x, y)`, Cmm's signed `<`, takes the branch for false for every pair tried, 1.0 against 2.0 included, and that `x < y`, its unsigned `<`, takes the branch for true for a NaN against 1.0 and for -1.0 against 1.0. With `float32` operands `!=` compiles to `ucomiss` and reaches the same labels as with `float64` ones, and `return (x != y)` returns 0 for a NaN against 1.0. Under an i386 target description, `ne.cmm` with `bits32 a` compiles at `-O` to `ucomisd %xmm1,%xmm0` and `jne .Lc4` after two `movsd` loads, and `%fne` to `jne` and `jp`. Against a literal, `x != 0` gives `testq %xmm1,%xmm1` on x86-64, which GNU as rejects with ``Error: operand type mismatch for `test'``, and `float64[p] != 1.0` gives `ucomisd $1.0,(%r14)`, rejected with ``Error: junk `.0' after expression``, at `-O0` and `-O`, and on i386 GNU as rejects both as well.

**What goes wrong.** Cmm's `==`, `!=`, `<` and `%lt` are the integer comparisons `MO_Eq`, `MO_Ne`, `MO_U_Lt` and `MO_S_Lt`, its floating-point ones being `%feq`, `%fne` and their siblings, but lint compares only widths, so two `float64` operands pass as 64-bit ones, unlike #27543's condition, which lint rejects. `getCondCode`'s last case passes `MO_Ne` to `condIntCode`, which compares the two values by the `CMP` of their floating-point format, `ucomisd`, and returns a `CondCode` marked not floating-point, so `genCondBranch'` follows it with `jne` alone. As Note [SSE Parity Checks] says ([lines 5684--5690][u64i]), an unordered pair sets the zero, parity and carry flags, so that `jne` is not taken for a NaN. The value form reaches the same `CMP` through `condIntReg` from `getRegister'` ([lines 1455--1456][u64j]), and against a literal `condIntCode'` emits a `TEST` at an integer format on the floating-point register for 0 ([lines 3955--3961][u64k]) and a `CMP` with the literal as an immediate for a load ([lines 3932--3940][u64l]). Under `-fllvm`, `opt-18` rejects the same `!=`, `==` and `%lt` with "expected fcmp predicate (e.g. 'oeq')".

**Affected.** i386 and x86-64, for Cmm written by hand that compares floating-point values by an integer comparison, in every release the repository tags from 7.2.1 on as read in the code, shown on x86-64 at `-O0` and `-O` at master and at `-O` in 9.6.7 to 9.14.1, and on i386 in the assembly; AArch64's `genCondJump` is section 2.19.

### 2.19. AArch64: `genCondJump` compiles an integer comparison of two floating-point values in Cmm to an `fcmp` read by integer conditions, so `%lt` is true for a NaN, or to a `cbnz` on a floating-point register that the assembler rejects

**What happens.** On AArch64, a Cmm integer comparison of two `float64` or `float32` values held in registers, which `-dcmm-lint` accepts, compiles at `-O0` and `-O` to an `fcmp` and a branch on the integer condition, so that, as read from the instructions, `%lt(x, y)`, `%le(x, y)`, `x > y` and `x >= y` are true for every unordered pair, which IEEE's comparison never gives, and `x > y` is true for 1.0 against a NaN, which an unsigned comparison of the bits does not give either. Against a literal, `x != 0` and `x == 0` compile to a `cbnz` or `cbz` on the floating-point register and `x != 1.0` to an `fmov` of 1.0 into an integer register, each of which GNU as rejects, and `float64[p] != float64[q]` compiles to an integer `cmp` of the two loaded bit patterns. This was shown under an AArch64 target description in the assembly at master, assembled by GNU as, and no AArch64 machine ran it.

**Where.** `genCondJump` in `GHC.CmmToAsm.AArch64.CodeGen` ([lines 2066--2131][u65a]) sends `MO_Eq` and `MO_Ne` against the literal 0 to `CBZ` and `CBNZ` on the register of `x` ([lines 2072--2080][u65b]), and the other integer comparisons to `icond`, which emits a `CMP` of the two operands' registers and a `BCOND` on the integer condition ([lines 2085--2102][u65c] and [lines 2119--2129][u65d]), passing each operand of `MO_Eq`, `MO_Ne` and the signed ones through `signExtendRegister`, which returns a computed `Register` with an integer format ([lines 1901--1911][u65e]). `pprInstr` in `GHC.CmmToAsm.AArch64.Ppr` prints a `CMP` of two floating-point registers as `fcmp` ([lines 480--482][u65f]), and `pprCond` prints `SLT`, `SLE`, `UGE` and `UGT` as `lt`, `le`, `hs` and `hi`, which its comments give as true for an unordered pair ([lines 702--716][u65g]).

**Reproducer.** Under an AArch64 target description. `lt.cmm`:

```
h (bits64 a, float64 x, float64 y) {
  if (%lt(x, y)) { goto t; } else { goto e; }
t:
  return (a);
e:
  return (a + 1);
}
```

`nz.cmm`:

```
hz (bits64 a, float64 x) {
  if (x != 0) { goto t; } else { goto e; }
t:
  return (a);
e:
  return (a + 1);
}
```

```
ghc -S -O -dcmm-lint lt.cmm
ghc -S -O -dcmm-lint nz.cmm
aarch64-linux-gnu-as -o nz.o nz.s
```

GHC exits 0 for both, and `lt.s` has, `.Lc4` being `t`:

```
	fcmp d12, d13
	b.lt .Lc4
.Lc6:
	add x22, x22, #1
	ldr x18, [ x20 ]
	br x18
.Lc4:
	ldr x18, [ x20 ]
	br x18
```

`lt.s` assembles, and `nz.s` has `cbnz d12, .Lc3`, which GNU as rejects:

```
nz.s:7: Error: expected an integer or zero register at operand 1 -- `cbnz d12,.Lc3'
```

At `-O0` the arguments are first copied by `fmov`, and the code is `fcmp d30, d31` and `b.lt .Lc4`, and `cbnz d31, .Lc3`, rejected alike. At `-O`, procedures of the same form compile `x > y`, `x >= y` and `%le(x, y)` to `b.hi`, `b.hs` and `b.le`. They compile `x == y` and `x != y` to `b.eq` and `b.ne`, `x < y` and `x <= y` to `b.lo` and `b.ls`, and `%gt(x, y)` and `%ge(x, y)` to `b.gt` and `b.ge`, which as read from the instructions give IEEE's results. `%flt(x, y)` compiles to `b.mi`, and with `float32` operands `%lt` to `fcmp s8, s9` and `b.lt`. In this compiler, built without `-DDEBUG`, `return (%lt(x, y))` compiles to `fcmp d12, d13` and `cset x22, lt`, and `return (x != 0)` to a `cmp d12, x18`, which GNU as rejects. Against a literal, `x == 0` gives `cbz d12, .Lc3`, rejected as `cbnz` is, and `x != 1.0` gives `fmov x18, #1.0` and `cmp d12, x18`, rejected with "Error: expected a register at operand 2", while `x < 1.0` gives `fmov d31, #1.0` and `fcmp d12, d31`, which assembles. `float64[p] != float64[q]`, `p` and `q` being `bits64` parameters after `a`, gives `ldr x18, [ x23 ]`, `ldr x17, [ x24 ]` and `cmp x18, x17`, which assembles and compares the bits, +0.0 unequal to -0.0 as read from the instructions, while `float64[p] < float64[q]` gives `ldr d31, [ x23 ]`, `ldr d30, [ x24 ]` and `fcmp d31, d30`, and `float64[p] != y` gives `cmp x18, d12`, which GNU as rejects.

**What goes wrong.** Cmm's `==`, `!=`, `<`, `>`, `>=` and `%lt` are the integer comparisons `MO_Eq`, `MO_Ne`, `MO_U_Lt`, `MO_U_Gt`, `MO_U_Ge` and `MO_S_Lt`, and `genCondJump` compiles each without a test of its operands' type. Unlike `getCondCode` of `GHC.CmmToAsm.X86.CodeGen` in section 2.18, whose `ucomisd` makes `==`, `!=` and `<` wrong too, the `fcmp` here gives IEEE's results under the integer conditions `eq`, `ne`, `lo` and `ls`. For two floating-point registers the `CMP` prints as `fcmp`, and its branch tests `lt`, `le`, `hs` or `hi`, true for an unordered pair, where `MO_F_Lt`, `MO_F_Le`, `MO_F_Ge` and `MO_F_Gt` test `OLT`, `OLE`, `OGE` and `OGT`, printed as `mi`, `ls`, `ge` and `gt` ([lines 722--726][u65h]). The `CBZ` and `CBNZ` cases match an operand of any type, and `signExtendRegister` makes the register of a load or a literal an integer one, so the loaded bits are compared by `cmp` and 1.0 is moved by an `fmov` that GNU as rejects, where for `MO_U_Lt`, compiled without the extension, both stay in floating-point registers. The value form of a comparison of two registers reaches the same `fcmp` and conditions through `getRegister'`'s comparison cases, each a `CMP` and a `CSET` ([lines 1505--1506][u65i] and [lines 1528--1538][u65j]), except that, as read in the code, a compiler built with `-DDEBUG` fails the assertions of `intOp` and `intOpImm` on the signed and unsigned comparisons.

**Affected.** AArch64, for Cmm written by hand that compares floating-point values by an integer comparison, as read in the code in every release from 9.2.1 on for the conditions and the `cbz` and `cbnz`, and at master alone for the integer registers of a load or a literal, shown at `-O0` and `-O` at master in the assembly.

## 3. Panics, toolchain errors, wrong results, crashes or wrong debugger output on i386, PowerPC, LoongArch or wasm32, from Haskell code

### 3.1. LoongArch 64: `getRegister'` sign-extends a sub-word operand in place, so a conditional branch on `x < x + 5` compares a sign-extended `x`, and a larger offset panics in `GHC.CmmToAsm.LA64.Ppr`

**What happens.** On LoongArch, `x < x + 1` and `x < x * 3` on `Word8` compile to a `bgeu` that compares a sign-extended `x`, so that, read from the instructions, for `x` from 128 to 254 `x < x + 1` comes out `False`. `x < x + 5000` on `Word16` stops the compile with the panic "LA64.ppr: ADD error:", which !15949 reports and, as read in its diff, would cure, leaving the wrong code unchanged and unreported. This was shown in assembly under a LoongArch target description, from Haskell at `-O` and `-O2`, and nothing was run on LoongArch.

**Where.** `getRegister'` in `GHC.CmmToAsm.LA64.CodeGen` has two cases for `CmmRegOff` ([lines 545--559][u17a]), the first rewriting to `MO_Add`, whose case for a 12-bit literal ([line 664][u17b]) sign-extends an 8- or 16-bit operand in place. `genCondJump` ([lines 1532--1624][u17c]) zero-extends the first operand of an unsigned comparison before the second operand's code runs, and `GHC.CmmToAsm.LA64.Ppr` panics on an `ADD` at a width other than 32 or 64 bits ([line 444][u17d]).

**Reproducer.** Under a LoongArch target description:

```haskell
module W8 where
import Data.Word
f x = if x < x + (1 :: Word8) then 'a' else 'b'
```

```
ghc -S -O W8.hs
```

```
	ld.bu $a0, $s3, 7
	bstrpick.d $a0, $a0, 7, 0
	ext.w.b $a0, $a0
	addi.d $a1, $a0, 1
	bstrpick.d $a1, $a1, 7, 0
	bgeu $a0, $a1, .LcNV
```

The same lines come at `-O2`. Read from the instructions, for `x` from 128 to 254 `$a0` is `x` sign-extended and `$a1` is `x + 1`, so the branch is taken and `f` returns `'b'` where `x < x + 1` is `True`. With `x + (1 :: Word16)` the branch compares an `x` sign-extended by `ext.w.h` the same way, while `f x = x < x + (1 :: Word8)`, a `Bool` value, zero-extends both operands after the add and compares them by `sltu`, which is right. The `x * 3` form, from this module:

```haskell
module W (f) where
import Data.Word
f :: Word8 -> Int
f x = if x < x + 5 then 1 else 0
```

With `x * 3` in place of `x + 5`, at `-O`, the lines are `bstrpick.d $a0, $a0, 7, 0`, `addi.d $a1, $zero ,3`, `ext.w.b $a0, $a0`, `ext.w.b $a1, $a1`, `mul.d $a1, $a0, $a1`, `bstrpick.d $a1, $a1, 7, 0` twice and `bgeu $a0, $a1, .LcNN`. The panic:

```haskell
module H9 where
import Data.Word
f x = x < x + (5000 :: Word16)
```

```
ghc -S -O H9.hs
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	LA64.ppr: ADD error: 
  W64 $a1 W16 $a0 W16 $a1
```

The compile exits 1, at `-O2` alike, and succeeds at `-O0`. With `+ 2047` it compiles where `+ 2048` panics, the 12-bit boundary.

**What goes wrong.** For `x + 5`, the first `CmmRegOff` case rewrites to `MO_Add`, whose literal case sign-extends an 8- or 16-bit operand in the operand's own register and does not truncate the sum. `genCondJump`'s `ubcond` has already zero-extended the first operand's register, so the in-place `ext.w.b` undoes that and `bgeu` compares the sign-extended `x`; `MO_Mul`'s case does the same for `x * 3`. As read in the code, for an offset beyond 12 bits the second `CmmRegOff` case emits an `ADD` at the register's width, which `GHC.CmmToAsm.LA64.Ppr` prints only at 32 and 64 bits and otherwise panics on. The in-place sign extension of `do_mul_may_oflo` undoes `ubcond`'s zero extension the same way in section 4.6, reached from Cmm alone, and section 3.8 shows the converse, an in-place zero extension undoing `sbcond`'s sign extension.

**Affected.** LoongArch 64 only, since 9.14.1, the wrong code and the panic both shown from Haskell at `-O` and `-O2`, neither coming at `-O0`.

### 3.2. LoongArch 64: `makeFarBranches` leaves a conditional branch beyond its reach, which LLVM's assembler rejects

**What happens.** On LoongArch, a conditional branch beyond its reach can be left as it is. clang-18's assembler rejects the module with "error: fixup value out of range [-131072, 131071]", or for a `BEQZ` or a `BNEZ` "[-4194304, 4194303]", while GNU as 2.42 accepts it, inverting the branch over a `b`. This was shown from Haskell at `-O0`, `-O` and `-O2` and from Cmm at `-O0`, under a LoongArch target description, and nothing was run on LoongArch.

**Where.** `makeFarBranches` in `GHC.CmmToAsm.LA64.CodeGen` ([lines 2218--2327][u19a]) rewrites a branch it estimates beyond `max_cond_jump_dist` ([line 2234][u19b]). Its `replace_jump` ([lines 2254--2269][u19c]) rewrites `BCOND1` alone, advancing the position by `long_bc_jump_dist`, 2, for each one it rewrites ([lines 2262--2267][u19d]), and any other instruction by `instr_size` ([line 2305][u19e]), while `genCondJump` ([lines 1532--1624][u19f]) also emits `BEQZ` and `BNEZ`.

**Reproducer.** Under a LoongArch target description. This script writes header lines and then N lines `poke p 1311768467463790321`:

```
import sys
# usage: genm.py N HEADER-LINE... : prints the header lines, then N lines "    poke p LIT"
n = int(sys.argv[1]); lit = 1311768467463790321
for l in sys.argv[2:]:
    print(l)
for i in range(n):
    print("    poke p %d" % lit)
```

```
python3 genm.py 6600 "module G15 where" "import Foreign" "f :: Int -> Ptr Int -> IO ()" "f x p = do" "  if x < 0 then do" > G15.hs
printf '  else pure ()\n  poke p 0\n' >> G15.hs
ghc -S -O G15.hs -o G15-O.s
clang-18 --target=loongarch64-linux-gnu -c G15-O.s -o G15-O.c.o
loongarch64-linux-gnu-as G15-O.s -o G15-O.g.o
```

```
G15-O.s:13:2: error: fixup value out of range [-131072, 131071]
        bge $s4, $zero, .Lcgip
        ^
```

clang-18 exits 1 at `-O` and `-O2`, GNU as accepts the output, and with 6550 pokes both assemble. `instr_size` counts a `li.d` as one instruction where the assembler emits four, so the estimate stays under `2^15 - 8` and `makeFarBranches` returns before rewriting any branch, as read in the code, the boundary between 6550 and 6600 pokes fitting five instructions a poke. A `BNEZ`, from this script:

```
import sys
# usage: genz.py NAME N : f x s = case x of 0# -> N nested writeIntOffAddr# nullAddr# 0# of a 64-bit literal
name = sys.argv[1]; n = int(sys.argv[2]); lit = 1311768467463790321
print("{-# LANGUAGE MagicHash #-}")
print("module %s where" % name)
print("import GHC.Exts")
print("f x s = case x of")
print("  0# ->" + " (writeIntOffAddr# nullAddr# 0# %d#" % lit * n + " s" + ")" * n)
```

```
python3 genz.py Z210k 210000 > Z210k.hs
ghc -S -O0 Z210k.hs -o Z210k-O0.s
clang-18 --target=loongarch64-linux-gnu -c Z210k-O0.s -o Z210k-O0.c.o
loongarch64-linux-gnu-as Z210k-O0.s -o Z210k-O0.g.o
```

```
Z210k-O0.s:19:2: error: fixup value out of range [-4194304, 4194303]
        bnez $a0, .Lc1LMw
        ^
```

GHC exits 0, and GNU as exits 0, turning the branch into `beqz $a0, 8` and `b 4200012`. With clang-18, 209714 stores assemble and 209715 fail. There, as read in the code, `instr_size` counts about 420000, over `2^15 - 8`, so `makeFarBranches` runs and leaves the `BNEZ` as it is.

From Cmm, this script writes a branch `if (x < y) goto T;`, 40 branches `if (a < b) goto F;`, 32700 stores, the label `T`, 40001 stores and the label `F`:

```
import sys
# usage: gen_la3.py K NFAR : the branch to T, NFAR branches to F, K stores, T, 40001 stores, F
k = int(sys.argv[1]); nfar = int(sys.argv[2]); pad = 40000
print("la3 (bits64 x, bits64 y, bits64 p, bits64 a, bits64 b) {")
print("  if (x < y) goto T;")
for i in range(nfar):
    print("  if (a < b) goto F;")
for i in range(k):
    print("  bits64[p] = x;")
print("  T:")
print("  bits64[p + 8] = y;")
for i in range(pad):
    print("  bits64[p] = y;")
print("  F:")
print("  return (x);")
print("}")
```

```
python3 gen_la3.py 32700 40 > la3.cmm
ghc -S -O0 la3.cmm -o la3.s
clang-18 --target=loongarch64-linux-gnu -c la3.s
loongarch64-linux-gnu-as la3.s
```

```
la3.s:12:2: error: fixup value out of range [-131072, 131071]
        bltu $a4, $a3, .LcL
        ^
```

The label `.LcL:` is at line 32834. Each of the 40 tests is rewritten, printing as `sltu $t8,  $a1, $a0` and `bnez $t8,  .LcM`, a pair that only `BCOND`, from `genCondFarJump`, prints. GNU as exits 0 without a message, and `objdump` shows `bgeu $a4, $a3, 8` at 0x18.

**What goes wrong.** `replace_jump` rewrites only `BCOND1`, so a `BEQZ` or a `BNEZ` falls to the default case and is never lengthened. The far form a `BCOND1` is rewritten to, a `BCOND` printed as an `slt`, an `sltu` or a `sub.d` into `$t8` and a `beqz $t8` or a `bnez $t8`, itself reaches only 4 MiB, and clang-18 rejects it too in a module of 210000 writes with `case x <# 1# of 1# ->`. `instr_size` counts a `MOV` printed as `li.d` as one instruction, where the assembler may expand it to four. A rewritten `BCOND1` advances the position by 2 where `calc_lbl_positions` counted it as one, so the positions of the labels after it are too small by one each, and a forward branch to one of them can be estimated in range when it is not.

**Affected.** LoongArch 64 at any optimisation level as read in the code, with LLVM's assembler and not with GNU as 2.42, which lengthens the branch, since 9.14.1, shown from Haskell at `-O` and `-O2` and from Cmm at `-O0`, and the `BEQZ` and `BNEZ` route from Haskell at `-O0`.

### 3.3. PowerPC: `makeFarBranches` counts each instruction as one, leaving a conditional branch beyond its reach, which GNU as rejects and LLVM's assembler encodes wrapped

**What happens.** On PowerPC, a conditional branch can be left beyond the reach of `bc`. GNU as rejects the module, and LLVM's assembler encodes it without a message with a wrapped, backward displacement, which is wrong code. This was shown on 64-bit PowerPC ELFv2 from Haskell at `-O0` and `-O`, on ELFv1 from Haskell at `-O0` and on 32-bit PowerPC from Cmm, under target descriptions of those platforms.

**Where.** `makeFarBranches` in `GHC.CmmToAsm.PPC.Instr` ([lines 720--751][u21a]) sizes each block by `blockLen (BasicBlock _ instrs) = length instrs` and rewrites nothing where the procedure's counted length is under `nearLimit` ([line 726][u21b]). `pprInstr` in `GHC.CmmToAsm.PPC.Ppr` prints an `MFOV`, which `%mulmayoflo` emits, as two instructions ([line 730][u21c]).

**Reproducer.** Under a 64-bit PowerPC ELFv2 target description. This script writes a `case x of 0# ->` over N nested `mulIntMayOflo#`, and the `grep` makes it non-exhaustive:

```
import sys
# gen3.py N: f x = case x of 0# -> N nested mulIntMayOflo# over x; _ -> x
n=int(sys.argv[1])
print('{-# LANGUAGE MagicHash #-}\nmodule F where\nimport GHC.Exts\n')
print('f x = case x of\n  0# -> ' + 'mulIntMayOflo# ('*(n-1) + 'mulIntMayOflo# x x' + ') x'*(n-1) + '\n  _ -> x')
```

```
python3 gen3.py 2047 | grep -v '_ -> x' > K2047.hs
ghc -S -O0 -o K2047.s K2047.hs
powerpc64le-linux-gnu-as -o K2047-gas.o K2047.s
clang-18 --target=powerpc64le-linux-gnu -c -o K2047-clang.o K2047.s
llvm-objdump-18 -D K2047-clang.o | grep -A2 "<F_f_info>:" | tail -1
```

GHC exits 0, the output holding a plain `bne`, and GNU as exits 1:

```
K2047.s:23: Error: operand out of range (0x800c is not between 0xffffffffffff8000 and 0x7ffc)
```

clang-18 exits 0, its object holding `bf 2, 0xffffffffffff8028`, the wrapped displacement. 2046 operations stay in range. At `-O` the same holds for a function of two arguments, the script's output with `f x y`, `mulIntMayOflo# x y` innermost, `) y` for each `) x` and `_ -> y` kept: with 2729 operations GNU as reports 0x8004 and clang-18 encodes `bf 2, 0xffffffffffff8020`, and 2728 stay in range. Under a 64-bit PowerPC ELFv1 target description `K2047.hs` at `-O0` gets 0x8014 from GNU as, and the two-argument program at `-O` gets 0x800c. On 32-bit PowerPC, from Cmm only, a procedure of two `bits32` arguments `x` and `y` that, if `x == 0`, jumps over 2300 stores of `%mulmayoflo(x, y)` to `bits32[y]` to a final `return (x)` gets 0x8fc4 from GNU as and `bt 2, 0xffff8fc8` from clang-18.

**What goes wrong.** `blockLen` counts list elements, so each `MFOV`, printed as `mfxer` and an `extrdi` or an `extrwi`, counts as one instruction. The procedure's counted length stays under `nearLimit`, so the first guard returns the blocks untouched and `makeFar` never runs. The margin between `nearLimit`, at most 7000, and the 8192 instructions allowed is meant to absorb such pseudo-instructions, as the comment above it says, and dense ones exceed it. As read in the code, `LDFAR`, `STFAR` and `FETCHPC`, which also print as several instructions, count as one each too. As read in the code of the releases before 8.2.1, the instruction printed as several is `MULLW_MayOflo`, which prints `mullwo`, `mfxer` and `rlwinm`, and before 7.8.1 `makeFarBranches` lies in `AsmCodeGen`.

**Affected.** The PowerPC NCG on every ABI it supports, which share `makeFarBranches`, in every release the repository tags from 7.2.1 on, shown on ELFv2 from Haskell at `-O0` and `-O`, on ELFv1 from Haskell at `-O0` and on 32-bit PowerPC from Cmm.

### 3.4. wasm32: `lower_CmmRegOff` does not truncate a sub-word register plus a literal to the register's width, so a comparison of the sum can give a wrong result

**What happens.** On wasm32, a sub-word register plus a literal is not truncated to the register's width, so `ltWord8# (plusWord8# x (wordToWord8# 1##)) x` returns 0 for `x` 255, where 1 is right. This was shown from Haskell in wasm32 assembly at `-O0`, `-O` and `-O2`, under a wasm32 target description, and clang-18 assembles it, the result being read from the instructions and not run.

**Where.** `cmmMachOpFoldM` in `GHC.Cmm.Opt` ([lines 279--281][u34a]) folds the sum of a register and a literal into a `CmmRegOff`. `lower_CmmRegOff` in `GHC.CmmToAsm.Wasm.FromCmm` ([lines 971--983][u34b]) emits the sum without a truncation, where `lower_MO_Bin_Homo_Trunc` ([lines 272--288][u34c]) applies `truncSubword`.

**Reproducer.** Under a wasm32 target description:

```haskell
{-# LANGUAGE MagicHash, NoImplicitPrelude #-}
module U34min where
import GHC.Prim
g x = ltWord8# (plusWord8# x (wordToWord8# 1##)) x
```

```
ghc -S -O -fforce-recomp -o U34min-O.s U34min.hs
clang-18 --target=wasm32-wasi -c -o U34min-O.o U34min-O.s
llvm-objdump-18 -d U34min-O.o
```

GHC exits 0, and `g`'s code has:

```
	global.get __R2
	i32.const 255
	i32.and
	local.set 0
	local.get 0
	i32.const 1
	i32.add
	local.get 0
	i32.lt_u
```

After the one mask, on the argument as it is read, nothing masks the sum, so for `x` 255 the `i32.lt_u` compares 256 with 255. The same comes at `-O2`, and at `-O0` the sum is `local.get 0; i32.const 1; i32.add` with no mask either. clang-18 exits 0 on the output, and `llvm-objdump-18` prints the same sequence. Where `x` is used once, `g x = word8ToWord# (plusWord8# x (wordToWord8# 1##))`, the read is sunk into the sum, and the output masks it by `i32.add; i32.const 255; i32.and`.

**What goes wrong.** `cmmMachOpFoldM` folds `x + 1`, with `x` a register, into `CmmRegOff x 1` at a sub-word width too. `lower_CmmRegOff` emits the add at the wasm type, `i32`, with no `truncSubword`, where the path for `MO_Add` truncates. Nothing after the add masks the `i32`, so the carry into bit 8 reaches the comparison.

**Affected.** The wasm32 NCG, for a sub-word register plus a literal, since 9.6.1, shown from Haskell at `-O0`, `-O` and `-O2`, assembled by clang-18.

### 3.5. i386: a broadcast, an insert or a pack of a 64-bit integer lane panics in `getRegister'` or emits a `movq` or `pinsrq` that the assembler rejects

**What happens.** On i386, each broadcast, insert and pack of a 64-bit integer lane that was tried fails to compile or to assemble. At `-O1` a broadcast, an insert and a pack of a function's arguments panic with "getRegister(x86) CmmLoad", the broadcast also at `-O2`, where only it was run; otherwise the module compiles to a `movq` from a 32-bit register or a `pinsrq`, which GNU as 2.42 rejects in 32-bit mode. This was shown under an i386 target description at `-O0`, `-O1` and `-O2`, the insert with and without `-msse4.2` and the broadcast under `-O0 -mavx2` too.

**Where.** The case for `MO_V_Broadcast` of `getRegister'` in `GHC.CmmToAsm.X86.CodeGen` ([lines 1076--1084][u37a]) goes for 64-bit lanes to `vector_int64x2_broadcast` ([lines 1413--1421][u37b]) or, under `-mavx2`, `vector_int_broadcast_avx2` ([lines 1361--1378][u37c]), and the insert to `vector_int64x2_insert_sse2` ([lines 3220--3244][u37d]) or `vector_int_insert_pinsr` ([lines 3126--3147][u37e]). Each compiles the lane by `getNonClobberedReg`, through `getRegister'`, whose `CmmLoad` clause panics for a 64-bit load on i386 ([lines 3249--3287][u37f]), and moves it into the vector register by a `PINSR` at `II64` or a `MOVD II64`, which `pprMovdOpOp` in `GHC.CmmToAsm.X86.Ppr` ([lines 1288--1303][u37g]) prints as `movq`. !16813 and !16836, open drafts, move that printing into a `VMOVD` case of `pprVecMnemonic` with the same mapping of `II64` to `movq` and keep the lane in one register and the `CmmLoad` clause's panic, so that, as read in their diffs, neither would cure the bug.

**Reproducer.** Under an i386 target description:

```haskell
{-# LANGUAGE MagicHash, NoImplicitPrelude #-}
module A3 where
import GHC.Prim
f = broadcastInt64X2#
```

```
ghc -S -fforce-recomp -O0 A3.hs -o A3.s; i686-linux-gnu-as --32 A3.s -o A3.o
```

The output has `movq %eax,%xmm0`, and the assembler stops with:

```
A3.s:17: Error: operand type mismatch for `movq'
```

At `-O1` and `-O2` the compile panics with `ghc: panic! (the 'impossible' happened)`, `getRegister(x86) CmmLoad` and `I64[Sp]`. Under `-O0 -mavx2` the output has `movq %eax,%xmm0` and `vpbroadcastq`, and the assembler rejects the `movq` as above. With `f v a = insertInt64X2# v a 0#` at `-O0 -msse4.2` the output has `pinsrq $0,%eax,%xmm0`, which the assembler rejects with `` `pinsrq' is only supported in 64-bit mode ``, and at `-O0` without `-msse4.2` it has `movq %eax,%xmm1`, rejected as above. With `f a b = packInt64X2# (# a, b #)` at `-O0`, under `UnboxedTuples`, and with `f v = plusInt64X2# v (broadcastInt64X2# 5#Int64)` at `-O1`, under `ExtendedLiterals`, the latter's output having `movq $5,%eax` and `movq %eax,%xmm1`, the assembler rejects a `movq` as above. The insert at `-O1 -msse4.2` and the pack at `-O1` panic as the broadcast does, with `getRegister(x86) CmmLoad` and `I64[Sp]`, and at `-O2` only the broadcast was run.

**What goes wrong.** On i386 a 64-bit integer lives in two 32-bit registers, as `iselExpr64` selects it, but the helpers compile the lane by `getNonClobberedReg`, which yields a single register. For a 64-bit load that panics, the `CmmLoad` clause falling through on a 32-bit target; for a 64-bit local it gives one virtual register, and a literal becomes a `MOV II64` printed as `movq`. The helpers then move that register into the vector register by a `MOVD II64` or a `PINSR` at `II64`, printed as `movq` and `pinsrq` of a 32-bit register, and neither exists in 32-bit mode. #25498 states the pack's gap, in a comment that `packInt64X2#` and `unpackInt64X2#` "are not implemented in the i386 NCG". A 256-bit broadcast under `-mavx2` also has #28211's bug, a `ymm` operand of the `movq`, and a broadcast into which an extracted lane is sunk has section 3.6's, a `pextrq` or a `movq` out of the vector.

**Affected.** i386 only, at every optimisation level, since 9.12.1 as read in that release's code, the `pinsrq` and `vpbroadcastq` forms since 9.14.1, shown from Haskell with and without `-msse4.2` and under `-mavx2`, and read in the code to hold from Cmm.

### 3.6. i386: extracting a 64-bit integer lane of a SIMD vector panics in `iselExpr64` or emits a `pextrq` that the assembler rejects

**What happens.** On i386, an unpack of an `Int64X2#` stops the compile with the panic "iselExpr64(i386)", shown at `-O0`, `-O1` and `-O2` under an i386 target description, and so do the unpacks of the 256-bit and 512-bit forms under `-mavx2` and `-mavx512f`. Where the lane is sunk into a broadcast, at `-O1 -msse4.2`, the module compiles to a `pextrq $0,%xmm0,%eax`, which GNU as 2.42 rejects in 32-bit mode. The same unpack compiles on x86-64.

**Where.** `doVecUnpackOp` in `GHC.StgToCmm.Prim` ([lines 2787--2798][u38a]) emits one assignment of an `MO_V_Extract` per lane, which on i386 `stmtToInstrs` in `GHC.CmmToAsm.X86.CodeGen` ([lines 307--317][u38b]) sends, the value being 64 bits wide, to `assignReg_I64Code` ([lines 503--515][u38c]) or `assignMem_I64Code` ([lines 487--502][u38d]). These select the value by `iselExpr64` ([lines 517--812][u38e]), which has no case for `MO_V_Extract` and ends in a catch-all `pprPanic` ([lines 809--812][u38f]), while the case for `MO_V_Extract 2 W64` of `getRegister'` ([lines 1515--1516][u38g]) goes to `vector_int_extract_pextr` ([lines 1995--2014][u38h]) or `vector_int64x2_extract_sse2` ([lines 2060--2078][u38i]).

**Reproducer.** Under an i386 target description:

```haskell
{-# LANGUAGE MagicHash, NoImplicitPrelude, UnboxedTuples #-}
module E1 where
import GHC.Prim
f = unpackInt64X2#
```

```
ghc -S -fforce-recomp -O0 E1.hs -o E1.s
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	iselExpr64(i386)
  %MO_V_Extract_2_W64(_B0::Ix2V128, 0)
```

At `-O1` and `-O2` the same panic comes on `%MO_V_Extract_2_W64(XMM1, 0)`, and on x86-64 the module compiles. `f = unpackInt64X4#` under `-mavx2`, at `-O0` and `-O1`, and `f = unpackInt64X8#` under `-O0 -mavx512f` panic the same way on `MO_V_Extract_4_W64` and `MO_V_Extract_8_W64`. With `f v = case unpackInt64X2# v of (# a, _ #) -> broadcastInt64X2# a`, the lane sunk into the broadcast, at `-O1` the output has `movq %xmm0,%eax`, which `i686-linux-gnu-as --32` rejects with `` operand type mismatch for `movq' ``, and at `-O1 -msse4.2` it has `pextrq $0,%xmm0,%eax`:

```
B1.s:14: Error: `pextrq' is only supported in 64-bit mode
B1.s:15: Error: operand type mismatch for `movq'
```

Line 15 is the broadcast's `movq %eax,%xmm0`, which is section 3.5's bug.

**What goes wrong.** `doVecUnpackOp` emits an assignment `r := MO_V_Extract len w [v, i]` for each lane. On i386 `stmtToInstrs` compiles an assignment of a 64-bit value by `assignReg_I64Code` or `assignMem_I64Code`, which select the value by `iselExpr64`. It has no case for `MO_V_Extract`, so the extraction falls to the catch-all panic. Where sinking instead puts the extraction into an operand of another vector operation, such as a broadcast, which compiles it by `getNonClobberedReg`, it reaches the case for `MO_V_Extract 2 W64` of `getRegister'`. That moves the lane into one 32-bit register by a `PEXTR` or a `MOVD` at `II64`, printed as `pextrq` or `movq`, which the i386 assembler rejects.

**Affected.** i386 only, shown for `Int64X2#` at `-O0`, `-O1` and `-O2` and for the 256-bit and 512-bit forms under `-mavx2` and `-mavx512f`, and read in the code to hold at every optimisation level and since 9.12.1 (the `pextrq` since 9.14.1), a gap that #25498 states for `unpackInt64X2#` without the panic or the `pextrq`.

### 3.7. i386: under `-dynamic` and `-falignment-sanitisation`, `addAlignmentCheck` jumps to `stg_badAlignment_entry` by a bare label, which makes a text relocation in a shared object

**What happens.** On i386 under `-fPIC -fexternal-dynamic-refs`, the flags `-dynamic` implies, with `-falignment-sanitisation`, code that loads an info pointer compiles to `jne stg_badAlignment_entry`, which GNU as 2.42 assembles to an `R_386_PC32` relocation in `.text`. GNU ld, linking the object into a shared library, warns that it creates `DT_TEXTREL`, and under `-z text` it fails. This was shown from Haskell with and without `-O` and from Cmm under an i386 target description, while on x86-64 the same jump assembles to an `R_X86_64_PLT32` relocation, which links.

**Where.** `addAlignmentCheck` in `GHC.CmmToAsm.X86.CodeGen` ([lines 3704--3715][u44a]), called from the case for `MO_AlignmentCheck` of `getRegister'` ([lines 859--860][u44b]), appends a `TEST` and a `JXX_GBL NE` to the bare `ImmCLbl mkBadAlignmentLabel` ([line 3714][u44c]). Under the flag, `wordAligned` in `GHC.Cmm.Info` ([lines 455--460][u44d]) wraps in `MO_AlignmentCheck` the closure pointer from which `closureInfoPtr` loads an info pointer.

**Reproducer.** Under an i386 target description:

```haskell
{-# LANGUAGE NoImplicitPrelude #-}
module T5 where
data T = A
f A = A
```

```
ghc -S -fPIC -fexternal-dynamic-refs -dno-typeable-binds -falignment-sanitisation T5.hs -o T5.s; i686-linux-gnu-as --32 T5.s -o T5.o; readelf -r T5.o
```

The output has `jne stg_badAlignment_entry`, and `readelf -r` shows an `R_386_PC32` relocation against `stg_badAlignment_entry`. `-fPIC -fexternal-dynamic-refs` are the flags `-dynamic` implies, which compiles this module to the same output, and `-dno-typeable-binds` is needed there too. The link needs a `librts.so` that defines `stg_badAlignment_entry`, built from this `rts.s`:

```
	.globl stg_badAlignment_entry
	.type stg_badAlignment_entry,@function
stg_badAlignment_entry:
	ret
```

```
i686-linux-gnu-as --32 rts.s -o rts.o; i686-linux-gnu-ld -m elf_i386 -shared rts.o -o librts.so
```

Linking by `i686-linux-gnu-ld -m elf_i386 -shared T5.o -L. -lrts` exits 0 with:

```
i686-linux-gnu-ld: T5.o: warning: relocation against `stg_badAlignment_entry' in read-only section `.text'
i686-linux-gnu-ld: warning: creating DT_TEXTREL in a shared object
```

With `-z text` the link exits 1 with "read-only segment has dynamic relocations". A module that also applies an unknown function, `g h = h 1#` under `MagicHash`, compiled under the same flags at `-O` has both `jne stg_badAlignment_entry` and `jmp *stg_ap_n_fast@got(%eax)`, the second assembled to an `R_386_GOT32X` relocation, and its object links with the same two warnings and fails under `-z text`.

From Cmm, `A.cmm` shows it under `-dynamic`:

```
#include "Cmm.h"
f (gcptr x) {
  bits32 i;
  i = %INFO_PTR(x);
  return (i);
}
```

```
ghc -S -fPIC -dynamic -falignment-sanitisation A.cmm -o Ad.s; i686-linux-gnu-as --32 Ad.s -o Ad.o; readelf -r Ad.o
```

The output has `jne stg_badAlignment_entry`, which `readelf -r` shows as an `R_386_PC32` relocation, and the same link exits 0 with the same two warnings and fails under `-z text`. Under the same flags an ordinary `jump stg_gc_noregs []` compiles to `jmp *stg_gc_noregs@got(%eax)`. No worse effect was shown: GNU gold links `Ad.o` into a shared object with exit 0, `readelf -d` showing `TEXTREL`, and ld.lld was not tried.

**What goes wrong.** `addAlignmentCheck` appends a conditional jump to the bare `ImmCLbl mkBadAlignmentLabel`, never passing the label through `cmmMakeDynamicReference`, which on i386 under `-dynamic` gives other external jumps a reference through the GOT. For the bare `jne` GNU as emits an `R_386_PC32` against the external symbol in `.text`, which ld turns into a text relocation. On x86-64 GNU as emits an `R_X86_64_PLT32` for the same bare branch, which links. !12378, opened for #23260 on the AArch64 NCG's lack of `-falignment-sanitisation`, removes `addAlignmentCheck` and emits the check in StgToCmm as a call of `stg_badAlignment_entry` that never returns, as read in its diff, and on i386 under `-dynamic` a compiler of master's code compiles such a call from Cmm to a `call *%eax` of the address loaded from the GOT, whose object links into a shared library under `-z text`, so that the change would end the text relocation.

**Affected.** i386 under `-dynamic` with `-falignment-sanitisation`, since 8.4.1, shown from Haskell with and without `-O` and from Cmm.

### 3.8. LoongArch 64: `sbcond` sign-extends the first operand of an equality or a signed comparison in place, so a second operand whose code zero-extends the same register, as in `x < x + y` on `Int16`, makes the branch compare a zero-extended `x`

**What happens.** On LoongArch, `x < x + y` on `Int16` compiles at `-O` to a `bge` that compares a zero-extended `x` with the sign-extended sum, so that, read from the instructions, for every negative `x` and positive `y` the function returns its `False` result where `x < x + y` is `True`, and on `Int8` and `Int32` the same branch comes with `ext.w.b` and `slli.w`. From Cmm, `if (a == %divu(a, b))` on `bits16` compares the same way at `-O0` and `-O`, so that, read from the instructions, it returns 0 for `a` 32768 and `b` 1 where 1 is right, and at `-O` `if (a == b)` alone replaces the 48 bits of `R2` above its low 16 by copies of bit 15. This was shown in assembly under a LoongArch target description, from Haskell at `-O` and from Cmm at `-O0` and `-O`, the output accepted by `loongarch64-linux-gnu-as`, and nothing was run on LoongArch.

**Where.** `genCondJump` in `GHC.CmmToAsm.LA64.CodeGen` sends `MO_Eq` and `MO_Ne` other than with a literal 0 as the second operand, and the signed comparisons ([lines 1612--1617][u60a]), to its local `sbcond` ([lines 1577--1590][u60b]), which at 8, 16 and 32 bits sign-extends the first operand into the register that `getSomeReg` ([lines 345--353][u60c]) returns for it, for a `CmmReg` that register itself, before the second operand's code runs. Several operations of `getRegister'` zero-extend their operands in the operands' own registers, among them `MO_U_Quot` at 8 and 16 bits ([line 697][u60d]) and the unsigned case of `intOp` ([line 1214][u60e]), which serves `MO_Add`, `MO_Sub` and `MO_U_Rem` and, at 32 bits, `MO_U_Quot`. The comment above `getRegister'` ([lines 438--455][u60f]) states the invariant that a register holding a sub-word value holds it zero-extended between operations.

**Reproducer.** Under a LoongArch target description:

```haskell
module HI16 (f) where
import Data.Int
f :: Int16 -> Int16 -> Char
f x y = if x < x + y then 'a' else 'b'
```

```
ghc -S -O HI16.hs
```

```
	ld.hu $a0, $s1, 8
	ext.w.h $a0, $a0
	ld.hu $a1, $s3, 7
	bstrpick.d $a0, $a0, 15, 0
	bstrpick.d $a1, $a1, 15, 0
	add.d $a1, $a0, $a1
	bstrpick.d $a1, $a1, 15, 0
	ext.w.h $a1, $a1
	bge $a0, $a1, .LcOP
```

The block at `.LcOP` returns `'b'`. Read from the instructions, for `x` -1 and `y` 1 `$a0` holds 65535 and `$a1` 0, so the branch is taken and `f` returns `'b'`, and for a negative `x` `$a0` is above every sign-extended 16-bit value. With `Int8` or `Int32` in place of `Int16` the lines are the same but for `ext.w.b` or `slli.w` and the widths of the load and the fields, and `isTrue# (eqWord16# x (plusWord16# x y))` or `isTrue# (eqWord16# x (quotWord16# x y))` on `Word16#` arguments compiles to an `ext.w.h` and then a `bstrpick.d` of `x`'s register before a `bne`, which, read from the instructions, is taken for `x` 32768, with `y` 0 and 1 respectively, so that `f` returns `'b'` where `'a'` is right. At `-O0` no such branch comes, the module calling the `<` of `Ord Int16`, or `isTrue#` on the result of a comparison computed as a value. From Cmm:

```
g (bits16 a, bits16 b) {
  if (a == %divu(a, b)) {
    return (1);
  }
  return (0);
}
```

```
ghc -S -O0 -dcmm-lint sq16.cmm
```

```
	bstrpick.d $a1, $s3, 15 , 0
	ext.w.h $a1, $a1
	bstrpick.d $a1, $a1, 15, 0
	bstrpick.d $a0, $a0, 15, 0
	div.du $a0, $a1, $a0
	ext.w.h $a0, $a0
	beq $a1, $a0, .Lc3
```

Read from the instructions, for `a` 32768 and `b` 1 the branch compares 32768 with the quotient sign-extended, so it is not taken and `g` returns 0. At `-O` the same lines come on `$a0`, with `bstrpick.d $s4, $s4, 15, 0` zero-extending `R2`, the register of `b`, and with `bits8` or `bits32` arguments they come with `ext.w.b` or `slli.w`. With `a + b`, `a & b` or `%modu(a, b)` in place of the quotient the branch, read from the instructions, goes wrong the same way, and so does `%lt(a, a + b)`. The overwritten `R2`, from this procedure at `-O`:

```
g (bits16 a, bits16 b) {
  if (a == b) {
    return (0);
  }
  return (R2);
}
```

```
	ext.w.h $s3, $s3
	ext.w.h $s4, $s4
	beq $s3, $s4, .Lc3
.Lc5:
	move $s3, $s4
```

Read from the instructions, `g` returns 0 for `R1` 3 and `R2` 65536, which at `-O0`, where the extensions are applied to copies, it returns as 65536.

**What goes wrong.** For `x < x + y`, `sbcond` sign-extends `x`'s register by `ext.w.h` ([line 1583][u60g]), the code of the sum then zero-extends the same register by `bstrpick.d`, and `bge` compares that zero-extended `x` with the sum, which `sbcond` sign-extends after its code. At `-O` the argument `b`, and in `if (a == b)` both arguments, are `%MO_XX_Conv_W64_W16` of `R2` and `R1`, whose case in `getRegister'` ([line 608][u60h]) returns the global register itself, the bug of section 4.7, so the division's zero extension of `b` and `sbcond`'s sign extension of its second operand ([line 1585][u60i]) write `R2`. #28050 reports the same in-place sign extension in RISC-V 64's `sbcond`, where, as it states, a later zero extension of the local is a plain move, while on LoongArch `MO_UU_Conv` zero-extends again by `bstrpick.d` ([line 601][u60j]) and the faults shown here are in the comparison and in `R2`; the fix of #28050, !16998, changes no module of the compiler but `GHC.CmmToAsm.RV64.CodeGen`, and no comment on either names LoongArch. Section 3.1 is the converse case, `MO_Add`'s in-place sign extension undoing `ubcond`'s zero extension, and section 4.6 the same undoing by `do_mul_may_oflo`.

**Affected.** LoongArch 64, since 9.14.1, from Haskell at `-O` and from Cmm at `-O0` and `-O`, at 8, 16 and 32 bits, no Cmm file under `rts/` reaching it as read in the code, the sub-word comparisons there all being with a literal.

### 3.9. LoongArch 64: under `-mla664`, `genCmpxchg`'s `amcas_db` writes the memory's old value into the expected value's own register, so the success test of a compare-and-swap after it always passes

**What happens.** On LoongArch under `-mla664`, `casIntArray#` followed by `r ==# old` on its result compiles at `-O0` and `-O` to an `amcas_db.d` whose first register, into which the instruction writes the memory's old value, is then used as `old`, so that, read from the instructions, the test gives 1 whether or not the swap succeeded, and so it does with `casInt8Array#` to `casInt64Array#`, `atomicCasAddrAddr#`, `atomicCasWordAddr#` and `atomicCasWord8Addr#` to `atomicCasWord64Addr#`. Read from the instructions, an atomic increment that retries while `r /=# old` loses its increment when another thread has changed the memory, and master's `rts/PrimOps.cmm` compiled under `-mla664` with `THREADED_RTS` makes `stg_casMutVarzh`, `stg_casArrayzh` and `stg_casSmallArrayzh` report success for a failed swap and makes `stg_atomicModifyMutVar2zh`, behind `atomicModifyIORef` as read in the code, and `stg_atomicModifyMutVarzuzh` lose an update in the same way; where the expected value is the same variable as the new value or the address, `loongarch64-linux-gnu-as` rejects the `amcas_db.d`. This was shown in assembly under a LoongArch target description, from Haskell and from the RTS's Cmm at `-O0` and `-O`, the other output accepted by `loongarch64-linux-gnu-as`, and nothing was run on LoongArch.

**Where.** Under `-mla664`, `genCmpxchg` in `GHC.CmmToAsm.LA64.CodeGen` ([lines 1969--1991][u62a], the path at [lines 1978--1988][u62b]) emits `AMCASDB format (OpReg w expe_reg) (OpReg w new_reg) (OpReg w addr_reg)` and then `MOV (OpReg w dst_reg) (OpReg w expe_reg)` ([lines 1986--1987][u62c]), `expe_reg` being the register that `getSomeReg` ([lines 345--353][u62d]) returns for the expected value, for a `CmmReg` that register itself ([lines 540--543][u62e]) and for a literal 0 the zero register ([line 469][u62l]). `GHC.CmmToAsm.LA64.Instr` gives the first operand of `AMCASDB` as modified ([line 180][u62f]), and the LoongArch manual specifies that `amcas` writes the memory's old value, sign-extended, into that register whether or not the values are equal. `GHC.StgToCmm.Prim` gives `MO_Cmpxchg` for `casIntArray#` and its sized forms ([lines 1198--1207][u62g]) and for `atomicCasAddrAddr#`, `atomicCasWordAddr#` and its sized forms ([lines 998--1009][u62h]), and `casMutVar#` is a call of `stg_casMutVarzh` in `rts/PrimOps.cmm` ([lines 839--868][u62i]), which uses `%cmpxchgW`.

**Reproducer.** Under a LoongArch target description:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module HCas (f) where
import GHC.Exts
f :: MutableByteArray# s -> Int# -> Int# -> State# s -> (# State# s, Int# #)
f arr old new s = case casIntArray# arr 0# old new s of
  (# s1, r #) -> (# s1, r ==# old #)
```

```
ghc -S -O -mla664 HCas.hs
```

```
	addi.d $a0, $s4, 16
	amcas_db.d $s5, $s6, $a0
	move $a0, $s5
	sub.d $s3, $a0, $s5
	sltui $s3, $s3, 1
```

Read from the instructions, `$s5` being `R3`, which holds `old`, `amcas_db.d` writes the memory's old value into `R3`, `move $a0, $s5` copies it as `r` and `sub.d` subtracts `R3` from its copy, so `f` returns 1 for a memory word of 7 and an `old` of 5, where 0 is right. At `-O0` the lines are `amcas_db.d $a1, $a0, $a2`, `move $a0, $a1` and `sub.d $a0, $a0, $a1` on a copy of `R3`, with `amcas_db.b`, `.h` or `.w` the same at the other widths, and without `-mla664` `f` calls `hs_cmpxchg64`. An atomic increment:

```haskell
inc :: MutableByteArray# s -> State# s -> (# State# s, Int# #)
inc arr s = case atomicReadIntArray# arr 0# s of
  (# s1, old #) -> case casIntArray# arr 0# old (old +# 1#) s1 of
    (# s2, r #) -> if isTrue# (r /=# old) then inc arr s2 else (# s2, old #)
```

compiles at `-O` under `-mla664` to:

```
.LcxW:
	addi.d $a1, $a0, 16
	ld.d $a1, $a1 , 0
	dbar 0x10
	addi.d $a2, $a0, 16
	addi.d $a3, $a1, 1
	amcas_db.d $a1, $a3, $a2
	move $a2, $a1
	bne $a2, $a1, .LcxW
```

Read from the instructions, the `bne` is never taken, so for a word of 5 that another thread sets to 7 between the `ld.d` and the `amcas_db.d`, `inc` returns 7 and leaves 7, where a retry leaves 8. In `rts/PrimOps.cmm` at master, compiled whole by `ghc -S -O -mla664 -optc-DTHREADED_RTS PrimOps.cmm` with master's private RTS headers on the include path and the generated ones of an x86-64 build, `stg_casMutVarzh`'s `(h) = prim %cmpxchgW(..., old, new); if (h != old)` compiles to:

```
	addi.d $a0, $s3, 8
	amcas_db.d $s4, $s5, $a0
	move $a0, $s4
	bne $a0, $s4, .Lc8P
```

Read from the instructions, for a failed swap it returns 0 and the new value, where 1 and the value found are right, and `stg_atomicModifyMutVar2zh`'s `if (h != x) { goto retry; }` compiles to `amcas_db.d $a3, $a0, $a4`, `move $a4, $a3` and `bne $a4, $a3, .Lc9j`, which is never taken. With `casIntArray# arr 0# x x s` as a function's body, the expected and the new value being one variable, the `-O` output has `amcas_db.d $s5, $s5, $a0`, which GNU as rejects with `AMO insns require rd != base && rd != rt when rd isn't $r0`.

**What goes wrong.** For a `CmmReg` expected value, `expe_reg` is that register itself, a global such as `R3` at `-O` and the local of `old` at `-O0`, so `amcas_db` ([lines 1986--1987][u62c]) writes the memory's old value into it, which is right for `dst`, and each later use of the expected value, as `r ==# old` or `if (h != old)`, uses the value found in memory. Where the expected value is a literal other than 0, as `stg_AP_STACK_info` in `stg_AP_STACK`'s entry code in `rts/Apply.cmm`, its register is a fresh one and the comparison after it loads the label again, so that, read from the instructions, the comparison is right, while for a literal 0, as in `casIntArray# arr 0# 0# new` or `registerTickyCtr`'s compare-and-swap under `-ticky`, the first register of the `amcas_db.d` is `$zero` and the result is moved from `$zero`, so that, read from the instructions, at `-O0` and `-O` the result is 0 whatever the memory held and a test of it against 0 always passes. Where the expected value is the same variable as the new value or the address, `getSomeReg` returns one register for both, and in the `amcas_db.d $s5, $s5, $a0` that results, or the `amcas_db.d $s4, $s5, $s4` of `atomicCasAddrAddr# p p new` at `-O`, the first register is also the second or the third, which GNU as rejects. `genXchg` ([lines 1993--2013][u62j]) writes the old value of `amswap_db` into a fresh `tmp`, so with `atomicExchangeWordAddr#` the registers of operands used after it are unchanged, though, as section 3.10 shows, the register allocator can give `tmp` the register of an operand that dies there, which GNU as rejects. Section 4.7's in-place write is an extension of a global register under `MO_XX_Conv` and #28051's is `genBitRev`'s bit reversal of a `CmmReg` argument in its own register, its fix !16952 open, while here it is the atomic instruction's own result, reaching locals as well as globals, and 2e39a340868 (!15243) kept the source register of `genClz` and `genCtz` unwritten by computing into the destination register and a fresh register, as its diff shows.

**Affected.** LoongArch 64 under `-mla664`, without which `genCmpxchg` calls the C function of `cmpxchgLabel w` ([lines 1990--1991][u62k]), at 8, 16, 32 and 64 bits, from Haskell code compiled with the flag and from the RTS's Cmm when the RTS is built with it, which, as read in the code, no file of the build system at master does, since 5ae43275ae (!15515), first in the pre-release 10.0.1-alpha1.

### 3.10. LoongArch 64: under `-mla664`, the register allocator can give `genXchg`'s `amswap_db` its address's or its new value's register as its destination, which GNU as rejects

**What happens.** On LoongArch under `-mla664`, `atomicSwapMutVar#`, `atomicExchangeWordAddr#` and `atomicExchangeAddrAddr#` compile at `-O0` where the value or the address is not used after the exchange, and at `-O` where it is computed in the function, as by `plusAddr#` or for the field of a `MutVar#`, in each function shown, to an `amswap_db.d` whose first register is also its second or its third, which `loongarch64-linux-gnu-as` rejects, and so do a module of one function compiled under `-ticky` and Cmm's `%xchg8` to `%xchg64`. A copy of `GHC.Internal.IORef`'s `atomicSwapIORef` is rejected in the same way at `-O0` and `-O`, while a module compiled with the flag that calls the libraries' `atomicSwapIORef` or `atomicWriteIORef` compiles at `-O0` and `-O` to a call of the libraries' code. This was shown in assembly under a LoongArch target description, from Haskell at `-O0` and `-O` and from hand-written Cmm, and nothing was run on LoongArch.

**Where.** Under `-mla664`, `genXchg` in `GHC.CmmToAsm.LA64.CodeGen` ([lines 1993--2013][u63a]) allocates a fresh `tmp` by `getNewRegNat` and emits `AMSWAPDB format (OpReg w tmp) (OpReg w val_reg) (OpReg w addr_reg)` and then `MOV (OpReg W64 dst_reg) (OpReg W64 tmp)` ([lines 2009--2010][u63b]), `val_reg` and `addr_reg` being the registers `getSomeReg` returns for the value and the address, and the three operands printing in that order as the rd, rk and rj of `amswap_db.d`. `GHC.CmmToAsm.LA64.Instr` gives the first operand of `AMSWAPDB` as written only ([line 174][u63c]), under a comment that an `AM*` instruction whose rd and rj are one register "will trigger an Instruction Non-defined Exception" and that "Here should be avoided" ([lines 172--173][u63d]), and `genRaInsn` in `GHC.CmmToAsm.Reg.Linear` frees the registers of the temporaries an instruction reads and that die there before it allocates those the instruction writes ([lines 558--567][u63e]). `GHC.StgToCmm.Prim` gives `MO_Xchg` for `atomicSwapMutVar#`, at the address of the `MutVar#`'s field ([lines 345--348][u63f]), and for `atomicExchangeAddrAddr#` and `atomicExchangeWordAddr#` ([lines 975--978][u63g]), and `registerTickyCtr` in `GHC.StgToCmm.Ticky` emits one under `-ticky` ([line 555][u63h]).

**Reproducer.** Under a LoongArch target description:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module HX2 (f) where
import GHC.Exts
f :: Addr# -> Word# -> State# s -> (# State# s, Word# #)
f p v s = atomicExchangeWordAddr# p v s
```

```
ghc -S -O0 -mla664 HX2.hs
loongarch64-linux-gnu-as -o HX2.o HX2.s
```

```
	move $a0, $s5
	move $a1, $s4
.Lcwo:
	amswap_db.d $a0, $a0, $a1
```

```
HX2.s:16: Fatal error: AMO insns require rd != base && rd != rt when rd isn't $r0
```

Here `$a0` is first a copy of `v`, from `R3`, and so the first and the second register of `amswap_db.d` are one. At `-O` the instruction is `amswap_db.d $a0, $s5, $s4` on `R3` and `R2` themselves, which assembles, and without `-mla664` both levels call `hs_xchg64`. With `atomicSwapMutVar#`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module HXM (f) where
import GHC.Exts
f :: MutVar# s a -> a -> State# s -> (# State# s, a #)
f m v s = atomicSwapMutVar# m v s
```

```
ghc -S -O -mla664 HXM.hs
loongarch64-linux-gnu-as -o HXM.o HXM.s
```

```
	addi.d $a0, $s4, 8
	amswap_db.d $a0, $s5, $a0
```

```
HXM.s:14: Fatal error: AMO insns require rd != base && rd != rt when rd isn't $r0
```

Here `$a0` holds the address `R2 + 8` of the field, and so the first and the third register are one, and at `-O0` the instruction is `amswap_db.d $a0, $a0, $a2`, rejected in the same way. A copy of `atomicSwapIORef` gives `amswap_db.d $a1, $a2, $a1` at `-O`, and a module of `k x = x + 1` under `-mla664 -ticky` gives `amswap_db.d $a1, $a2, $a1` for `ticky_entry_ctrs` at `-O0` and `-O`, each rejected in the same way.

**What goes wrong.** As `tmp` is written only, where `val_reg` or `addr_reg` is a temporary that dies at the instruction, as a copy of an argument at `-O0` or an address computed as `R2 + 8` at `-O`, the allocator can give `tmp` its register, as read in the code, and in each such case shown it does. The LoongArch manual specifies that an `AM*` instruction whose rd is its rj raises an Instruction Non-defined Exception and that one whose rd is its rk gives an uncertain result, GNU as rejects both, and the comment above the usage names only the first. Where both operands are global registers themselves, as `R2` and `R3` for `atomicExchangeWordAddr# p v s` at `-O`, `tmp` gets another register and the output assembles. Section 3.9's rejected `amcas_db.d $s5, $s5, $a0` comes instead from `getSomeReg` returning one register for an expected and a new value that are one variable, the first operand of `AMCASDB` being modified ([line 180][u63i]) and so, as read in the code, live into the instruction, while here `tmp` is a temporary of its own and the allocator gives it the register of another operand. `AMADDDB`, `AMANDDB`, `AMORDB` and `AMXORDB` have the usage of `AMSWAPDB` ([lines 175--178][u63j]), and `GHC.CmmToAsm.LA64.CodeGen` at master emits none of them.

**Affected.** LoongArch 64 under `-mla664`, without which `genXchg` calls the C function of `xchgLabel w` ([lines 2012--2013][u63k]), from Haskell code compiled with the flag, `-ticky` code among it, and from Cmm that uses `%xchg8` to `%xchg64`, which, as read in the code, no Cmm file at master does, since 5ae43275ae (!15515), first in the pre-release 10.0.1-alpha1.

## 4. Other effects on i386, 32-bit PowerPC, RISC-V 64 or LoongArch, and severe ones reached only from Cmm outside the RTS

### 4.1. LoongArch 64: a 32-bit `MO_S_MulMayOflo` panics in `GHC.CmmToAsm.LA64.Ppr`, `do_mul_may_oflo` giving `MULW` 64-bit operands

**What happens.** On LoongArch, a 32-bit `%mulmayoflo` in Cmm stops the compile with the panic "LA64.ppr: MULW error:", while the 16- and 64-bit forms compile and assemble. This was shown under a LoongArch target description at `-O0` and `-O`.

**Where.** The 32-bit equation of `do_mul_may_oflo`, local to `getRegister'` in `GHC.CmmToAsm.LA64.CodeGen` ([lines 1327--1338][u18a]), builds a `MULW` whose three operands are 64-bit registers. `pprInstr` in `GHC.CmmToAsm.LA64.Ppr` ([lines 694--696][u18b]) prints a `MULW` only with 32-bit source operands and panics otherwise.

**Reproducer.** Under a LoongArch target description:

```
g (bits32 a, bits32 b) {
  return (%mulmayoflo(a, b));
}
```

```
ghc -S -O0 -dcmm-lint m1.cmm
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	LA64.ppr: MULW error: 
  W64 $a0 W64 $a1 W64 $a0
```

The same panic comes at `-O`. The same operation at `bits16` and at `bits64` compiles at `-O0` and `-O`, and `loongarch64-linux-gnu-as` accepts its output. As read in the code, no Haskell or RTS program reaches it: the one emitter of `MO_S_MulMayOflo`, `IntMulMayOfloOp` in `GHC.StgToCmm.Prim`, gives `wordWidth platform`, 64 bits here, and no Cmm file under `rts/` or `libraries/` uses `%mulmayoflo`.

**What goes wrong.** `do_mul_may_oflo W32 x y` emits `MULW (OpReg W64 tmp1) (OpReg W64 reg_x) (OpReg W64 reg_y)`. The printer's `MULW` case requires `OpReg W32` for both source operands and otherwise calls `pprPanic`. GHC's own test `MulMayOflo_full.cmm` panics the same way at `-O0` and `-O` and compiles with its 16 `::I32` lines deleted, but its `test` call in `all.T` marks it `expect_broken(23742)` except on `aarch64`, `x86_64`, `i386` and `riscv64`, so on LoongArch this panic is counted as an expected failure of #23742, a report of 2023 on sub-word inputs that names no panic. The general equation of the same function, which sign-extends 8- and 16-bit operands in their own registers, has a different bug, that of section 4.6.

**Affected.** LoongArch 64, from Cmm at `-O0` and `-O`, since 9.14.1.

### 4.2. 32-bit PowerPC: `iselExpr64` panics on a 64-bit conversion from fewer than 32 bits and on most 64-bit arithmetic

**What happens.** On 32-bit PowerPC, Cmm that stores or returns a 64-bit value computed by a widening conversion from 8 or 16 bits, a product, a shift or a bitwise `&` stops the compile with the panic "iselExpr64(powerpc)". All seven such cases tried panic at both `-O0` and `-O1`, under a 32-bit PowerPC Linux target description, while a conversion from 32 bits and a sum compile. Nothing was assembled, and as read in the code no Haskell program reaches the panic: every 64-bit integer arithmetic primop, guarded there by `allowArith64` in `opTranslate64` or by `allowQuot64`, both `False`, becomes a C call such as `hs_mul64`, as do the 64-bit conversions of FFI arguments and unboxed sums.

**Where.** `assignMem_I64Code` ([line 303][u20a]) and `assignReg_I64Code` ([line 314][u20b]) in `GHC.CmmToAsm.PPC.CodeGen` select a 64-bit value by `iselExpr64` ([lines 328--399][u20c]), whose catch-all case ([lines 396--399][u20d]) calls `pprPanic`. `stgToCmmAllowArith64` in `GHC.Driver.Config.StgToCmm` ([line 60][u20e]) is `False` for this target, so StgToCmm emits 64-bit arithmetic there as callish MachOps.

**Reproducer.** Under a 32-bit PowerPC Linux target description:

```
f (bits64 a) {
  return (a << 3);
}
```

```
ghc -S -O0 sh3.cmm
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	iselExpr64(powerpc)
  _c1::I64 << 3
```

The same panic comes at `-O`, on `I64[Sp] << 3`. A store of the shifted value panics alike:

```
f (bits32 p, bits32 q) {
  bits64 a;
  a = bits64[p];
  bits64[p] = a << 3;
  return ();
}
```

```
ghc -S -O0 -o sh-O0.s sh.cmm
```

```
ghc: panic! (the 'impossible' happened)
  GHC version 10.1.20261124:
	iselExpr64(powerpc)
  _c3::I64 << 3
```

The same store of `%zx64(x)` or `%sx64(x)` with `x` a `bits8` or a `bits16`, of a product of two `bits64` loads and of their `&` panics alike, at `-O0` and at `-O1`. The expression in the panic is, for instance, `%MO_UU_Conv_W8_W64(_c2::I8)` at `-O0` and `%MO_UU_Conv_W8_W64(%MO_XX_Conv_W32_W8(R2))` at `-O1` for `%zx64` of a `bits8`, and `I64[R1] * I64[R2]` at `-O1` for the product. `%zx64` and `%sx64` of a `bits32` and the sum of two `bits64` loads compile at both levels.

**What goes wrong.** On this 32-bit target a 64-bit value is selected by `iselExpr64`, which has cases for loads, local registers, `CmmRegOff`, literals, `MO_Add`, `MO_Sub` and the two conversions from 32 to 64 bits alone. Any other 64-bit expression falls to the catch-all, which calls `pprPanic`. The other 64-bit MachOps without a case panic the same way, as read in the code and shown for `MO_Or`, `MO_Xor` and `MO_U_Shr` at `-O0` and `-O1`. GHC's own testsuite Cmm reaches the panic: `T22871_cmm.cmm`, `JumpTableNoStackDealloc_cmm.cmm`, `T24556.cmm`, `T25601a.cmm` and T20638 each panic under this target description, adding `MO_U_Rem` and `MO_S_Neg` to the MachOps shown, though compiled with RTS headers of x86-64, each expression being of a type its source declares 64-bit. The `test` calls in `all.T` of T22871, T24556 and T25601 have no architecture guard and JumpTableNoStackDealloc's skips i386, its comment saying that i386 lacks `MO_U_Rem W64`, but not PowerPC, while master's RTS Cmm, compiled under approximate 32-bit PowerPC headers whose structure offsets may be wrong, does not reach the panic.

**Affected.** The 32-bit PowerPC NCG, from Cmm, in every release the repository tags from 7.2.1 on, shown on Linux at `-O0` and `-O1` and read in the code to hold at every optimisation level.

### 4.3. i386: `getAmode` passes a `CmmRegOff`'s offset to a scaled-index address without narrowing it to 32 bits, so the assembler warns as it shortens the displacement

**What happens.** On i386, a load whose address adds a shifted index to a register plus literals summing past 32 bits can compile to a displacement wider than 32 bits, such as `movl -4294967296(%eax,%eax,4),%esi`, which GNU as 2.42 assembles with the warning "Warning: 0xffffffff00000000 shortened to 0x0". clang-18's assembler only warns too, and as read in the code the offset wraps modulo 2^64, keeping its value modulo 2^32, so the address is the one meant. This was shown from Haskell under an i386 target description at `-O1` and `-O2`, and from Cmm at `-O0` and `-O`.

**Where.** The clause of `getAmode` in `GHC.CmmToAsm.X86.CodeGen` ([line 3465][u42a]) for `CmmRegOff x offset` plus `y << shift` ([lines 3502--3504][u42b]) passes the offset as it is to `x86_complex_amode` ([lines 3601--3612][u42c]). That function builds the displacement as `ImmInt (fromIntegral offset)` ([line 3611][u42d]), which is printed whole. The offset comes from the case of `cmmMachOpFoldM` in `GHC.Cmm.Opt` for a `CmmRegOff` plus a literal ([lines 282--284][u42e]).

**Reproducer.** Under an i386 target description:

```haskell
{-# LANGUAGE NoImplicitPrelude, MagicHash #-}
module H5 where
import GHC.Prim
f p = indexIntOffAddr# (plusAddr# (plusAddr# p -2147483648#) -2147483648#) (addr2Int# p)
```

```
ghc -S -O1 H5.hs -o H5-O1.s; i686-linux-gnu-as --32 H5-O1.s -o H5-O1.o
```

```
	movl -4294967296(%eax,%eax,4),%esi
```

The assembler warns `H5-O1.s:15: Warning: 0xffffffff00000000 shortened to 0x0` and exits 0, and the same comes at `-O2`. With `-ddump-opt-cmm -dppr-debug` the load's address prints as `(_tp::I32 + -4294967296) (+[W32]) (_tp::I32 (<<[W32]) 2)`, the bare `+` being a `CmmRegOff`'s. At `-O0` the output has separate `addl`s and no warning, sinking being what builds the sum.

From Cmm, `f.cmm` shows it at `-O0` too:

```
f (bits32 p, bits32 i)
{
  bits32 r;
  r = bits32[(((p + 2147483647) + 2147483647) + 2) + (i << 2)];
  return (r);
}
```

```
ghc -S -O0 f.cmm -o f-O0.s; i686-linux-gnu-as --32 f-O0.s -o f-O0.o
```

```
	movl 4294967296(%ecx,%eax,4),%eax
```

The assembler warns `Warning: 0x100000000 shortened to 0x0`, and at `-O` the output has `movl 4294967296(%esi,%eax,4),%esi` and the same warning. With `-ddump-opt-cmm` the load prints as `I32[(_c1::I32 + 4294967296) + (_c2::I32 << 2)]`.

**What goes wrong.** `cmmMachOpFoldM`'s case for a `CmmRegOff` plus a literal narrows each literal to its width but not their sum, so the literals of `f.cmm` fold into an offset of 2^32, the unnarrowed sum that also gives section 2.14's `add` its wide immediate. The `getAmode` clause passes the `CmmRegOff`'s offset, an `Int`, to `x86_complex_amode` without narrowing it to the register's width, and the displacement that function builds, `ImmInt (fromIntegral offset)`, is printed in full. Another clause of `getAmode`, whose guard admits any offset at shifts 0 to 2, reaches the same `x86_complex_amode` in section 4.4. On i386 a register is 32 bits wide, so the offset means its value modulo 2^32, which GNU as computes when it shortens the displacement, warning from magnitude 2^32 on. Unlike #28105 on x86-64, where one 64-bit literal reaches the clause and the assembler errors, on i386 two literals must be summed into a `CmmRegOff`, and the result is a warning.

**Affected.** i386, since 7.10.1, at most an assembler warning, shown from Haskell at `-O1` and `-O2` and from Cmm at `-O0` and `-O`, the same clause on x86-64 being #28105's, whose fix, !17002, queued for merging, narrows the displacement to the word width and so, as read in its diff, would end the warning on i386 too.

### 4.4. i386: `getAmode` admits any offset at shifts 0 to 2 of `x + ((y << shift) + offset)`, so the assembler warns as it shortens the displacement

**What happens.** On i386, a load from `x + ((y << 2) + offset)` with an offset past 32 bits compiles to a displacement of that magnitude, such as `movl -4294967296(%eax,%ecx,4),%esi`, which GNU as 2.42 assembles with the warning "Warning: 0xffffffff00000000 shortened to 0x0". As read from the instructions, the address is the one meant, so the consequence is the warning alone. This was shown from Haskell under an i386 target description at `-O1` and `-O2`, and from Cmm at `-O0` and `-O`.

**Where.** The clause of `getAmode` in `GHC.CmmToAsm.X86.CodeGen` ([lines 3510--3514][u43a]) for `x + ((y << shift) + offset)` has a guard ([lines 3512--3513][u43b]) that tests `is32BitInteger offset` at shift 3 alone. It passes the offset to `x86_complex_amode` ([lines 3601--3612][u43c]), which builds the displacement as `ImmInt (fromIntegral offset)` ([line 3611][u43d]).

**Reproducer.** Under an i386 target description:

```haskell
{-# LANGUAGE NoImplicitPrelude, MagicHash #-}
module E5 where
import GHC.Prim
f p i = indexIntOffAddr# (plusAddr# (plusAddr# (indexAddrOffAddr# p 0#) -2147483648#) -2147483648#) i
```

```
ghc -S -O1 E5.hs -o E5-O1.s; i686-linux-gnu-as --32 E5-O1.s -o E5-O1.o
```

```
	movl -4294967296(%eax,%ecx,4),%esi
```

The assembler warns `E5-O1.s:17: Warning: 0xffffffff00000000 shortened to 0x0` and exits 0, and the same comes at `-O2`. With `-ddump-opt-cmm -dppr-debug` the assignment prints as `R1 = I32[I32[I32[BaseReg (+[W32]) 8]] (+[W32]) ((I32[BaseReg (+[W32]) 16] (<<[W32]) 2) (-[W32]) 4294967296)];`, the form `x + ((y << 2) + offset)` with the offset -2^32, the Cmm printer showing an added negative literal as a subtraction. At `-O0` the output has `movl (%ecx,%eax,4),%eax` and no warning.

From Cmm, `c.cmm` shows it at `-O0` too:

```
c (bits32 p, bits32 i)
{
  bits32 r;
  r = bits32[p + ((i << 2) + 4294967296)];
  return (r);
}
```

```
ghc -S -O0 -dcmm-lint c.cmm -o c-O0.s; i686-linux-gnu-as --32 c-O0.s -o c-O0.o
```

```
	movl 4294967296(%ecx,%eax,4),%eax
```

```
c-O0.s:9: Warning: 0x100000000 shortened to 0x0
```

At `-O` the output has `movl 4294967296(%esi,%eax,4),%esi` and the same warning, and both objects are assembled.

**What goes wrong.** At shifts 0 to 2 the guard admits any offset, `&&` binding tighter than `||`. The clause passes the `Integer` offset to `x86_complex_amode` without narrowing it, and its `ImmInt (fromIntegral offset)` is printed whole. On i386 the assembler shortens the displacement modulo 2^32, which gives the address meant, warning from magnitude 2^32 on. The difference from #28105 on x86-64 is that from Haskell on i386 two literals must be summed into a `CmmRegOff` whose register sinking replaces by its load, and that the result is a warning. The clause for a `CmmRegOff` plus a shifted index, which has no guard on the offset, reaches the same `x86_complex_amode` in section 4.3.

**Affected.** i386, since 7.2.1 or earlier, shown from Haskell at `-O1` and `-O2` and from Cmm at `-O0` and `-O`, the same clause on x86-64 being #28105's, whose fix, !17002, queued for merging, narrows the displacement to the word width and so, as read in its diff, would end the warning on i386 too.

### 4.5. RISC-V 64 and LoongArch 64: `pprNatCmmDecl` prints the procedure's alignment before its section directive, so `-fproc-alignment` pads the section before it and leaves the procedure unaligned

**What happens.** Under RISC-V 64 and LoongArch 64 target descriptions, `-fproc-alignment=N` puts each procedure's `.balign N` before the procedure's `.section .text`, so that it pads whatever section the previous declaration left current and, for N over 8, the procedure's info table can land off the boundary. There is no incorrect result, crash, panic or assembler error, but the flag fails to align, which defeats its use, stable code placement for benchmarking. This was shown at the default optimisation level in assembly, objects and `ld -shared` output.

**Where.** `pprNatCmmDecl` in `GHC.CmmToAsm.RV64.Ppr` puts `pprProcAlignment` before `case topInfoTable proc of` ([lines 32--33][u54a]), each case of which then begins with `pprSectionAlign config (Section Text ...)` ([line 36][u54b]) ([line 47][u54c]), and `GHC.CmmToAsm.LA64.Ppr` does the same ([lines 35--36][u54d]) ([line 39][u54e]) ([line 50][u54f]). `pprNatCmmDecl` in `GHC.CmmToAsm.X86.Ppr` has instead a `vcat` of `pprSectionAlign config (Section Text proc_lbl)` and then `pprProcAlignment config` ([lines 99--106][u54g]).

**Reproducer.** Under a RISC-V 64 target description:

```haskell
main = main
```

```
ghc -S -fproc-alignment=64 D2.hs -o D2-rv64.s
riscv64-linux-gnu-as D2-rv64.s -o D2-rv64.o; riscv64-linux-gnu-ld -shared D2-rv64.o -o D2-rv64.so; nm -n D2-rv64.so
```

The second `.balign 64` follows the SRT in `.data`:

```
.section .data
	.balign 8
.Lu3_srt:
	.quad	stg_SRT_2_info
	.quad	ghczminternal_GHCziInternalziTopHandler_runMainIO_closure
	.quad	Main_main_closure
	.quad	0
	.balign 64
.section .text
	.balign 8
```

In the shared object that GNU ld 2.42 links, `.text` lies at 0x440, `Main_main_info` at 0x450, its table at 0x440, on 64, and `ZCMain_main_info` at 0x4c0, its table at 0x4b0, 0x30 past 64. Under LoongArch 64, `ZCMain_main_info` lies at 0x548, its table at 0x538. The object's offsets are no evidence, as a table sits on 64 there only by the nops that `R_RISCV_ALIGN` (`R_LARCH_ALIGN` on LoongArch 64) reserves and the linker deletes. A module defining `f x = x` and `g x y = y` gives `G_g_info` at linked 0x388, its table at 0x370, under RISC-V 64, and 0x380, its table at 0x368, under LoongArch 64, while on x86-64 `ghc -c -fproc-alignment=64` puts `G_f_info` at 0x18 and `G_g_info` at 0x58, both tables on 64. Under `-split-sections` the flag aligns no procedure: `objdump -h` gives each `.text.NAME` section the alignment 2**3 under RISC-V 64 and LoongArch 64, against 2**6 on x86-64.

The assembler and `ld -shared` exit 0 on every input tried, the padding landing in `.data`, `.rodata.str`, `.bss` and `.data.rel.ro`, and every table and symbol resolves where its labels say. The sections walked as arrays, `.init_array` under `-fhpc` and `-finfo-table-map`, the IPE data and `.debug_*` under `-g`, come after the last `.balign 64`. Nothing was run, no emulator being installed, and no full executable was linked, those targets' RTS libraries not being at hand.

**What goes wrong.** The alignment directive applies to the section current where it is printed, the previous procedure's or data's, so the procedure's own section gets only its `.balign 8`. The first procedure of a file is aligned only where the file starts in `.text`, and where data comes first it is not. So in a module declaring `data T = A` the padding lands in `.rodata.str` and the constructor's info table lies at linked 0x750, 0x10 past 64, and in Cmm whose first section is `.bss` the padding lands there. #20758 reported the directive before the section directive on x86-64, and b56d737974 (2023-03-29, first released in 9.8.1) removed it from `GHC.CmmToAsm.X86.Ppr`, which also printed one after it, while the RISC-V 64 NCG, from 1c479c01d9 (2023-05-01), has the old order.

**Affected.** RISC-V 64 since 9.12.1 and LoongArch 64 since 9.14.1, for any valid N over 8, shown at the default level in assembly, objects and `ld -shared` output, no linked RISC-V or LoongArch program being run.

### 4.6. LoongArch 64: an 8- or 16-bit `MO_S_MulMayOflo` sign-extends its operands in place, so an unsigned branch on one of them compares a sign-extended value

**What happens.** On LoongArch, `if (a < %mulmayoflo(a, b) + 40000::bits16)` in Cmm, on `bits16` arguments, compiles to a `bltu` that compares a sign-extended `a`, so that, read from the instructions, the procedure returns 0 for `a` from 32768 to 39999 with `b` 0, where 1 is right; with `bits8` arguments and `200::bits8` it returns 0 for `a` from 128 to 199 alike. At `-O` the sign extension also overwrites `R2`, the register of the argument `b`, so that, read from the instructions, a procedure returning `R2` after testing `%mulmayoflo(a, b) != 0::bits16` returns 0 for `R2` 65536, which at `-O0` it returns as 65536. This was shown in assembly under a LoongArch target description, from Cmm at `-O0` and `-O`, the output accepted by `loongarch64-linux-gnu-as`, and nothing was run on LoongArch.

**Where.** The general equation of `do_mul_may_oflo`, local to `getRegister'` in `GHC.CmmToAsm.LA64.CodeGen` ([lines 1341--1387][u59a]), sign-extends the operands of an 8- or 16-bit `MO_S_MulMayOflo` by `signExtend` and its local `extend` into the registers that `getSomeReg` ([lines 345--353][u59b]) returns for them, which for a `CmmReg` is that register itself. `genCondJump`'s `ubcond` ([lines 1562--1575][u59c]) zero-extends the first operand's register before the second operand's code runs, and the comment above `getRegister'` ([lines 438--455][u59d]) states the invariant that a register holding a sub-word value holds it zero-extended between operations.

**Reproducer.** Under a LoongArch target description:

```
g (bits16 a, bits16 b) {
  if (a < %mulmayoflo(a, b) + 40000::bits16) {
    return (1);
  }
  return (0);
}
```

```
ghc -S -O -dcmm-lint mm16.cmm
```

```
	bstrpick.d $a0, $s3, 15 , 0
	bstrpick.d $a0, $a0, 15, 0
	ext.w.h $a0, $a0
	ext.w.h $s4, $s4
	slli.w $a0, $a0, 0
	slli.w $s4, $s4, 0
	mul.d $a1, $a0, $s4
...
	bltu $a0, $a1, .Lc3
```

At `-O0` the same zero extension and sign extensions come on `$a1`, the local that holds `a`, before `bltu $a1, $a0, .Lc3`, and with `bits8` arguments and `200::bits8` they come with `bstrpick.d $a0, $a0, 7, 0` and `ext.w.b $a0, $a0`. Read from the instructions, `$a0` holds `a` sign-extended, which for `a` from 32768 up is above `$a1`, the zero-extended sum, so the branch is not taken and `g` returns 0. The overwritten `R2`, from this procedure:

```
g (bits16 a, bits16 b) {
  if (%mulmayoflo(a, b) != 0::bits16) {
    return (0);
  }
  return (R2);
}
```

```
ghc -S -O -dcmm-lint mmr2.cmm
```

```
	ext.w.h $s3, $s3
	ext.w.h $s4, $s4
	slli.w $s3, $s3, 0
	slli.w $s4, $s4, 0
	mul.d $a0, $s3, $s4
...
	bnez $a0, .Lc3
.Lc5:
	move $s3, $s4
```

At `-O0` the extensions are applied to copies of `R1` and `R2` and `move $s3, $s4` returns `R2` unchanged.

**What goes wrong.** For `a < %mulmayoflo(a, b) + 40000`, `ubcond` zero-extends `a`'s register by `bstrpick.d`, the code of the sum then sign-extends the same register by `ext.w.h` and `slli.w` ([lines 1372--1375][u59e]), and `bltu` compares that register, which for `a` from 32768 up holds a value above every zero-extended 16-bit value. At `-O` the argument `b` is `%MO_XX_Conv_W64_W16(R2)`, whose case in `getRegister'` ([line 608][u59f]) returns `R2`'s own register, the bug of section 4.7, so `ext.w.h $s4, $s4` and `slli.w $s4, $s4, 0` replace the 48 bits of `R2` above its low 16 by copies of bit 15. As read in the code, the sign extension is right for the signed product and the fault is its destination: `extract` writes the product's extension into a fresh `tmp2`, where the operands' extensions go into their own registers. #28131 reports the same defect in RISC-V 64's `do_mul_may_oflo` and section 3.1 the same undoing of `ubcond`'s zero extension by `MO_Add`'s and `MO_Mul`'s in-place sign extension, from Haskell, and section 3.8 the converse undoing of `sbcond`'s sign extension, while section 4.1 is a different bug of this function, the panic of its 32-bit equation, which an 8- or 16-bit operation does not reach. A comment on #28131 suggests checking whether LoongArch is affected, for example by running the test that !16999 adds, `MulMayOflo_subword`, but that test returns `%zx64(a)` after the `%mulmayoflo`, which on LoongArch a `bstrpick.d` computes after the extension, so that, read from the instructions, its 8- and 16-bit procedures return the right values there, while its 32-bit procedure stops the compile with section 4.1's panic.

**Affected.** LoongArch 64, since 9.14.1, from Cmm at `-O0` and `-O`, no Haskell program or Cmm file under `rts/` reaching it as read in the code, `IntMulMayOfloOp` in `GHC.StgToCmm.Prim` emitting `MO_S_MulMayOflo` at the word's width alone.

### 4.7. LoongArch 64: the `MO_XX_Conv` case of `getRegister'` returns a global register itself, so a sub-word comparison or operation that extends its operand in place, as `ubcond` does, overwrites the global's upper bits

**What happens.** On LoongArch, `if (a < b)` in Cmm, on `bits16` arguments, compiles at `-O` to a `bstrpick.d` that zero-extends `R2`, the register of `b`, in `R2` itself, so that, read from the instructions, a procedure returning `R2` when `a < b` is false returns 0 for `R2` 65536, which at `-O0` it returns as 65536. At `-O` the same comes with `bits8` and `bits32` arguments, with a signed comparison by `ext.w.h`, `ext.w.b` or `slli.w`, with `b == 0` alone and with each 16-bit arithmetic, bitwise, shift and comparison operation tried on the arguments, each of which, read from the instructions, gives a wrong value for `R2` 65537 at 16 bits, 257 at 8 and 4294967297 at 32. This was shown in assembly under a LoongArch target description, from Cmm at `-O`, the output accepted by `loongarch64-linux-gnu-as`, and nothing was run on LoongArch.

**Where.** The `MO_XX_Conv` case of `getRegister'` in `GHC.CmmToAsm.LA64.CodeGen` ([line 608][u61a]) returns the `Register` of its argument, for a global register ([lines 540--543][u61b]) a `Fixed` register that is the global's own, and `getSomeReg` ([lines 345--353][u61c]) returns a `Fixed` register as the operand's register. `copyIn` in `GHC.Cmm.Graph` ([lines 316--330][u61d]) assigns each sub-word argument passed in a global register to a local as an `MO_XX_Conv` of that register, and at `-O` the optimised Cmm has the `MO_XX_Conv` in place of the local in the comparison. `genCondJump`'s `ubcond` ([lines 1562--1575][u61e]) zero-extends each operand in its own register by `truncateReg`, as its `sbcond` ([lines 1577--1590][u61f]) and its `== 0` and `/= 0` cases ([lines 1540--1558][u61g]) sign-extend theirs by `signExtend` and, as read in the code, the 8- and 16-bit cases of `getRegister'` for arithmetic, bitwise operations, shifts and comparisons extend theirs.

**Reproducer.** Under a LoongArch target description:

```
g (bits16 a, bits16 b) {
  if (a < b) {
    return (0);
  }
  return (R2);
}
```

```
ghc -S -O -dcmm-lint ltur2.cmm
```

```
	bstrpick.d $s3, $s3, 15, 0
	bstrpick.d $s4, $s4, 15, 0
	bltu $s3, $s4, .Lc3
.Lc5:
	move $s3, $s4
```

Read from the instructions, `$s3` and `$s4` being `R1` and `R2`, `bstrpick.d $s4, $s4, 15, 0` leaves in `R2` its low 16 bits alone and `move $s3, $s4` returns them, so for `R2` 65536 `g` returns 0. At `-O0` the arguments are copied first, by `bstrpick.d $a0, $s4, 15 , 0` and `bstrpick.d $a1, $s3, 15 , 0`, the extensions are applied to the copies and `g` returns 65536. With `bits8` or `bits32` arguments the lines are the same but for the field of `bstrpick.d`, and with `%lt(a, b)` in place of `a < b` they are `ext.w.h $s3, $s3` and `ext.w.h $s4, $s4` before a `blt`, with `ext.w.b` or `slli.w` at 8 or 32 bits. With `if (b == 0::bits16)` alone `ext.w.h $s4, $s4` comes before `beqz $s4, .Lc3`. In `if (E == 7::bits16) { return (0); } return (R2);`, with `E` being `a + b`, `a * b`, `%quot(a, b)`, `%divu(a, b)`, `%modu(a, b)`, `b & a`, `b | a`, `b ^ a`, `~b`, `-b`, `b + 5::bits16`, `%shl(b, 3)`, `%shra(b, 3)` or `%shrl(b, 3)`, a `bstrpick.d $s4, $s4, 15, 0` or an `ext.w.h $s4, $s4` comes before the operation, and so it does in `return (E + R2);` with `E` a 16-bit comparison such as `%eq(a, b)` or `%ltu(a, b)`. Read from the instructions, each of these 16-bit procedures returns a wrong value at `-O` for `R2` 65537 and the right one at `-O0`. From Haskell, at `-O` a `Word16#` argument in `R2` compared by `ltWord16#` and not used again is zero-extended by `bstrpick.d $s4, $s4, 15, 0` in `R2` too, and `R2` is not used after it.

**What goes wrong.** For `a < b` at `-O` the operands are `%MO_XX_Conv_W64_W16(R1)` and `%MO_XX_Conv_W64_W16(R2)`, whose registers are those of `R1` and `R2`, so `ubcond`'s `truncateReg` of each ([line 1568][u61h], [line 1570][u61i]) writes the zero-extended argument into the global, and `move $s3, $s4` returns the low 16 bits of `R2` alone. As read in the code, the extension is right for the comparison and the fault is its destination: `MO_UU_Conv` ([line 601][u61j]) zero-extends into a fresh `dst`, and 2e39a340868 (!15243) kept the source register of `genClz` and `genCtz` unwritten by computing into the destination register and a fresh `tmp`. Sections 3.8 and 4.6 show an overwritten `R2` of this cause beside bugs of their own, in which one in-place extension of an operand undoes another. On RISC-V 64, as read in the code, a narrowing `MO_XX_Conv` computes into a fresh register ([lines 787--796][u61k]), so that the register extended there under an `MO_XX_Conv` of a global register is a fresh one. At `-O0` the arguments are first assigned to locals, `_c2::I16 = %MO_XX_Conv_W64_W16(R2)` being the copy `bstrpick.d $a0, $s4, 15 , 0`, and the extensions write those copies.

**Affected.** LoongArch 64, since 9.14.1, from Cmm at `-O` at 8, 16 and 32 bits, no Haskell program or Cmm file under `rts/` reaching a wrong value as read in the code, a global register coming under `MO_XX_Conv` only as a sub-word argument or result, whose upper bits the convention of Note [Width of parameters] in `GHC.Cmm.Graph` ([lines 437--460][u61l]) ignores.

## 5. No observable effect

### 5.1. RISC-V 64: `makeFarBranches` keeps a conditional branch up to twice a B-type branch's reach, and counts a 64-bit `li` as two instructions

**What happens.** On RISC-V 64, a conditional branch can be left by the NCG past the 4 KiB reach of a B-type branch, and such a module assembles as meant only because both GNU as 2.42 and clang-18 lengthen a branch beyond its reach, without a message, to the inverted branch over a `j`. No wrong code and no error was seen, and an assembler that did not relax the branch would reject it. This was shown from Haskell at `-O0` and `-O`, under a RISC-V 64 target description.

**Where.** `makeFarBranches` in `GHC.CmmToAsm.RV64.CodeGen` ([lines 2016--2154][u22a]) keeps a `BCOND` where `abs (dest_pos - src_pos) < max_jump_dist` holds in `block_in_range` ([lines 2083--2091][u22b]), with `max_jump_dist = 2 ^ (11 :: Int) - 1` ([line 2034][u22c]), but first returns every block untouched, by the guard `if func_size < max_jump_dist then pure basic_blocks` ([line 2025][u22g]), where the whole procedure counts under `max_jump_dist`. Positions are counted by `instr_size` ([lines 2107--2154][u22d]), which gives a `MOV` 2 ([line 2134][u22e]), while `GHC.CmmToAsm.RV64.Ppr` prints a `MOV` of a 64-bit immediate as an `li` ([lines 521--550][u22f]).

**Reproducer.** Under a RISC-V 64 target description. This script writes a six-line module, `f x s = case x of 0# ->` over N nested `writeIntOffAddr# nullAddr# 0#` of a literal:

```
import sys
# usage: genp.py N LIT : f x s = case x of 0# -> N nested writeIntOffAddr# nullAddr# 0# of the literal LIT
n = int(sys.argv[1]); lit = sys.argv[2]
print("{-# LANGUAGE MagicHash #-}\nmodule F where\nimport GHC.Exts\n")
print("f x s = case x of\n  0# -> " + "writeIntOffAddr# nullAddr# 0# %s# (" % lit * n + "s" + ")" * n)
```

```
python3 genp.py 114 88888888888888888 > E114.hs
ghc -S -O0 -o E114.s E114.hs
riscv64-linux-gnu-as -mno-relax -o E114-gas.o E114.s; riscv64-linux-gnu-objdump -d E114-gas.o
```

The output has `bne zero, t0, .LcA0` over 114 `li` and 114 `sd`. GNU as with `-mno-relax` exits 0, and its object has:

```
      1c:	00500463          	beq	zero,t0,24 <F_f_info+0xc>
      20:	0140106f          	j	1034 <.LcA0>
```

With 113 stores the branch stays in range, and at `-O` the same module shows the bug too, with `j 10b8`. No literal under 17 digits expands to more than 6 instructions, and a 14-digit one needs 146 stores, a longer program. On a Cmm procedure of 256 stores of 64-bit literals, every assembler tried relaxes the branch: llvm-mc-18 with and without `+relax`, and GNU as with `-mno-relax` and for rv64gc. On `E114.hs` clang-18 lengthens nothing: it expands the `li` of 88888888888888888 to seven instructions where GNU as emits eight, and the branch stays in reach. With 200 stores clang-18 lengthens it to a `beq` over a `j`, with and without `-mno-relax`.

**What goes wrong.** A B-type branch reaches 1023 instructions forward, a 12-bit signed offset in 2-byte units, and `max_jump_dist` is twice that. Besides, `instr_size` counts a `MOV` as 2 where the assembler expands an `li` of a 64-bit immediate to up to eight instructions. In the reproducer, by `instr_size`, the whole procedure counts about 380, under 1023 as well as 2047, so the guard returns the blocks untouched and `block_in_range`'s check never runs. GNU as's object shows the branch relaxed to `beq zero,t0,24` over `j 1034 <.LcA0>`, its target past a B-type branch's reach.

**Affected.** The RISC-V 64 NCG, since 9.12.1, the consequence latent with GNU as 2.42 and clang-18, which both relax the branch, shown from Haskell at `-O0` and `-O`.

What keeps the bug harmless is that GNU as and clang-18 silently relax the branch, not the NCG, whose `makeFarBranches` exists so that the NCG need not rely on the assembler and here miscounts twice over, and on LoongArch its counterpart leaves a branch that clang-18 rejects (section 3.2).

### 5.2. Under `-dasm-lint`, the graph allocator's `regAlloc_spin` never validates the graph of a spilling round

**What happens.** Nothing changes in the generated code: under `-dasm-lint` with `-fregs-graph` or `-fregs-iterative`, the coloured graph of a round that spills is bound to a call of `validateGraph` that nothing ever evaluates, so the lint checks less than it appears to. This was shown in the real pipeline on x86-64, each spilling round's `raGraph` being still unevaluated after `cmmNativeGen`, and by a program against the `ghc` package, in which no consumer of a `RegAllocStatsSpill` that the NCG applies forces its `raGraph`. On the input shown, the lint, when forced, finds no fault.

**Where.** The spill branch of `regAlloc_spin` in `GHC.CmmToAsm.Reg.Graph` ([lines 256--299][u24a]) binds `graph_colored_lint` to `Color.validateGraph` under `ncgAsmLinting` ([lines 258--263][u24b]) and stores it only as the `raGraph` field of a `RegAllocStatsSpill` ([lines 277--285][u24c]). It then calls `seqList statList` ([line 296][u24d]), which evaluates the list's elements to weak head normal form only.

**Reproducer.** `spill40.cmm`, a Cmm procedure of 40 loads, all live until their sum, is written by this script, saved as `gen_spill40.py`:

```
# gen_spill40.py: f loads 40 words into x0 to x39, then sums them
n = 40
print("f (bits64 p)\n{\n  bits64 " + ", ".join("x%d" % i for i in range(n)) + ";")
for i in range(n): print("  x%d = bits64[p + %d];" % (i, 8 * i))
print("  bits64 s;\n  s = 0;")
for i in range(n): print("  s = s + x%d;" % i)
print("  return (s);\n}")
```

`Force.hs`, of 169 lines, is built on the harness of master's `testsuite/tests/regalloc/regalloc_unit_tests.hs` and uses `ghc-heap`: in its `heap` mode it runs `cmmNativeGen` for x86-64 under `-fregs-graph -ddump-asm-stats -dasm-lint` on a Cmm file and prints the closure type of each stat's graph fields.

<details><summary>Force.hs</summary>

```haskell
{-# LANGUAGE ScopedTypeVariables #-}
module Main where

-- Register Allocator Unit Tests
-- ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
--
-- This file contains fine-grained tests of the register allocator
-- ("regalloc"), which maps variables onto real machine registers.
-- These tests require inspection and manipulation
-- of the register allocator's intermediate data structures.
--
-- The tests are enumerated in the "runTests" function--each returns a Bool
-- and runTests simply checks that none returned False.
-- (currently the only test is testGraphNoSpills--see its comments for
-- details)
--
-- If the tests pass it will print "All tests passed", otherwise it will
-- print which ones failed.
--
-- Also note: "on x86" means "as if we were compiling for x86"--this test
-- doesn't actually have to run on any particular architecture.

import qualified GHC.CmmToAsm.Reg.Graph.Stats as Color
import GHC.Data.Graph.Ops (validateGraph)
import GHC.Exts.Heap (getClosureData, info, tipe)
import GHC.Data.Graph.Base (graphMap)
import qualified GHC.CmmToAsm.Reg.Linear.Base as Linear
import qualified GHC.CmmToAsm.X86.Instr as X86.Instr
import qualified GHC.CmmToAsm.X86 as X86
import GHC.Driver.Config.Cmm.Parser
import GHC.Driver.Config.CmmToAsm
import GHC.Driver.Config.Cmm
import GHC.Driver.Main
import GHC.Driver.Env
import GHC.StgToCmm.CgUtils
import GHC.CmmToAsm
import GHC.CmmToAsm.Config
import GHC.Cmm.Info.Build
import GHC.Cmm.Pipeline
import GHC.Cmm.Parser
import GHC.Cmm.Info
import GHC.Cmm
import GHC.Parser.Errors.Ppr
import GHC.Unit.Module
import GHC.Cmm.DebugBlock
import GHC
import GHC.Driver.Monad
import GHC.Driver.Config.Diagnostic
import GHC.Types.Unique.FM
import GHC.Types.Unique.Supply
import GHC.Types.Unique.DSM
import GHC.Driver.Session
import GHC.Driver.Errors
import GHC.Utils.Error
import GHC.Utils.Logger
import GHC.Utils.Outputable
import GHC.Utils.Panic
import GHC.Types.Basic
import GHC.Unit.Home
import GHC.Unit.Finder
import GHC.Unit.Env
import GHC.Unit.Home.ModInfo
import GHC.Driver.Config.Finder

import GHC.Data.Stream as Stream (collect, yield)

import Data.Typeable
import Data.Maybe
import Control.Monad
import Control.Applicative
import Control.Exception (Exception, throwIO)
import System.Environment
import System.IO

main :: IO ()
main = do
    [libdir, mode, path] <- getArgs
    runGhc (Just libdir) $ do
        dflags0 <- flip gopt_set Opt_RegsGraph <$> getDynFlags
        let dflags1 = gopt_set (dopt_set dflags0 Opt_D_dump_asm_stats) Opt_DoAsmLinting
        _ <- setSessionDynFlags dflags1
        dflags <- getDynFlags
        logger <- getLogger
        home_unit <- hsc_home_unit <$> getSession
        reifyGhc $ \_ -> do
            us <- mkSplitUniqSupply StgTag
            res <- compileCmmForRegAllocStats logger home_unit dflags path X86.ncgX86 us
            let stats = concat (mapMaybe fst res)
                spills = [ s | s@Color.RegAllocStatsSpill{} <- stats ]
            putStrLn ("stats " ++ show (length stats) ++ ", spill rounds " ++ show (length spills))
            when (mode == "heap") $ forM_ stats $ \st -> case st of
              -- binding the fields by a pattern forces the record, not them
              Color.RegAllocStatsStart{Color.raGraph = g} -> do
                c <- getClosureData g
                putStrLn ("Start   raGraph: " ++ show (tipe (info c)))
              Color.RegAllocStatsSpill{Color.raGraph = g} -> do
                c <- getClosureData g
                putStrLn ("Spill   raGraph: " ++ show (tipe (info c)))
              Color.RegAllocStatsColored{Color.raGraph = g, Color.raGraphColored = gc} -> do
                c <- getClosureData g
                cc <- getClosureData gc
                putStrLn ("Colored raGraph: " ++ show (tipe (info c)) ++ ", raGraphColored: " ++ show (tipe (info cc)))
            when (mode /= "heap") $ forM_ spills $ \s -> do
              -- mode "lint": force the raGraph the NCG stored, which is
              -- validateGraph False graph_colored under -dasm-lint;
              -- mode "colored": validate it as if fully coloured (control)
              let g = case mode of
                        "lint" -> Color.raGraph s
                        _      -> validateGraph (text "control") True (Color.raGraph s)
              g `seq` putStrLn ("forced raGraph of a spill round: " ++ show (sizeUFM (graphMap g)) ++ " nodes")
            putStrLn "done"

compileCmmForRegAllocStats
  :: Logger
  -> HomeUnit
  -> DynFlags
  -> FilePath
  -> (NCGConfig ->
        NcgImpl (Alignment, RawCmmStatics) X86.Instr.Instr X86.Instr.JumpDest)
  -> UniqSupply
  -> IO [( Maybe [Color.RegAllocStats (Alignment, RawCmmStatics) X86.Instr.Instr]
        , Maybe [Linear.RegAllocStats])]
compileCmmForRegAllocStats logger home_unit dflags cmmFile ncgImplF us = do
    let ncgImpl = ncgImplF (initNCGConfig dflags thisMod)
    let cmm_config = initCmmConfig dflags

    -- parse the cmm file and output any warnings or errors
    let fake_mod = mkHomeModule home_unit (mkModuleName "fake")
        cmmpConfig = initCmmParserConfig dflags
    (warnings, errors, dparsedCmm) <- parseCmmFile cmmpConfig fake_mod home_unit cmmFile

    let parsedCmm = removeDeterm (fst (fromJust dparsedCmm))

    -- print parser errors or warnings
    let !diag_opts = initDiagOpts dflags
        !print_config = initPsMessageOpts dflags
    mapM_ (printMessages logger print_config diag_opts) [warnings, errors]

    let initTopSRT = emptySRT thisMod
        dus = initDUniqSupply 'u' 0
    (dusb, cmmGroup) <- fmap (\((_, cmm), dusb) -> (dusb, cmm)) $ cmmPipeline logger cmm_config initTopSRT parsedCmm dus

    let profile = targetProfile dflags
    rawCmms <- cmmToRawCmm logger profile (Stream.yield cmmGroup)

    (collectedCmms, dusb2) <- runUDSMT dusb $ mconcat <$> Stream.collect rawCmms

    -- compile and discard the generated code, returning regalloc stats
    mapM (\ (count, thisCmm) ->
        cmmNativeGen logger ncgImpl
            dusb2 dwarfFileIds dbgMap thisCmm count >>=
                (\(_, _, _, _, colorStats, linearStats, _, _) ->
                -- scrub unneeded output from cmmNativeGen
                return (colorStats, linearStats)))
                $ zip [0.. (length collectedCmms)] collectedCmms

    where
          [usa, usb, usc, usd] = take 4 . listSplitUniqSupply $ us
          -- don't need debugging information
          dwarfFileIds = emptyUFM
          dbgMap = debugToMap []
          thisMod = mkModule
                        (stringToUnit . show . uniqFromSupply $ usc)
                        (mkModuleName . show . uniqFromSupply $ usd)


-- | The register allocator should be able to see that each variable only
-- has a dependency on the one before it and that therefore only 1 variable
-- is live after each computation, no spilling needed.
```

</details>

```
python3 gen_spill40.py > spill40.cmm
ghc -package ghc -package ghc-heap -O0 Force.hs -o Force
./Force $(ghc --print-libdir) heap spill40.cmm
```

It exits 0 with:

```
stats 4, spill rounds 2
Start   raGraph: CONSTR
Spill   raGraph: THUNK_2_0
Spill   raGraph: THUNK_2_0
Colored raGraph: CONSTR, raGraphColored: BLACKHOLE
done
```

Run with `lint` in place of `heap`, `Force` forces each spill round's `raGraph`, so that the skipped `validateGraph` runs and passes on both spill graphs, of 42 and 72 nodes. With `colored` in place of `heap`, its control, `validateGraph True` on the same graph, panics with "Supposedly colored graph has uncolored nodes."

This program shows what the NCG's dumps do with such a stat:

```haskell
-- Does anything the NCG does with a RegAllocStatsSpill force its raGraph?
import GHC.CmmToAsm.Reg.Graph.Stats
import GHC.CmmToAsm.Reg.Graph.Spill (SpillStats (..))
import qualified GHC.Data.Graph.Color as Color
import GHC.Types.Unique.FM (emptyUFM)
import GHC.Utils.Outputable
import GHC.Utils.Misc (seqList)
import GHC.Platform (genericPlatform)

main :: IO ()
main = do
  let stat :: RegAllocStats SDoc SDoc
      stat = RegAllocStatsSpill
        { raCode = [], raGraph = error "raGraph FORCED"
        , raCoalesced = emptyUFM, raSpillStats = SpillStats emptyUFM
        , raSpilled = [], raPlatform = genericPlatform }
      statList = [stat]
  seqList statList (putStrLn "seqList: ok")
  -- -ddump-asm-regalloc-stages prints ppr of each stage
  putStrLn (showSDocUnsafe (ppr stat))
  -- -ddump-asm-stats prints pprStats over all stages
  putStrLn (showSDocUnsafe (pprStats statList Color.initGraph))
  putStrLn "never forced"
```

```
ghc -package ghc -O0 LD.hs -o LD; ./LD
```

GHC warns that the field `raSpillCosts` is not initialised, and the run exits 0, its output starting with `seqList: ok` and `#  Spill` and ending with `never forced`. A control that passes a `RegAllocStatsStart` with the same `raGraph` to `pprStats` exits 1 with `raGraph FORCED`.

**What goes wrong.** The record's `raGraph` field is lazy, and `seqList` evaluates the record and not its fields. Every selection of `raGraph`, in `GHC.CmmToAsm.Reg.Graph.Stats` and in `GHC.CmmToAsm`, matches `RegAllocStatsStart`, so `validateGraph` never runs for a spilling round. #28127 states this as a false comment that a spilling round's graph is validated.

**Affected.** `-dasm-lint` with `-fregs-graph` or `-fregs-iterative` on every NCG target but wasm32, in every release the repository tags from 7.2.1 on, shown on x86-64, the other targets as read in the code.

A lint that silently does not run is worse than none, since whoever debugs the graph allocator with `-dasm-lint` trusts it to have validated every round, and its silence rests on no spilling round's going wrong, not on a check.

### 5.3. `pprSpillCostRecord` binds a spill-cost record's counts of writes and reads under each other's names

**What happens.** Nothing observable follows: the function prints the record's fields in the record's order under no labels, and its ratio uses their sum, so its output is the same as with the right names. Nothing in GHC calls the function.

**Where.** The comments of `type SpillCostRecord` in `GHC.CmmToAsm.Reg.Graph.SpillCost` ([lines 43--47][u26a]) give its second field as the number of writes and its third as the number of reads, as `incDefs` and `incUses` ([lines 149--150][u26b]) fill them. `pprSpillCostRecord` ([lines 296--311][u26c]) binds the record as `(reg, uses, defs, life)`.

**Reproducer.** None; the bug changes no output, so no program can show it.

**What goes wrong.** `incDefs` puts the count of writes in the second field and `incUses` the count of reads in the third. `pprSpillCostRecord` names the second `uses` and the third `defs`, then prints `uses`, `defs` and `life` in that order and `(uses + defs)` over the node's degree. The names are swapped, and the output is not.

**Affected.** No target and no flag, the function having no caller, in every release the repository tags from 7.2.1 on.

The absence of an effect rests only on the function's having no caller and printing no labels, and the swapped names mislead whoever next uses them, for example to label the output.

### 5.4. i386 and x86-64: a cyclic fixup of the linear allocator spills a value at 8 bytes and reloads its slot at 16, in `handleComponent`

**What happens.** With the linear allocator, a cyclic fixup block can store a `Double#` at 8 bytes and reload the slot at 16, so the load reads 8 bytes past the store. This was shown on x86-64 at `-O`, `-O2` and `-O -mavx2` and on i386 at `-O` and `-O2` in the assembly, and no wrong result was shown.

**Where.** The cyclic case of `handleComponent` in `GHC.CmmToAsm.Reg.Linear.JoinToTargets` ([lines 341--357][u31a]) spills the source by `spillR` at the source's format `scls` and reloads it by `loadR` at the destination's format `dcls`. `spillR` in `GHC.CmmToAsm.Reg.Linear.State` ([lines 115--123][u31b]) gets its slot by calling `getStackSlotFor` at the source's format.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples, UnliftedFFITypes #-}
module U31min where
import GHC.Exts
foreign import ccall unsafe "fabs" c_fabs :: Double# -> Double#
f :: Int# -> Double# -> Double#
f b x =
  let y = c_fabs x
      j r = r +## x
  in case b of
       0# -> case unpackDoubleX2# (broadcastDoubleX2# x) of
               (# u, _ #) -> j u
       _  -> j (y +## x)
```

```
ghc -S -O -fforce-recomp -o U31min.s U31min.hs
```

```
.Ln2:
	movsd %xmm1,64(%rsp)
	movsd %xmm0,%xmm1
	movupd 64(%rsp),%xmm0
```

The `movupd` is a 16-byte load from the slot just written at 8 bytes. The same lines come at `-O2`, at `-O -mavx2` the load is `vmovupd 64(%rsp),%xmm0`, and at `-O0` there is no such fixup. Under an i386 target description, with `NoImplicitPrelude` and `GHC.Prim` in place of `GHC.Exts`, the fixup has the same three instructions on `%esp` at `-O` and `-O2`. No wrong result follows, as read in the code: the 16 bytes land in `x`'s register only because `vector_float_broadcast_sse` widens it in place, by `shufpd $0,%xmm0,%xmm0`, and after the join only scalar instructions read it.

**What goes wrong.** On one path the broadcast of `x` writes `x`'s own register at the vector format, so the join's assignment records `x` at 16 bytes, while on the other path `x` is spilled at 8. The cyclic case spills the source at its own format into a slot chosen for that format and reloads at the destination's. With the source's format 8 bytes and the destination's 16, the load reads past the store.

**Affected.** The linear allocator with vector formats on i386 and x86-64, since 9.12.1, shown on x86-64 at `-O`, `-O2` and `-O -mavx2` and on i386 at `-O` and `-O2`.

The absence of a wrong result rests on two accidents, `vector_float_broadcast_sse` widening the register in place and only scalar code reading the value after the join, and the linear allocator's fixup code does give a wrong result at run time through another bug (#28215).

### 5.5. i386 and x86-64: an acyclic fixup of the linear allocator reloads at 16 bytes a slot written at 8, in `makeMove`

**What happens.** With the linear allocator, an acyclic fixup block can load 16 bytes from a slot that holds a `Double#` written at 8. This was shown on x86-64 at `-O0`, `-O`, `-O2` and `-O -mavx2` and on i386 at `-O0`, `-O` and `-O2` in the assembly, and no program is known in which a lane so loaded feeds a computed value.

**Where.** `makeMove` in `GHC.CmmToAsm.Reg.Linear.JoinToTargets` ([lines 373--398][u32a]) binds the source's format as `_srcFmt` and leaves it unused ([line 381][u32b]). Its case from `InMem` to `InReg` loads at the destination's format `dstFmt` ([lines 387--389][u32c]).

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples, UnliftedFFITypes #-}
module U32min where
import GHC.Exts
foreign import ccall unsafe "fabs" c_fabs :: Double# -> Double#
f :: Int# -> Double# -> Double#
f b x =
  let y = c_fabs x
      j r = r +## x
  in case b of
       0# -> case unpackDoubleX2# (broadcastDoubleX2# x) of
               (# u, _ #) -> j u
       _  -> j y
```

```
ghc -S -O -fforce-recomp -o U32min.s U32min.hs
```

```
.Ln1:
	movsd %xmm0,%xmm1
	movupd 64(%rsp),%xmm0
```

The entry block stores `x`, with `subq $8,%rsp` in force, as `movsd %xmm2,72(%rsp)`, the slot at offset 64 when the delta is 0. The same lines come at `-O2`, at `-O0` the fixup `.Ln1:` loads by `movupd 64(%rsp),%xmm1`, and at `-O -mavx2` by `vmovupd 64(%rsp),%xmm0`. Under an i386 target description, with `NoImplicitPrelude` and `GHC.Prim` in place of `GHC.Exts`, the fixup loads `x`'s slot by `movupd 64(%esp),%xmm0` at `-O` and `-O2` and by `movupd 76(%esp),%xmm0` at `-O0`. No wrong result follows, for the reason section 5.4 gives.

**What goes wrong.** On the path into the fixup, `x` is in memory at 8 bytes, and in the target's assignment, fixed by the broadcast's path, it is in a register at the vector format. `makeMove` loads at `dstFmt` and ignores `_srcFmt`, so it emits a 16-byte load from an 8-byte slot.

**Affected.** The linear allocator with vector formats on i386 and x86-64, since 9.12.1, shown on x86-64 at `-O0`, `-O`, `-O2` and `-O -mavx2` and on i386 at `-O0`, `-O` and `-O2`.

The absence of a wrong result rests on two accidents, `vector_float_broadcast_sse` widening the register in place and only scalar code reading the value after the join, and the linear allocator's fixup code does give a wrong result at run time through another bug (#28215).

### 5.6. Under `-fregs-graph` or `-fregs-iterative`, `slurpReloadCoalesce` starts every block with no known slot contents, its `getSlotMap` intersecting the predecessors' maps with the empty map

**What happens.** Under `-fregs-graph` or `-fregs-iterative`, a reload is never coalesced with a spill in a predecessor block. This was shown from Haskell on x86-64 and AArch64 at `-O`, in the allocator's dump. No instruction it costs was shown: in the programs found, a C call clobbers the spilled register, so the reload stays either way, as read in the code.

**Where.** `slurpReloadCoalesce` in `GHC.CmmToAsm.Reg.Liveness` ([lines 426--531][u33a]), which `buildGraph` in `GHC.CmmToAsm.Reg.Graph` calls, computes the slot map each block starts with by `getSlotMap` in its `slurpBlock` ([lines 461--470][u33b]). `getSlotMap` ([lines 512--515][u33c]) folds the in-edges' maps with `foldr mergeSlotMaps emptyUFM`, and `mergeSlotMaps` ([lines 517--530][u33d]) keeps a key only where both maps hold the same register for it.

**Reproducer.**

```haskell
{-# LANGUAGE MagicHash, UnliftedFFITypes #-}
module G3 where
import GHC.Exts
foreign import ccall unsafe "g" c_g :: Int# -> Int#

f :: Int# -> Int# -> Int#
f a b =
  let v = a *# b
  in case c_g v of
       0# -> v +# b
       _  -> v
```

```
ghc -S -O -fforce-recomp -fregs-graph -ddump-asm-regalloc-stages -ddump-to-file -ddump-file-prefix=G3 -o G3.s G3.hs
```

In the dump's "Code with spills inserted", the spill and the reload are in different blocks, as its lines below show:

```
         cx1:
             ...
             	SPILL %vI_n2,SLOT(0)
             ...
         cxc:
             ...
             	RELOAD SLOT(0),%vI_n3
             ...
         cxd:
```

The dump has no "Registers coalesced." list, so the reload is not coalesced with the spill. In the same program with a second value `w = a +# b` and the arms `v +# w` and `v *# w`, the pairs within block `cx7` are coalesced, `(n8, %vI_n7)` and `(n9, %vI_n7)`, while the reloads in `cx7`'s two successors, of which `cx7` is the only predecessor, are not. `-fregs-iterative` gives the same, and under an AArch64 target description that program coalesces `(n6, %vI_n5)` alone and the program above `(n4, %vI_n3)` alone, the cross-block reloads missing in each.

**What goes wrong.** `mergeSlotMaps` is an intersection, and the fold starts from `emptyUFM`. Intersecting with the empty map yields the empty map, so every block starts with no known slot contents, and a reload in one block is never paired with a spill in a predecessor.

**Affected.** `-fregs-graph` and `-fregs-iterative` on every NCG target but wasm32, in every release the repository tags from 7.2.1 on, shown on x86-64 and AArch64 from Haskell, the other targets as read in the code.

The absence of a cost rests on the C call's clobbering the register in the cases found, and the cross-block half of the coalescing is code that never takes effect though it reads as if it does, so whoever tunes the graph allocator would take it to work.

### 5.7. i386 and x86-64: in compilers built with `DEBUG`, `verifyBasicBlock` accepts a block whose last instruction is not a jump

**What happens.** As read in the code, a block of native code that does not end in a jump passes `verifyBasicBlock`, a check that runs only in a compiler built with `DEBUG`. Such a block would run on into whichever block the layout puts next, which is wrong code, but no instruction selector is known to make one.

**Where.** `verifyBasicBlock` in `GHC.CmmToAsm.X86.CodeGen` ([lines 155--176][u35a]), which `basicBlockCodeGen` calls on each block ([line 200][u35b]), runs its `go` only under `debugIsOn`. `go _ [] = ()` accepts any state at the end of the list, and its other cases reject only a non-jump or a `CALL` after a jump. Its case `NEWBLOCK {} -> go False instr` ([line 164][u35d]) resets the state without testing `atEnd`, so a block that a `NEWBLOCK` closes without a jump passes too, not only the list's last block.

**Reproducer.** None known: as read in the code, no input reaches either case, since every `NEWBLOCK` the instruction selector emits follows a `JXX ALWAYS`, and every path that ends a block ends in a jump (`genBranch`, `genCondBranch'`, `genSwitch`'s `JMP_TBL`, `genJump`).

**What goes wrong.** `go` returns `()` at `[]` whether or not `atEnd` is `True`, and its `NEWBLOCK` case resets the state the same way, so a block whose last instruction is not a jump is accepted, whether it ends the list or a `NEWBLOCK` closes it. As read in the code, `sanityCheckCfg` in `GHC.CmmToAsm.CFG` ([line 226][u35c]) catches a missing jump only where that jump would be the only one to cover an edge of the CFG. A block meant to end in a tail call or a return has no such edge, so a missing final jump there goes unchecked by both.

**Affected.** i386 and x86-64, the only targets with such a check, in compilers built with `DEBUG`, since 8.8.2, as read in the code.

The check exists for the day an instruction selector does make such a block, which would run on into whatever block the layout puts next, wrong code that `sanityCheckCfg` misses too for a block meant to end in a tail call or a return, and only the selectors' present code keeps such a block from arising.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Other targets were compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: i386, AArch64, 32-bit PowerPC Linux, 64-bit PowerPC ELFv1 or ELFv2, RISC-V 64, LoongArch 64, wasm32, x86-64 Darwin or x86-64 Windows (mingw). For i386, 32-bit PowerPC and wasm32, whose word size the x86-64 interface files do not match, a Haskell module under `NoImplicitPrelude` importing at most `GHC.Prim` was compiled with `-frebindable-known-names`, the copy's `GHC/Internal/Prim.hi` replaced by one compiled from `ghc-internal`'s source of `GHC.Internal.Prim` under the target's description. A command shown for another target leaves out `-B<lib>`, which its run carried, and, for a Haskell module for i386, 32-bit PowerPC or wasm32, `-frebindable-known-names`. The compiler's output for another target was assembled, or for i386, RISC-V 64 and LoongArch 64 linked into shared libraries, where a section says so. Some sections also rest on runs of the released compilers they name, for x86-64, and sections 2.8, 2.9 and 2.13 on runs of a compiler built from !16891's code. A block label or a unique in an output, such as `.LcTl`, `cwL` or `L7133701809754870220`, is fixed by the program, the flags and the compiler's code: 9.12.4 and 9.14.1 print others for one program and flags. The assembler messages quoted are those of GNU as 2.42, which the compiler runs through gcc 13.3 on the x86-64 host.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for the other targets, the target descriptions above

[u02a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L236-248
[u02b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L252-265
[u02c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L160-164
[u02d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L34-91
[u12a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG/Weight.hs#L36-77
[u12b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG/Weight.hs#L57-60
[u12c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG/Weight.hs#L68-72
[u12d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Driver/Session.hs#L1850-1853
[u14a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L229-258
[u14b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L360-377
[u14c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L165-176
[u14d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L194
[u15a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L220-229
[u15b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L266-271
[u15c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L225-226
[u16a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L383-413
[u16b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L360-377
[u27a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L150-194
[u27b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L182-187
[u27c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L258
[u27d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/StackMap.hs#L73
[u27e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1192-1194
[u51a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Driver/Session.hs#L1848-1849
[u51b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Driver/Config/CmmToAsm.hs#L22
[u51c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L69-70
[u51d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/Ppr.hs#L30-32
[u51e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L33-35
[u51f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Types/Basic.hs#L173-185
[u51g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L44
[u51h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L55
[u55a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L166-170
[u55b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/BlockId.hs#L45-46
[u55c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L176-182
[u55d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L186-191
[u55e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/CLabel.hs#L1483-1485
[u56a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L193
[u56b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L415-445
[u57a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1061-1062
[u57b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1052-1064
[u57c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1381-1388
[u57d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1387
[u57e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L421-456
[u57f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1056-1069
[u57g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1250-1336
[u58a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1056-1069
[u58b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L957-961
[u58c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1250-1336
[u58d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1081
[u58e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1099
[u58f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1125-1137
[u01a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L106-194
[u01b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/DebugBlock.hs#L201-228
[u01c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Node.hs#L900-907
[u01d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/UniqueRenamer.hs#L256-258
[u03a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L819-838
[u03b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L840-875
[u03c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L188-195
[u03d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L298-305
[u05a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Instr.hs#L1515-1518
[u05b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L819-838
[u05c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L319-368
[u05d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L358-368
[u05e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L302-309
[u06a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L319-368
[u06b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L350-356
[u06c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L358-368
[u07a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L458-459
[u07b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L471
[u07c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/CgUtils.hs#L148-210
[u07d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L664-732
[u07e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L704-709
[u07f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1098-1233
[u07g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L160-162
[u08a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1098-1233
[u08b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1114-1124
[u08c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1056-1087
[u09a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1098-1233
[u09b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1214-1224
[u09c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1151
[u10a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1214-1224
[u10b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L585-609
[u10c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L386-400
[u10d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L319-368
[u11a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1023-1035
[u11b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L901-970
[u11c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1267-1407
[u11d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1366-1369
[u11e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L510-522
[u11f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L950
[u11g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L1365
[u13a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L175-194
[u13b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Dwarf.hs#L181
[u25a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L303-331
[u25b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L336-361
[u25c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L351-413
[u25d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Data/Graph/Ops.hs#L198-217
[u28a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L4178-4221
[u28b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L4207-4210
[u28c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L4211-4215
[u28d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L549
[u28e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L41-70
[u29a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L151-242
[u29b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L165-172
[u29c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L252-260
[u29d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L274-306
[u29e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L299-300
[u29f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L281-286
[u36a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Opt.hs#L279-290
[u36b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L853-854
[u36c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L470-473
[u36d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1783-1788
[u36e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1802-1813
[u36f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L731-733
[u36g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L4041-4055
[u36h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Utils.hs#L244-246
[u45a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L6255-6334
[u45b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3591-3600
[u45c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L6303-6333
[u45d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L6323
[u45e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L6327
[u45f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3569-3586
[u45g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3658-3659
[u45h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3661-3663
[u46a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L7054-7072
[u46b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3591-3600
[u46c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3569-3586
[u46d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L7067-7070
[u49a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L933-934
[u49b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1381-1388
[u49c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1387
[u49d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L347
[u49e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L976-978
[u64a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Parser.y#L885-890
[u64b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Lint.hs#L99-107
[u64c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/MachOp.hs#L571-577
[u64d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3799-3818
[u64e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3824-3836
[u64f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3984-3991
[u64g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L875-877
[u64h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L4181-4185
[u64i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L5684-5690
[u64j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1455-1456
[u64k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3955-3961
[u64l]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3932-3940
[u65a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L2066-2131
[u65b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L2072-2080
[u65c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L2085-2102
[u65d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L2119-2129
[u65e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L1901-1911
[u65f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L480-482
[u65g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L702-716
[u65h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L722-726
[u65i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L1505-1506
[u65j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L1528-1538
[u17a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L545-559
[u17b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L664
[u17c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1532-1624
[u17d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L444
[u19a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2218-2327
[u19b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2234
[u19c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2254-2269
[u19d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2262-2267
[u19e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2305
[u19f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1532-1624
[u21a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/Instr.hs#L720-751
[u21b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/Instr.hs#L726
[u21c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/Ppr.hs#L730
[u34a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Opt.hs#L279-281
[u34b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Wasm/FromCmm.hs#L971-983
[u34c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Wasm/FromCmm.hs#L272-288
[u37a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1076-1084
[u37b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1413-1421
[u37c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1361-1378
[u37d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3220-3244
[u37e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3126-3147
[u37f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3249-3287
[u37g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L1288-1303
[u38a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L2787-2798
[u38b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L307-317
[u38c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L503-515
[u38d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L487-502
[u38e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L517-812
[u38f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L809-812
[u38g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1515-1516
[u38h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1995-2014
[u38i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L2060-2078
[u44a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3704-3715
[u44b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L859-860
[u44c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3714
[u44d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Info.hs#L455-460
[u60a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1612-1617
[u60b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1577-1590
[u60c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L345-353
[u60d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L697
[u60e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1214
[u60f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L438-455
[u60g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1583
[u60h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L608
[u60i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1585
[u60j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L601
[u62a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1969-1991
[u62b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1978-1988
[u62c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1986-1987
[u62d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L345-353
[u62e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L540-543
[u62f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Instr.hs#L180
[u62g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L1198-1207
[u62h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L998-1009
[u62i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/PrimOps.cmm#L839-868
[u62j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1993-2013
[u62k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1990-1991
[u62l]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L469
[u63a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1993-2013
[u63b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2009-2010
[u63c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Instr.hs#L174
[u63d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Instr.hs#L172-173
[u63e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L558-567
[u63f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L345-348
[u63g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Prim.hs#L975-978
[u63h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/StgToCmm/Ticky.hs#L555
[u63i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Instr.hs#L180
[u63j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Instr.hs#L175-178
[u63k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L2012-2013
[u18a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1327-1338
[u18b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L694-696
[u20a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/CodeGen.hs#L303
[u20b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/CodeGen.hs#L314
[u20c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/CodeGen.hs#L328-399
[u20d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/PPC/CodeGen.hs#L396-399
[u20e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Driver/Config/StgToCmm.hs#L60
[u42a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3465
[u42b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3502-3504
[u42c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3601-3612
[u42d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3611
[u42e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Opt.hs#L282-284
[u43a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3510-3514
[u43b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3512-3513
[u43c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3601-3612
[u43d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3611
[u54a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/Ppr.hs#L32-33
[u54b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/Ppr.hs#L36
[u54c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/Ppr.hs#L47
[u54d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L35-36
[u54e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L39
[u54f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/Ppr.hs#L50
[u54g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/Ppr.hs#L99-106
[u59a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1341-1387
[u59b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L345-353
[u59c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1562-1575
[u59d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L438-455
[u59e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1372-1375
[u59f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L608
[u61a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L608
[u61b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L540-543
[u61c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L345-353
[u61d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Graph.hs#L316-330
[u61e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1562-1575
[u61f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1577-1590
[u61g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1540-1558
[u61h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1568
[u61i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L1570
[u61j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/LA64/CodeGen.hs#L601
[u61k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L787-796
[u61l]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Graph.hs#L437-460
[u22a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2016-2154
[u22b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2083-2091
[u22c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2034
[u22d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2107-2154
[u22e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2134
[u22f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/Ppr.hs#L521-550
[u22g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/RV64/CodeGen.hs#L2025
[u24a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L256-299
[u24b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L258-263
[u24c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L277-285
[u24d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L296
[u26a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L43-47
[u26b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L149-150
[u26c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L296-311
[u31a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L341-357
[u31b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/State.hs#L115-123
[u32a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L373-398
[u32b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L381
[u32c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L387-389
[u33a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L426-531
[u33b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L461-470
[u33c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L512-515
[u33d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L517-530
[u35a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L155-176
[u35b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L200
[u35c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/CFG.hs#L226
[u35d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L164

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
