# GHC issue: The linear allocator's `handleComponent` leaves an `InBoth` destination's slot stale in a cyclic fixup where `spillR` picks another slot

Filed as GHC [#28215](https://gitlab.haskell.org/ghc/ghc/-/work_items/28215) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **The linear allocator's `handleComponent` leaves an `InBoth` destination's slot stale in a cyclic fixup where `spillR` picks another slot**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself, and of the programs they built; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `handleComponent`, `spillR`, `InBoth`, `expandNode`, "cyclic fixup", "stale spill slot", "linear allocator wrong result" and "broadcastDoubleX2 wrong result": no report; #27638 reports a `makeMove` panic in a join fixup after 023c301c51 ("Don't re-use stack slots for growing registers"), and #1512, closed, asked for the cyclic fixups. The body names #28222, the joint issue.

## Summary

Where a cyclic fixup of the linear allocator moves a vreg to a destination in both a register and a slot, the slot is written only if it is the one `spillR` picks, and can otherwise keep a stale value, which a later reload reads. This was shown as a wrong result at run time on x86-64 from Haskell at `-O` and `-O2`, a function returning `sin 30 + 0` in place of `sin 30 + 30`.

**Where.** `expandNode` in `GHC.CmmToAsm.Reg.Linear.JoinToTargets` ([lines 284--286][u30a]) turns an `InBoth` destination into an `InReg` one and an `InMem` one. The cyclic case of `handleComponent` ([lines 313--360][u30b]) matches the head node's first destination alone ([line 342][u30c]), and stores the value by `spillR` in `GHC.CmmToAsm.Reg.Linear.State` ([lines 115--123][u30d]), whose slot is the one `getStackSlotFor` returns.

**What goes wrong.** The cyclic pattern matches the first destination, `InReg dreg`, and drops the rest, so no store to the destination's slot is made. The value reaches memory only through `spillR`, whose slot is the vreg's newest if it fits the format and a fresh one otherwise. Where that slot differs from the destination's, the target block's assignment has the vreg in both its register and a slot that holds an old value. A later use reloads the stale slot, `allocateRegsAndSpill` freeing such a vreg's register without a store. In the reproducer `vector_float_broadcast_sse` widens x in place, as in the reproducers of sections 5.4 and 5.5 of #28222, so a change to that function alone may hide the bug in this program, `handleComponent` unfixed.

## Steps to reproduce

The function, in `F.hs`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module F where
import GHC.Exts

f :: Int# -> Double# -> Double# -> Double#
f b x0 w =
  let !x = w *## x0
      j r = sinDouble# r +## x
  in case b of
       0# -> j (sinDouble# w +## x)
       _  -> case unpackDoubleX2# (broadcastDoubleX2# x) of
               (# u, _ #) -> j u
{-# NOINLINE f #-}
```

and a `Main.hs` that prints `f 0#` on 1 and 2 and `f 1#` on 10 and 3:

```haskell
{-# LANGUAGE MagicHash #-}
import GHC.Exts
import F

main :: IO ()
main = do
  let D# a = 1; D# b = 2; D# c = 10; D# d = 3
      !r1 = D# (f 0# a b)
      !r2 = D# (f 1# c d)
  print (r1, r2)
```

```
ghc -O -fforce-recomp -outputdir oO -o mainO Main.hs F.hs; ./mainO
ghc -O0 -fforce-recomp -outputdir oO0 -o mainO0 Main.hs F.hs; ./mainO0
```

```
(2.23021170624211,-0.9880316240928618)
(2.23021170624211,29.011968375907138)
```

The `-O0` result is the right one, `sin 30 + 30`, and `-O2` prints as `-O`. In the output of `ghc -O -S F.hs`, `f` is:

```
F_f_info:
.Lcx4:
	movsd %xmm2,%xmm0
	mulsd %xmm1,%xmm0
	testq %r14,%r14
	je .Lcxl
.Lcxm:
	shufpd $0,%xmm0,%xmm0
	movsd %xmm0,%xmm1
.Ln3:
	movupd %xmm0,72(%rsp)
	movsd %xmm1,%xmm0
	movsd 72(%rsp),%xmm1
.LtwJ:
	subq $8,%rsp
	movl $1,%eax
	call sin
	addq $8,%rsp
	movsd %xmm0,%xmm1
	movsd 64(%rsp),%xmm0
	addsd %xmm0,%xmm1
	jmp *(%rbp)
.Lcxl:
	subq $8,%rsp
	movsd %xmm0,%xmm1
	movsd %xmm2,%xmm0
	movl $1,%eax
	movsd %xmm1,72(%rsp)
	call sin
	addq $8,%rsp
	movsd 64(%rsp),%xmm1
	addsd %xmm1,%xmm0
	jmp .LtwJ
```

The `_` alternative, at `.Lcxm:`, never writes x's slot `64(%rsp)`: its `shufpd` widens x, and the cyclic fixup `.Ln3:` spills it with `movupd %xmm0,72(%rsp)` to a new slot. The `0#` alternative, at `.Lcxl:`, spills x by `movsd %xmm1,72(%rsp)` after `subq $8,%rsp`, at 64 of the unshifted `%rsp`, and the join block `.LtwJ:` reloads x by `movsd 64(%rsp),%xmm0` after `call sin`. The stale slot held 0.0 in this run, and what it holds depends on the code before.

## Expected behavior

`f 1#` on 10 and 3 returns `sin 30 + 30`, so that the programs built at `-O` and `-O2` print `(2.23021170624211,29.011968375907138)`, as the one built at `-O0` does.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. A block label in an output, such as `.Lcxm` or `.LtwJ`, is fixed by the program, the flags and the compiler's code.
* **Affected.** The linear allocator on the targets where a vreg's format can grow past 8 bytes, i386, x86-64 and AArch64, since a vreg that outgrew its slot first got a new one, a change first released in 9.12.4 and not in 9.14.1, shown on x86-64 from Haskell at `-O` and `-O2`, the other targets as read in the code.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[u30a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L284-286
[u30b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L313-360
[u30c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/JoinToTargets.hs#L342
[u30d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear/State.hs#L115-123

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
