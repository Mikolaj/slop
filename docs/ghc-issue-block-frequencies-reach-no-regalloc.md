# GHC issue: NCG: block frequencies reach no register allocation decision: `-fcmm-static-pred` runs after allocation, and the graph allocators' spill choice ignores the frequencies `slurpSpillCostInfo` scales its counts by

Filed as GHC [#28260](https://gitlab.haskell.org/ghc/ghc/-/work_items/28260) on 2026-12-04. The body, as drafted for filing in the tracker's bug template under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph. Title as drafted, its length and the labels left to him: **NCG: block frequencies reach no register allocation decision: `-fcmm-static-pred` runs after allocation, and the graph allocators' spill choice ignores the frequencies `slurpSpillCostInfo` scales its counts by**. The body rests on a reading of master 56abdcf4b1's code and history, on runs of a compiler of master's code on an x86-64 host, for x86-64 and, by libdirs whose target descriptions name i386 Linux and AArch64 Linux, for i386 and AArch64, and on runs of the released 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 for x86-64; a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-03, issues and merge requests, all states, for `cmm-static-pred`, "static prediction", `staticPredCfg`, `optimizeCFG`, `spillCost_length`, `chooseSpill`, `slurpSpillCostInfo`, "spill cost", `mkGlobalWeights`, "block frequencies" and "branch weight estimation", and again 2026-12-04 for "static control flow prediction", "spill choice" and "branch frequencies": no report; #18208, closed, and #13051 and #17823, open, are the related items the body names, #28127 lists the documentation, and the open draft !16891, as read in the code at its tip 49d347d753, which the body names, gives the linear allocator block frequencies estimated before allocation, on x86-64 under `-fcmm-static-pred`, and drops the graph allocators' scaling, their spill choice still reading no frequency. The body uses no placeholder. #28127's bullets 15 and 45, MR 16995's description and the first commit of wip/ncg-comment-fixes and wip/ncg-notes (its message's items 15 and 45 and the users' guide entry of `-fcmm-static-pred`) cite it by its number, as `ISSUE 28260` in the commit message.

Compile `Sp.hs` with `ghc -O -S Sp.hs -o on.s -ddump-asm-regalloc -ddump-to-file -dsuppress-timestamps -dumpdir on/` and with `ghc -O -S -fno-cmm-static-pred Sp.hs -o off.s -ddump-asm-regalloc -ddump-to-file -dsuppress-timestamps -dumpdir off/`, then compare the allocations with `cmp on/Sp.dump-asm-regalloc off/Sp.dump-asm-regalloc` and the assembly with `cmp on.s off.s`:

```haskell
module Sp where

sp :: Int -> Int -> Int
sp n a = go 0 0
  where
    b = a + 1; c = a + 2; d = a + 3; e = a + 4
    f = a + 5; g = a + 6; h = a + 7; j = a + 8
    go i s
      | i < n = go (i + 1) (if s > 1000 then s - b*i - c*i - d*i - e*i - f*i - g*i - h*i - j*i else s + i)
      | otherwise = s + b + c + d + e + f + g + h + j
```

The first `cmp` prints nothing: the allocation is the same with `-fcmm-static-pred`, which `-O` implies, and without it, though the users' guide says that register allocation uses the prediction; the second `cmp` prints `on.s off.s differ` and the position of the first difference.

<details>

## Summary

The block frequencies that the native code generator estimates decide no register allocation, on any target. The prediction of `-fcmm-static-pred`, made on i386 and x86-64 alone, is made after allocation, though the users' guide entry of the flag says that register allocation uses it. The graph allocators' spill choice uses only live range lengths, though `slurpSpillCostInfo` scales the counts of uses and definitions it collects by block frequencies. On x86-64, a Haskell loop and a Cmm loop each get the same allocation with and without the flag, under the linear allocator, `-fregs-graph` and `-fregs-iterative`, while the final CFG weights and the block layout differ; under `-fregs-graph` the Haskell loop keeps its counter, accumulator and bound on the stack, and six of the eight values it uses only when `s > 1000` and at its exit in registers.

**Where.** `cmmNativeGen` in `GHC.CmmToAsm` passes `livenessCfg` to the liveness analysis and to the graph allocator ([lines 486--523][d1b]). `livenessCfg` is `Just nativeCfgWeights`, the CFG that instruction selection returns, where `ncgEnableDeadCodeElimination` holds, and `Nothing` elsewhere; `ncgEnableDeadCodeElimination` holds without `-finfo-table-map` ([lines 54--57][d1n] of `GHC.Driver.Config.CmmToAsm`) on the targets for which `backendMaintainsCfg` holds, i386 and x86-64 ([lines 924--928][d1o] of `GHC.CmmToAsm.BlockLayout`). `cmmNativeGen` calls the linear allocator with no CFG ([lines 562--566][d1c]) and runs `optimizeCFG` on `postShortCFG` only after allocation and `shortcutBranches` ([lines 624--630][d1d]). `optimizeCFG` in `GHC.CmmToAsm.CFG` applies `staticPredCfg` under the flag ([lines 746--750][d1g]); the block layout and `invertCondBranches` use the result of `optimizeCFG` ([lines 645--662][d1e]) and no allocation does. The linear allocator's block order is that of `sccBlocks` in `GHC.CmmToAsm.Reg.Liveness`, which takes the CFG only for the set of reachable blocks ([lines 758--779][d1f]). In `GHC.CmmToAsm.Reg.Graph.SpillCost`, `slurpSpillCostInfo` derives block frequencies from `livenessCfg` by `mkGlobalWeights` ([lines 85--102][d1h]) and scales by them the counts of uses and definitions but not the lifetimes ([lines 121--133][d1i]; `blockFreq` at [lines 153--158][d1p]). `chooseSpill` ([lines 161--172][d1j]) spills the register of least `spillCost_length`, which is 1 over the lifetime, or infinity for a lifetime of at most 1 ([lines 247--258][d1k]). `GHC.CmmToAsm.Reg.Graph` passes `chooseSpill` the collected costs ([lines 151--157][d1m]).

**What goes wrong.** 13f6c9d037 (2020, #18208, !3038), which added the flag, says that the patch "moves branch weight estimation ahead of register allocation" so that "the linear allocator is more likely to assign the hotter code paths first". As read in its diff, the commit moved the call of `mkGlobalWeights` from the block layout's `sequenceChain` into the new `staticPredCfg`; `optimizeCFG` ran on `postShortCFG` at its parent and runs there still, and the linear allocator has taken no CFG before or since. The graph allocators get `livenessCfg`, which the prediction never reaches, so their allocation does not depend on the flag either. Their own use of frequencies reaches no decision: as read in the code, no function accesses the scaled counts of uses and definitions but `plusSpillCostRecord`, which adds them, and `pprSpillCostRecord`, which has no caller. As read in the history, no decision ever used them: `chooseSpill` has used `spillCost_length` since 26248badb4 (2007), and the scaling by block frequency dates from 535a88e1f3 (2019, 8.10.1). As read in the code of master, nothing evaluates the scaled counts, `SpillCostRecord` being a tuple of lazy `Int`s, and the debugger run under "Steps to reproduce" shows them unevaluated. A comment on #13051 (2022) says that the CFG's frequencies are "used by the graph based allocator to improve spilling decisions"; #17823, open, asks that loops get registers first, by applying `mkGlobalWeights` before allocation instead of after.

**!16891.** As read in its code at its tip 49d347d753, not shown by a run, the open draft !16891 lets the flag change the linear allocation on x86-64 and removes the scaling that no spill choice uses. There `cmmNativeGen` estimates block frequencies before allocation, from `nativeCfgWeights`, where `backendMaintainsCfg` holds and `-fcmm-static-pred` is on, and the linear allocator takes the estimate for two decisions: the order in which it allocates a procedure's blocks, where the estimate holds all of them, and, in `wideMoveDests`, whether a vreg moved on through other vregs into a real register keeps preferring that register where a vreg moved straight into it is born while the first is live, by comparing how often, by the estimate, each of the two moves into the register runs. There `backendMaintainsCfg` holds on x86-64 alone, and the users' guide entry says that the flag has no effect on other architectures; the prediction that the layout uses is still made after allocation. `slurpSpillCostInfo` takes no CFG and counts each use and definition as 1, while `chooseSpill` still uses `spillCost_length` alone, and the graph allocators' allocation still does not depend on the flag.

**Documentation.** The users' guide entry of `-fcmm-static-pred` ([lines 258--269][d1a]) says "This enables static control flow prediction on the final Cmm code. [...] This information is then used by the register allocation and code layout passes.", and the comment on Chaitin's spill cost function in `GHC.CmmToAsm.Reg.Graph.SpillCost` ([lines 176--181][d1l]) says "There are no loops in our code at the moment, so we can set the freq's to 1." Neither matches the code. #28127 lists both texts, the entry as its bullet 45 and the comment as its bullet 15. Beside the claim on register allocation, the entry omits two limits, whatever this bug's fix: the prediction is made only where `ncgEnableDeadCodeElimination` holds, so only on i386 and x86-64 and not under `-finfo-table-map`. The entry's short description, which begins "Enable static control flow prediction.", names neither limit. At master the prediction is made on the NCG's CFG, not on Cmm; "on the final Cmm code" would be a fair description of one made on the CFG built from the Cmm before instruction selection, as a fix could make it. The layout, unless `-fblock-layout-weightless` is on and `-fblock-layout-cfg` is off, and `invertCondBranches` use the prediction, as the entry's "code layout" says. In the comment, "There are no loops in our code" is false whatever the fix, and "we can set the freq's to 1" is false where `ncgEnableDeadCodeElimination` holds: there `slurpSpillCostInfo` scales uses and definitions by the ceiling of `max 1.0 (10000 * freq)`. What holds is that no frequency changes the spill choice, and that the comment describes Chaitin's function, which `chooseSpill` does not use, `spillCost_chaitin` being commented out.

## Steps to reproduce

`Sp.hs`, a loop whose counter `i`, accumulator `s` and bound `n` are used in every iteration, and whose eight values `b` to `j` are used only when `s > 1000` and at its exit:

```haskell
module Sp where

sp :: Int -> Int -> Int
sp n a = go 0 0
  where
    b = a + 1; c = a + 2; d = a + 3; e = a + 4
    f = a + 5; g = a + 6; h = a + 7; j = a + 8
    go i s
      | i < n = go (i + 1) (if s > 1000 then s - b*i - c*i - d*i - e*i - f*i - g*i - h*i - j*i else s + i)
      | otherwise = s + b + c + d + e + f + g + h + j
```

```
for f in "" -fregs-graph -fregs-iterative; do
  ghc -O -S $f Sp.hs -o on$f.s -ddump-asm-regalloc -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir on$f/
  ghc -O -S $f -fno-cmm-static-pred Sp.hs -o off$f.s -ddump-asm-regalloc -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir off$f/
  cmp on$f/Sp.dump-asm-regalloc off$f/Sp.dump-asm-regalloc && echo "$f: allocation identical"
  cmp -s on$f.s off$f.s || echo "$f: assembly differs"
done
grep 'cN6 -> cNp' on/Sp.dump-cfg-weights off/Sp.dump-cfg-weights
sed -n '/^\.LcNn:/,/jle \.LcNn/p' on-fregs-graph.s
```

```
: allocation identical
: assembly differs
-fregs-graph: allocation identical
-fregs-graph: assembly differs
-fregs-iterative: allocation identical
-fregs-iterative: assembly differs
on/Sp.dump-cfg-weights:	cN6 -> cNp[label="800.00000",weight="800.00000"];
on/Sp.dump-cfg-weights:	cN6 -> cNp[label="3.00000",weight="3.00000"];
off/Sp.dump-cfg-weights:	cN6 -> cNp[label="800.00000",weight="800.00000"];
off/Sp.dump-cfg-weights:	cN6 -> cNp[label="800.00000",weight="800.00000"];
.LcNn:
	movq %rbx,%rax
	movq 120(%rsp),%rbx
	addq %rax,%rbx
	movq %rbx,120(%rsp)
.LtLA:
	movq 112(%rsp),%rax
	incq %rax
	movq %rax,112(%rsp)
.LcN6:
	movq 96(%rsp),%rax
	movq 112(%rsp),%rbx
	cmpq %rax,%rbx
	jge .LcNq
.LcNp:
	movq 120(%rsp),%rax
	cmpq $1000,%rax
	jle .LcNn
```

In the worker `$wsp`, `cN6` is the test `i < n` and `cNp` the test `s > 1000`; of each file's two lines the first is from the native CFG and the second from the final one. The block names are those of the one build of master 56abdcf4b1 that was run; 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 print other names, for which the `grep` and the `sed` print nothing. The assembly differs in where the loop's blocks are placed. Under `-fregs-graph`, with and without the flag, `$wsp` keeps `n`, `i` and `s` on the stack, at `96(%rsp)`, `112(%rsp)` and `120(%rsp)`, and six of `b` to `j` in registers; the linear allocator stores `n` to the stack in every iteration, at `.LnF` or, when `s > 1000`, at the start of `.LcNm`, and loads it back at `.LnE`.

`Sp.cmm`, a loop in Cmm with an unlikely branch and more values live than x86-64 has registers, shows the same; its dumps are named as those of `Sp.hs` are, so it is compiled in a directory of its own:

```
sp (bits64 n, bits64 a)
{
  bits64 i, s, b, c, d, e, f, g, h, j, k, l, m, o, p, q;
  b = a + 1; c = a + 2; d = a + 3; e = a + 4; f = a + 5; g = a + 6;
  h = a + 7; j = a + 8; k = a + 9; l = a + 10; m = a + 11; o = a + 12;
  p = a + 13; q = a + 14;
  i = 0; s = 0;
loop:
  if (i < n) {
    s = s + i * b;
    if (s > 1000) (likely: False) {
      s = s - c * d - e * f - g * h - j * k - l * m - o * p - q;
    }
    i = i + 1;
    goto loop;
  }
  return (s + b + c + d + e + f + g + h + j + k + l + m + o + p + q);
}
```

```
for f in "" -fregs-graph -fregs-iterative; do
  ghc -O -S $f Sp.cmm -o on$f.s -ddump-asm-regalloc -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir on$f/
  ghc -O -S $f -fno-cmm-static-pred Sp.cmm -o off$f.s -ddump-asm-regalloc -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir off$f/
  cmp on$f/Sp.dump-asm-regalloc off$f/Sp.dump-asm-regalloc && echo "$f: allocation identical"
  cmp -s on$f.s off$f.s || echo "$f: assembly differs"
done
grep -E 'CFG Weights|ck -> cn' on/Sp.dump-cfg-weights
grep -E 'CFG Weights|ck -> cn' off/Sp.dump-cfg-weights
```

```
: allocation identical
: assembly differs
-fregs-graph: allocation identical
-fregs-graph: assembly differs
-fregs-iterative: allocation identical
-fregs-iterative: assembly differs
==================== CFG Weights - Native ====================
	ck -> cn[label="300.00000",weight="300.00000"];
==================== CFG Weights - Final ====================
	ck -> cn[label="0.75000",weight="0.75000"];
==================== CFG Weights - Native ====================
	ck -> cn[label="300.00000",weight="300.00000"];
==================== CFG Weights - Final ====================
	ck -> cn[label="300.00000",weight="300.00000"];
```

The assembly differs in where the loop's block `.Lck` is placed, and in the jumps into and out of it. The weights of the native CFG, from which `slurpSpillCostInfo` derives its frequencies with and without `-fcmm-static-pred`, change with `-fblock-layout-weights`. In `Sp.hs` no setting of `-fblock-layout-weights` makes the two edges of the branch `s > 1000` differ in the native CFG on x86-64: the branch carries no `likely` annotation, and `getCfg` ([lines 693--699][d1q]) gives both edges of such a branch the one weight, `condBranchWeight`. In `Sp.cmm` the setting below changes the weight of `ck -> cn`, the edge to the unlikely block, to 5000 and of `ck -> co` to 1 (300 and 900 by default); the allocation is the same as under the default weights, with spills:

```
ghc -O -S -fregs-graph -fblock-layout-weights=likelyCondWeight=1,unlikelyCondWeight=5000 Sp.cmm -o w.s -ddump-asm-regalloc -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir w/
cmp on-fregs-graph/Sp.dump-asm-regalloc w/Sp.dump-asm-regalloc && echo "allocation identical"
sed -n '/Native/,/Final/p' w/Sp.dump-cfg-weights | grep -E 'ck -> c[no]'
grep -c '(%rsp)' w.s
```

```
allocation identical
	ck -> co[label="1.00000",weight="1.00000"];
	ck -> cn[label="5000.00000",weight="5000.00000"];
50
```

In a run of `Sp.cmm` under `-fregs-graph` the scaled counts are not evaluated. `slurpSpillCostInfo` calls `mkGlobalWeights` only to evaluate a block frequency, and `-fno-cmm-static-pred` keeps `optimizeCFG` from calling `staticPredCfg` and so `mkGlobalWeights`; under it the breakpoint on `mkGlobalWeights` is not hit, though the one on `slurpSpillCostInfo` is (`ghc` being the compiler's executable and not a wrapper script, and the symbol names those of the in-place unit of GHC 10.1):

```
gdb -batch -nx -ex 'handle SIGVTALRM nostop noprint pass' -ex 'break ghczm10zi1zminplace_GHCziCmmToAsmziCFG_mkGlobalWeights_info' -ex 'break ghczm10zi1zminplace_GHCziCmmToAsmziRegziGraphziSpillCost_slurpSpillCostInfo_info' -ex 'ignore 1 1000000' -ex 'ignore 2 1000000' -ex run -ex 'info breakpoints' --args ghc -O -S -fregs-graph -fno-cmm-static-pred Sp.cmm
```

`info breakpoints` prints `breakpoint already hit 3 times` for breakpoint 2 and no hit count for breakpoint 1. With `-fcmm-static-pred` in place of `-fno-cmm-static-pred` it prints `breakpoint already hit 1 time` for breakpoint 1 and still 3 times for breakpoint 2. The hit of breakpoint 1 is the call of `staticPredCfg`, the only call of `mkGlobalWeights` in `GHC.CmmToAsm.CFG`: there the call's return address is at the top of the STG stack, and `info symbol *(unsigned long*)$rbp` names a symbol of that module.

With `ghc -O -S -finfo-table-map Sp.cmm`, and with `ghc -O -S Sp.cmm` for AArch64 Linux, the assembly is the same with and without `-fno-cmm-static-pred`, and `-ddump-cfg-weights` prints no "CFG Weights - Final". With `ghc -O -S Sp.cmm` for i386 Linux, as for x86-64, the allocation (`-ddump-asm-regalloc`) is the same and the assembly differs with and without `-fno-cmm-static-pred`, and `-ddump-cfg-weights` prints "CFG Weights - Final", with `ck -> cn` at 0.75 under `-fcmm-static-pred`.

## Expected behavior

Under `-fcmm-static-pred`, where the prediction changes the block frequencies, register allocation depends on them, as the users' guide entry says and 13f6c9d037 intended: here `on/Sp.dump-asm-regalloc` may differ from `off/Sp.dump-asm-regalloc`. Under `-fregs-graph` the spill choice depends on the block frequencies `slurpSpillCostInfo` derives, or `slurpSpillCostInfo` derives none. Otherwise the entry and the comment describe what the code does.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), as a compiler for an x86-64 host.
* **Affected.** Every target, as read in the code; the prediction itself is made only on i386 and x86-64 and not under `-finfo-table-map`, and `slurpSpillCostInfo` scales by frequencies only there. As read in the tags' code, and not run for a release before 9.6.7, the flag has had no effect on allocation since 9.0.1, the flag's first release, and the graph allocators' scaling by block frequencies has had none since 8.10.1. Shown at `-O`, under the linear allocator, `-fregs-graph` and `-fregs-iterative`: from `Sp.hs` on x86-64, by master and by 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1; from `Sp.cmm` on x86-64 and, by `-S` for a libdir naming the target, on i386 and on AArch64, the latter needing no spill for `Sp.cmm`. Allocation changes only the speed and size of the generated code, and what the missing frequencies cost there was not measured.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[d1a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/using-optimisation.rst#L258-269
[d1b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L486-523
[d1c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L562-566
[d1d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L624-630
[d1e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L645-662
[d1f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Liveness.hs#L758-779
[d1g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L746-750
[d1h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L85-102
[d1i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L121-133
[d1j]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L161-172
[d1k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L247-258
[d1l]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L176-181
[d1m]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph.hs#L151-157
[d1n]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Config/CmmToAsm.hs#L54-57
[d1o]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L924-928
[d1p]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Reg/Graph/SpillCost.hs#L153-158
[d1q]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L693-699

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
