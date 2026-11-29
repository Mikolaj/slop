# GHC issue: AArch64: `makeFarBranches` miscounts meta instructions and an `LDR` of a label, leaving a conditional branch out of range

Filed as GHC [#28213](https://gitlab.haskell.org/ghc/ghc/-/work_items/28213) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **AArch64: `makeFarBranches` miscounts meta instructions and an `LDR` of a label, leaving a conditional branch out of range**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for AArch64 through `-B` and an edited target description as the Environment section says, the output assembled with GNU as 2.42 and clang-18; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `makeFarBranches`, `max_jump_dist`, "conditional branch out of range", "fixup value out of range", "AArch64 far branch" and "AArch64 branch out of range": no report; #23746, closed, reports the conditional branches beyond reach that 2adc050857 fixed by adding `makeFarBranches`, and #28128 names the `BUG` comments at the `makeFarBranches` of four targets, this one among them. The body uses no placeholder.

## Summary

On AArch64 a conditional branch beyond its 1 MiB reach is left as it is, and the assembler rejects the module, clang-18 with "error: fixup value out of range" and GNU as 2.42 with "Error: conditional branch out of range". This was shown from Haskell under an AArch64 target description, at `-O0` through the label loads and at `-O1` through the meta instructions.

**Where.** `makeFarBranches` in `GHC.CmmToAsm.AArch64.CodeGen` ([lines 3015--3133][u04a]) places the labels by `calc_lbl_positions` and `instr_pos` ([lines 3104--3119][u04b]), and its `replace_jump` advances a meta instruction by 0 ([line 3068][u04c]). A branch is rewritten only where the distance is not under `max_jump_dist` ([line 3030][u04d]), and `pprInstr` in `GHC.CmmToAsm.AArch64.Ppr` prints an `LDR` of a label as several instructions ([lines 575--620][u04e]).

**What goes wrong.** `calc_lbl_positions` sums `instr_pos` over each block to place the labels, and `instr_pos` counts as one every instruction that is not a `COMMENT`, an expandable jump or a `NEWBLOCK`, on which it panics. So a meta instruction such as `DELTA` or `PUSH_STACK_FRAME` counts one, and an `LDR` of a label, printed as two or three instructions, counts one. `replace_jump`, which gives the branch its own position, advances a meta instruction by 0. In the loop of 45000 calls, the meta instructions between the backward branch `cbnz x0, .Ln6` and its target add nothing to the branch's position, so its computed distance falls under `max_jump_dist` and `block_in_range` returns `InRange`.

## Steps to reproduce

Under an AArch64 target description. This script writes a module whose one function returns a list of N `()`:

```
import sys
n = int(sys.argv[1])
print("module R where\nf x = [" + ", ".join(["()"] * n) + "]")
```

```
python3 genr.py 14000 > R.hs
ghc -S -O0 R.hs -o R14000.s
clang-18 --target=aarch64-linux-gnu -c R14000.s -o R14000.clang.o
aarch64-linux-gnu-as R14000.s -o R14000.gnu.o
```

GHC exits 0, and clang-18 prints:

```
R14000.s:20:2: error: fixup value out of range
        b.hi .Lc7MV
        ^
```

and GNU as:

```
R14000.s:20: Error: conditional branch out of range
```

Both assemblers exit 1, while 13000 elements assemble, and the branch is the heap check's `b.hi`. The count `makeFarBranches` computes, estimated from the printed text by taking each label load, an `adrp` and the one or two lines that complete it, for one instruction, is 226230, under `max_jump_dist` 262143, so the pass returns the blocks unchanged. The file has no `bl` and no `x29`, so no meta instruction plays a part.

This script writes a loop of N unsafe C calls:

```
import sys
# usage: genl.py N   a loop of N unsafe C calls, closed by a conditional self tail call
n=int(sys.argv[1])
print("module L where")
print('foreign import ccall unsafe "foo" foo :: IO Int')
print("loop :: IO ()")
print("loop = do")
for i in range(n): print("  foo")
print("  r <- foo")
print("  if r /= 0 then loop else pure ()")
```

```
python3 genl.py 45000 > L.hs
ghc -S -O1 L.hs -o L45000.s
clang-18 --target=aarch64-linux-gnu -c L45000.s -o L45000.clang.o
aarch64-linux-gnu-as L45000.s -o L45000.gnu.o
```

GHC exits 0, and clang-18 prints:

```
L45000.s:269636:2: error: fixup value out of range
        cbnz x0, .Ln6
        ^
```

and GNU as:

```
L45000.s:269636: Error: conditional branch out of range
```

Both assemblers exit 1, while 43000 calls assemble, and `cbnz x0, .Ln6` is the loop's backward branch. Estimated from the printed text, each call's `stp x29, x30` and `mov x29, sp` taken for a `PUSH_STACK_FRAME` and its `ldp x29, x30` for a `POP_STACK_FRAME`, each with an unprinted `DELTA`, `func_size` is 314687, over 262143, so the pass runs, but it computes the branch's distance as 134493, in range, against 269496 printed, `replace_jump` counting the 180004 meta instructions, four a call, as none. The file has 5 `adrp` lines, so the label loads play no part.

## Expected behavior

`makeFarBranches` rewrites the conditional branches `b.hi .Lc7MV` and `cbnz x0, .Ln6`, which lie beyond their 1 MiB reach, so that clang-18 and GNU as assemble `R14000.s` and `L45000.s` as they assemble the output for 13000 elements and for 43000 calls.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: AArch64. A command shown for another target leaves out `-B<lib>`, which its run carried. The compiler's output for another target was assembled where the body says so. A block label in an output, such as `.Lc7MV` or `.Ln6`, is fixed by the program, the flags and the compiler's code.
* **Affected.** AArch64 at any optimisation level as read in the code, in 9.4.8 and every release from 9.6.4 on, which hold `makeFarBranches` by 2adc050857 or its backports, shown from Haskell at `-O0` through the label loads and at `-O1` through the meta instructions.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for AArch64, the target description above

[u04a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L3015-3133
[u04b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L3104-3119
[u04c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L3068
[u04d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L3030
[u04e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/AArch64/Ppr.hs#L575-620

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
