# GHC issue: i386 and x86-64: without static prediction, block layout's penalties move a negative-weight edge ahead: `allEdges` divides a call edge's weight by 64, `directEdges` an info-table edge's by 8, a branch edge's by 32/31

Filed as GHC [#28261](https://gitlab.haskell.org/ghc/ghc/-/work_items/28261) on 2026-12-04. The body, as drafted for filing in the tracker's bug template under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph. Title as drafted, its length and the labels left to him: **i386 and x86-64: without static prediction, block layout's penalties move a negative-weight edge ahead: `allEdges` divides a call edge's weight by 64, `directEdges` an info-table edge's by 8, a branch edge's by 32/31**. The body rests on a reading of master 56abdcf4b1's code and history, on runs of a compiler of master's code on an x86-64 host, for x86-64 itself and, for i386, as `-S` output through a libdir naming ArchX86, nothing assembled, on runs for x86-64 of the released 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1, of a compiler built from a copy of master with one line of `allEdges`' `relevantWeight` changed and, on `Tag.hs` and `Cond.cmm`, of one built from a copy of master with two lines of `directEdges`' `relevantWeight` changed, and on runs of copies of `GHC.CmmToAsm.BlockLayout` given, typed by hand from the dump, the final CFG of the `-O1 -fno-cmm-static-pred` compiles of `Lay.hs` and `M3.cmm` on x86-64, which reproduce both orders of each and give the chains `mergeChains` starts from (the compiler prints no chains) and the orders two fixes give; a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-04, issues and merge requests, all states, for `allEdges`, `mergeChains`, `sequenceChain`, `callWeight`, `relevantWeight`, "call edge", "edges across calls", "divided by 64", "Penalize edges", `block-layout-weights`, "negative weight" and "chain merge": no report (#27799, found by `relevantWeight`, concerns the 1/32 that block layout takes off an edge leaving a conditional branch); #28222, which collects other NCG bugs, has no section on either defect. For the `directEdges` defect, the same day, the same way, for `directEdges`, `0.96875`, `buildChains`, `infoTablePenalty`, "info table penalty", `combineNeighbourhood` and "w/8": no report (#27799, found by `0.96875` and `buildChains`, concerns the price of that 1/32 on a positive weight in one loop shape, not its sign; MR 16996 and #28127 do not state it). The body uses no placeholder. Nothing in #28127, MR 16995's description or the first commit of wip/ncg-comment-fixes and wip/ncg-notes cites it: both Notes keep master's text there.

With a GHC built from master 56abdcf4b1 on x86-64, compile `Lay.hs` twice without static prediction, with `unlikelyCondWeight`, the weight of unlikely edges (300 by default), set to -4 and then to -6, and list the blocks of `x`'s code in order with `for s in -4 -6; do ghc -O1 -fno-cmm-static-pred -fblock-layout-weights=unlikelyCondWeight=$s -S Lay.hs -o Lay$s.s; echo "$s:" $(sed -n '/^Lay_x_info:/,/size Lay_x_info/p' Lay$s.s | grep -oE '^\.L[A-Za-z0-9_]+:'); done`:

```haskell
module Lay where

g = id
{-# NOINLINE g #-}

x = Just $! g 1
```

The `-6` list puts `.LcBB:`, the block `x` branches to when its stack check fails, last, where the `-4` list puts it after `.LcBt:`, because at `-6` `allEdges` sorts the call edge `cBt -> cBv`, of weight -310, before the unlikely edge `cBx -> cBB`, of weight -6, which weighs more: it divides the call edge's negated weight, 310, by 64, to 4.84375, below the unlikely edge's 6.

<details>

## Summary

The chain-based block layout merges chains along edges sorted ascending by a key, the negated weight, and divides the key of a call edge, the edge from a block ending in a `CmmCall` to its continuation, by 64, under the comment "Penalize edges across calls". Without static prediction, under `-fno-cmm-static-pred` or at `-O0 -fblock-layout-cfg`, a call edge's weight is negative: -310 with the default weights, -300 where it is a back edge, such as the edge back from a heap check's call. The division turns the key 310 into 4.84375, so that the call edge sorts before every edge weighing between -310 and -4.84375, as its undivided key would not. On x86-64, in a Haskell module and in a Cmm procedure, with weights set by `-fblock-layout-weights`, changing the unlikely edges' weight from -4 to -6, so that their key passes from below a call edge's divided key to above it, changes the order of the blocks; with the call edge's key undivided, both compiles place the blocks in one order (Steps to reproduce). The two outputs of each have the same number of jump instructions.

**Where.** `sequenceChain` in `GHC.CmmToAsm.BlockLayout` builds and combines chains from `directEdges` ([lines 666--693][d2c]), which leaves out the edges of a `CmmCall`. `sequenceChain` merges the chains along `allEdges` ([lines 720--740][d2d]): the edges that building and combining did not use, call edges among them, sorted ascending by `relevantWeight`, which is `negate (edgeWeight edgeInfo)`, divided by 64 for a call edge. `mergeChains` ([lines 487--520][d2e]) takes the edges in that order and, unless one chain holds both ends of an edge, concatenates the chain of its source in front of the chain of its target. `getCfg` in `GHC.CmmToAsm.CFG` gives a call edge `callWeight` ([line 718][d2m]), -10 by default ([lines 24--34][d2g] of `GHC.CmmToAsm.CFG.Weight`). `optHsPatterns`' `penalizeInfoTables` ([lines 784--792][d2f]) subtracts `infoTablePenalty`, 300, from every edge into a block with an info table, which a call's continuation has, after `increaseBackEdgeWeight` ([lines 772--781][d2o]) has set the non-positive weight of a back edge to 0. `optimizeCFG` ([lines 746--750][d2k]) then applies `staticPredCfg` only under `-fcmm-static-pred`.

**When.** Under `-fcmm-static-pred`, the default at `-O1` and `-O2`, the weights the layout uses are estimated frequencies: none is negative, as read in the code and as found in the final CFGs of the `.hs` files directly in `testsuite/tests/codeGen/should_run` that compile alone, compiled with `-O1`. Dividing a call edge's key, there a number not above 0, by 64 moves it towards 0 and later in the sort, as the comment means. Without static prediction and with the default weights, as read in the code, `getCfg` and `optHsPatterns` give no non-call edge a weight below about -300, so that a call edge's undivided key 310 exceeds every non-call edge's key; a non-call edge weighing between -310 and -4.84375 would be a switch's edge into a block with an info table, weighing about -300 (1 - 300, or -1 - 300 for a switch of more than 10 targets). No program containing one is known. Compiled with `-O1 -fno-cmm-static-pred`, those `.hs` files (but `T14619.hs`, whose `-O1` pragma turns static prediction on again) have no non-call edge weighing between -310 and -4.84375 in a final CFG, and their 40 `switch` statements no target with an info table; in the larger corpus under Environment, leaving a positive key undivided changes no assembly. So the cases below set weights.

**The other `relevantWeight`.** `directEdges`, whose edges `buildChains` and `combineNeighbourhood` take in order ([lines 701--717][d2q]), is sorted descending by a second `relevantWeight` ([lines 672--693][d2p]). This `relevantWeight` leaves out call edges and gives as key, for an edge of weight `w`, `w/8` where the edge enters a block with an info table ("The payoff is quite small if we jump over an info table") and `w * 0.96875` for any other edge leaving a `CmmCondBranch` or `CmmSwitch` ("A small penalty to edge types which we can't optimize away by layout"), as Note [Layout relevant edge weights] describes. On a positive weight both move the edge later in `directEdges`; on a negative one both move the key towards 0, so that the edge ranks earlier than its weight ranks it, even ahead of an edge that weighs more, and the penalty becomes a bonus. On x86-64, in a Haskell module and in a Cmm procedure, with weights set by `-fblock-layout-weights` and without static prediction, this changes the order of the blocks, and each procedure whose order changes has one jump more; a compiler built from a copy of master whose two modifiers leave a negative weight unscaled gives the order without the extra jumps in both cases (Steps to reproduce).

With the default weights, as read in the code, the negative non-call edges that reach `directEdges` are edges into a block with an info table, of about -300, all divided by 8, and edges of -1 or -2 from a switch of more than 10 targets into blocks without one, all multiplied by 0.96875. No scaling crosses 0 and the first group stays below the second, so that master and that compiler order all edges alike; on the corpus under Environment they give identical assembly.

**Documentation.** Note [CFG Edge Weights] in `GHC.CmmToAsm.CFG` ([lines 611--658][d2a]) says "Calls - We currently ignore calls completely", and Note [Layout relevant edge weights] in `GHC.CmmToAsm.BlockLayout` ([lines 251--284][d2b]) says "Edges constituted by a call are ignored." Neither matches the code: the layout ignores call edges while it builds and combines chains, and merges chains along them. Note [Layout relevant edge weights]'s sentence holds of `directEdges`, whose `relevantWeight` refers to the Note.

## Steps to reproduce

`Lay.hs`, a CAF whose code calls `g`:

```haskell
module Lay where

g = id
{-# NOINLINE g #-}

x = Just $! g 1
```

```
for s in -4 -6; do
  ghc -O1 -fno-cmm-static-pred -fblock-layout-weights=unlikelyCondWeight=$s -S Lay.hs -o Lay$s.s -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir d$s/
  echo "$s:" $(sed -n '/^Lay_x_info:/,/size Lay_x_info/p' Lay$s.s | grep -oE '^\.L[A-Za-z0-9_]+:')
done
sed -n '/^Lay.x_entry:/,/^}/p' d-6/Lay.dump-cfg-weights | grep -E 'cB[tF] -> cBv|cBv -> cBF|cBx -> cBB'
grep -cE '^\s+j' Lay-4.s Lay-6.s
```

```
-4: .LcBx: .LcBC: .LcBu: .LcBt: .LcBB: .LcBv_info: .LcBv: .LcBE: .LcBF:
-6: .LcBx: .LcBC: .LcBu: .LcBt: .LcBv_info: .LcBv: .LcBE: .LcBF: .LcBB:
	cBt -> cBv[label="-10.00000",weight="-10.00000"];
	cBF -> cBv[label="-10.00000",weight="-10.00000"];
	cBv -> cBF[label="-6.00000",weight="-6.00000"];
	cBx -> cBB[label="-6.00000",weight="-6.00000"];
	cBt -> cBv[label="-310.00000",weight="-310.00000"];
	cBF -> cBv[label="-300.00000",weight="-300.00000"];
	cBv -> cBF[label="-6.00000",weight="-6.00000"];
	cBx -> cBB[label="-6.00000",weight="-6.00000"];
Lay-4.s:9
Lay-6.s:9
```

In the Cmm of `x` (`-ddump-opt-cmm`), `cBx` is the entry and its stack check, `cBB` the call made when the check fails, `cBC` the call of `newCAF` and the test of its result, `cBu` the jump into the closure, taken where that result is 0, `cBt` the call of `g`, `cBv` its continuation and the heap check, `cBF` the call of the garbage collector, which returns to `cBv`, and `cBE` the return. The first four weights are those of the native CFG of `x` at `-6`, the last four those of its final CFG; `cBt -> cBv` and `cBF -> cBv` are the call edges, the latter a back edge, and `cBv -> cBF` and `cBx -> cBB` the unlikely edges.

The compiler prints no chains. A copy of `GHC.CmmToAsm.BlockLayout` given this final CFG, with -4 or -6 for the two unlikely edges, gives the order of the compile with that weight, and in both runs its `mergeChains` starts from the chains `[cBx, cBC, cBu, cBt]`, `[cBB]` and `[cBv, cBE, cBF]`, and takes the edges `cBx -> cBB`, `cBt -> cBv` and `cBF -> cBv`, the last inside the third chain. At `-4` the key of `cBx -> cBB`, 4, is below the call edges' divided keys, 300/64 = 4.6875 for `cBF -> cBv` and 310/64 = 4.84375 for `cBt -> cBv`, so that `[cBB]` follows the first chain and the third chain follows `[cBB]`; at `-6` its key, 6, is above both, so that `cBt -> cBv` puts the third chain after the first and `[cBB]` comes last.

The `-6` compile with `-fblock-layout-weights=unlikelyCondWeight=-6,callWeight=-19540` lists the order of `-4`: that `callWeight` gives `cBt -> cBv` the weight -19840 and so the divided key 310, its undivided key with the default `callWeight`, and leaves `cBF -> cBv` at -300. A compiler built from a copy of master (the first changed copy) whose `allEdges` `relevantWeight` gives a call edge the key `max weight (weight/(64.0))` in place of `weight/(64.0)`, which leaves a positive key undivided, lists that order for both `-4` and `-6`.

`M3.cmm`, a Cmm procedure, shows the same at `-O1 -fno-cmm-static-pred` and, as below, at `-O0 -fblock-layout-cfg`, where `Lay.hs` gives one order for `-4` and `-6`. `K` below is the continuation of `P`'s call, which tests `i` with an unlikely branch to `A0`.

```
f_fn (bits64 x)
{
  bits64 i;
  i = x;
  switch [0 .. 9] (i % 10) {
    case 0, 2, 4, 6, 8: goto P;
    case 1, 3, 5, 7, 9: goto T2;
  }
A0:
  if (i > 1000) { goto P; } else { goto A1; }
A1:
  i = i * 5;
  goto P;
P:
  (bits64 r) = call g_fn(i);
  i = r;
  if (i > 77) (likely: False) goto A0;
T1:
  i = i + 11;
  goto T2;
T2:
  i = i * 13;
  return (i);
}
```

```
for s in -4 -6; do
  ghc -O1 -fno-cmm-static-pred -fblock-layout-weights=unlikelyCondWeight=$s,switchWeight=-1000 -S M3.cmm -o M3$s.s -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir d$s/
  echo "$s:" $(sed -n '/^f_fn:/,/size f_fn/p' M3$s.s | grep -oE '^\.L[a-z0-9]+:')
done
grep -E 'CFG Weights|c8 -> ca|ca -> c3' d-4/M3.dump-cfg-weights
grep -cE '^\s+j' M3-4.s M3-6.s
```

```
-4: .Lce: .Lca: .Lcb: .Lcd: .Lc6: .Lc3: .Lu1: .Lc8:
-6: .Lce: .Lc6: .Lc3: .Lu1: .Lc8: .Lca: .Lcb: .Lcd:
==================== CFG Weights - Native ====================
	c8 -> ca[label="-10.00000",weight="-10.00000"];
	ca -> c3[label="-4.00000",weight="-4.00000"];
==================== CFG Weights - Final ====================
	c8 -> ca[label="-310.00000",weight="-310.00000"];
	ca -> c3[label="-4.00000",weight="-4.00000"];
M3-4.s:6
M3-6.s:6
```

`ce` is the entry, `c6` is `A1`, `c3` is `A0`, `c8` is `P`, `ca` is `K`, `cb` is `T1`, `cd` is `T2`, and `u1` is a block on the edge from `A0` to `P`. In a copy of `GHC.CmmToAsm.BlockLayout` given the final CFG of each compile, which gives their two orders, `buildChains` makes the chains `[A0, u1, P]`, `[A1]`, `[K, T1, T2]` and `[entry]`, and `combineNeighbourhood` combines none. The first edge `mergeChains` takes, `A1 -> P`, joins the first two, so that it reaches the call edge and the unlikely edge with the blocks but the entry in the same two chains, `[A1, A0, u1, P]` and `[K, T1, T2]`, which it concatenates whole. The call edge runs from the first chain to the second and the unlikely edge from the second to the first; `switchWeight=-1000` makes the entry's switch edges merge last. At `-4` the unlikely edge `ca -> c3`, key 4, merges before the call edge `c8 -> ca`, key 310/64 = 4.84375, and puts `K`'s chain before `P`'s; at `-6` the unlikely edge's key is 6, so the call edge merges first and puts `P`'s chain first.

With `callWeight=-19540` added to the weights, both compiles list the order of `-4`; so does the compiler built from the first changed copy of master, with the default `callWeight`. With `-O0 -fblock-layout-cfg` in place of `-O1 -fno-cmm-static-pred`, master's compiler lists `.Lca:` after `.Lce:` for `-4` and after `.Lc8:` for `-6`, and the compiler built from the first changed copy lists the order of `-4` for both.

For i386, the same two compiles with `-B` naming a copy of the libdir whose `targets/default.target` has `archOS_arch = ArchX86` and `tgtWordSize = WS4`, on `M3.cmm` with `bits64` replaced by `bits32` (`i % 10` on `bits64` panics in `iselExpr64(i386)`), give the same swap in the `-S` output, `.Lca:` before `.Lc6:` for `-4` and after `.Lc8:` for `-6`; the final CFG of `-4` again has the call edge `c8 -> ca` at -310 and the unlikely edge `ca -> c3` at -4.

`Tag.hs`, a function whose wrapper evaluates its argument, shows the `w/8` of `directEdges` with one weight, `condBranchWeight`, which `getCfg` gives both sides of an unannotated branch ([line 695][d2h]):

```haskell
module Tag where

f :: Maybe Int -> Int
f m = case m of
  Nothing -> 0
  Just x -> x + 1
{-# NOINLINE f #-}
```

```
for w in -40 -50; do
  ghc -O1 -fno-cmm-static-pred -fblock-layout-weights=condBranchWeight=$w -S Tag.hs -o Tag$w.s -ddump-cfg-weights -ddump-to-file -dsuppress-timestamps -dumpdir d$w/
  echo "$w:" $(sed -n '/^Tag_f_info:/,/size Tag_f_info/p' Tag$w.s | grep -oE '^\.L[A-Za-z0-9_]+:')
done
sed -n '/^Tag.f_entry:/,/^}/p' d-50/Tag.dump-cfg-weights | grep -E 'cC9 -> cB[VW]'
grep -cE '^\s+j' Tag-40.s Tag-50.s
```

```
-40: .LcBZ: .LcC9: .LcBW: .LcBV_info: .LcBV: .LcC8: .LcC2_info: .LcC2: .LcCc: .LcCd:
-50: .LcBZ: .LcC9: .LcBV_info: .LcBV: .LcBW: .LcC8: .LcC2_info: .LcC2: .LcCc: .LcCd:
	cC9 -> cBV[label="-50.00000",weight="-50.00000"];
	cC9 -> cBW[label="-50.00000",weight="-50.00000"];
	cC9 -> cBV[label="-350.00000",weight="-350.00000"];
	cC9 -> cBW[label="-50.00000",weight="-50.00000"];
Tag-40.s:15
Tag-50.s:17
```

In the Cmm of `f` (`-ddump-opt-cmm`), `cBZ` is the entry and its stack check, `cC8` the call made when the check fails, `cC9` pushes the return frame and tests the tag of `m`, `if (R1 & 7 != 0) goto cBV; else goto cBW;`, `cBW` evaluates `m` and returns to `cBV`, `cBV`, which has an info table, calls `$wf`, and `cC2`, `cCc` and `cCd` are the continuation of that call, the boxing of its result and the call of the garbage collector. The first two weights are those of the native CFG of `f` at `-50`, both `condBranchWeight`, the last two those of its final CFG, where `cC9 -> cBV`, into the info table, has lost 300.

In `directEdges` the key of `cC9 -> cBV` is -350/8 = -43.75 and that of `cC9 -> cBW` is -50 * 0.96875 = -48.4375, so that `buildChains` takes `cC9 -> cBV` first, though it weighs less, and places `cBV` after `cC9`: `cC9` branches to `cBW` and jumps over the info table to `cBV`. At `-40` the keys of the two edges are -42.5 and -38.75, so that `cC9 -> cBW` is taken first and `cBW` follows `cC9`, as with the default `condBranchWeight`, 800: `cC9` branches to `cBV` and falls into `cBW`. The two extra jumps of `Tag-50.s` are one in `f` and one in `$wf`, which tests the tag of `x` and evaluates it the same way.

A compiler built from a copy of master (the second changed copy) whose `directEdges` `relevantWeight` gives `min w (w/8)` and `min w (w * 0.96875)` in place of `w/8` and `w * 0.96875`, which leaves a negative weight unscaled, lists the order of `-40` for both, with 15 jumps each. With `-O0 -fblock-layout-cfg` in place of `-O1 -fno-cmm-static-pred`, master's compiler gives `Tag-40.s` 7 jumps and `Tag-50.s` 8, and the compiler built from the second changed copy 7 for both.

`Cond.cmm` shows the `w * 0.96875` the same way, with a weight set for each of three kinds of edge:

```
f_fn (bits64 x)
{
  if (x > 5) { goto A; } else { goto B; }
A:
  bits64[x] = 3;
  goto J;
B:
  if (x < 2) (likely: True) goto J;
C:
  return (x);
J:
  return (0);
}
```

```
for l in -104 -103; do
  ghc -O1 -fno-cmm-static-pred -fblock-layout-weights=uncondWeight=-100,likelyCondWeight=$l,unlikelyCondWeight=-500 -S Cond.cmm -o Cond$l.s
  echo "$l:" $(sed -n '/^f_fn:/,/size f_fn/p' Cond$l.s | grep -oE '^\.L[a-z0-9]+:')
done
grep -cE '^\s+j' Cond-104.s Cond-103.s
```

```
-104: .Lca: .Lc4: .Lc7: .Lc2: .Lc9:
-103: .Lca: .Lc4: .Lc9: .Lc7: .Lc2:
Cond-104.s:4
Cond-103.s:5
```

`ca` is the entry, `c2` is `A`, `c4` `B`, `c7` `C` and `c9` `J`. `uncondWeight` gives `A`'s `goto J` the weight -100, `likelyCondWeight` `B`'s likely edge to `J` -104 or -103, and `unlikelyCondWeight` `B`'s edge to `C` -500, which ranks that edge below the other two; the final CFG at `-103` has these weights. At `-103` the key of `c4 -> c9` in `directEdges`, -99.78125, is above the key -100 of `c2 -> c9`, though `c4 -> c9` weighs less, so that `B` falls into `J` and `A` keeps its jump to `J`; at `-104` the key is -100.75, and `A` falls into `J`, with one jump fewer. At `-O0 -fblock-layout-cfg` on x86-64, and at `-O1 -fno-cmm-static-pred` for i386 through the libdir above with `bits64` replaced by `bits32`, master's compiler lists the same two orders, and the compiler built from the second changed copy lists the order of `-104` for both, as it does for the two compiles above.

## Expected behavior

A call edge ranks in `mergeChains` no earlier than its undivided key ranks it, whatever the sign of its weight, as in the first changed copy of master; or, as both Notes say, the layout ignores call edges when it merges chains too. Either way both compiles of `Lay.hs` and both of `M3.cmm` give the order of `-4`; for the latter, a copy of `GHC.CmmToAsm.BlockLayout` that leaves call edges out of `allEdges` gives it from the final CFG of each compile. Likewise an edge ranks in `directEdges` no earlier than its unmodified weight ranks it, whatever its sign, as in the second changed copy of master, so that both compiles of `Tag.hs` give the order of `-40` and both of `Cond.cmm` that of `-104`.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), as a compiler for an x86-64 host.
* **Affected.** Both defects affect the targets that keep the CFG: x86-64 since 9.0.1 and i386 since f59fb957e3 (on master, in no release). Both need `-fblock-layout-cfg`, the default at `-O1` and `-O2`, and no static prediction (`-fno-cmm-static-pred`, or `-O0 -fblock-layout-cfg`), and neither occurs under `-finfo-table-map`, which drops the CFG, as read in the code ([lines 486--491][d2n]): on x86-64 adding `-finfo-table-map` gives `Lay.hs` and `M3.cmm` each one order for `-4` and `-6`, and `Tag.hs` one order for `-40` and `-50`.
* The division by 64 and the `w/8` date from 535a88e1f3, first released in 8.10.1, and the `w * 0.96875` from edc2cc588a, first released in 9.0.1. In 8.10.1 `sequenceChain` ran the static prediction itself (`mkGlobalWeights`), so that a negative weight reaches `allEdges` and `directEdges` since 9.0.1, the first release with `-fno-cmm-static-pred`. All of this is read in the code of those releases; the releases run start at 9.6.7.
* On x86-64, with the weights set as above, the released 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 show the `allEdges` defect from `Lay.hs` at `-O1`, and the `directEdges` defect from `Tag.hs` at `-O1` and from `Cond.cmm` at `-O1` and `-O0`.
* No program that reaches either defect with the default weights is known. Master's compiler and that of the first changed copy give identical assembly at `-O1` and `-O2` with `-fno-cmm-static-pred` and at `-O0 -fblock-layout-cfg` for each `.hs` and `.lhs` file under `testsuite/tests` at 56abdcf4b1 that compiles alone to assembly, 7049 to 7052 by flag set. With `-fblock-layout-weights=unlikelyCondWeight=-6` added at `-O1 -fno-cmm-static-pred`, the two give different assembly for 98 of the 193 of those files that are under `testsuite/tests/codeGen/should_run`. Master's compiler and that of the second changed copy give identical assembly with the same three flag sets for each `.hs`, `.lhs` and `.cmm` file under `testsuite/tests` at 56abdcf4b1 that both compile alone to assembly, 7116 to 7119 by flag set, and with `-fblock-layout-weights=condBranchWeight=-100` added at `-O1 -fno-cmm-static-pred` different assembly for 105 of the 195 of those files that are directly in `testsuite/tests/codeGen/should_run`.
* The cost would be in speed alone and was not measured.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[d2a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L611-658
[d2b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L251-284
[d2c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L666-693
[d2d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L720-740
[d2e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L487-520
[d2f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L784-792
[d2g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG/Weight.hs#L24-34
[d2h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L695
[d2k]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L746-750
[d2m]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L718
[d2n]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm.hs#L486-491
[d2o]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/CFG.hs#L772-781
[d2p]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L672-693
[d2q]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/BlockLayout.hs#L701-717

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
