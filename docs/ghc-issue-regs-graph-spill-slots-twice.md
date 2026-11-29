# GHC issue: Under `-fregs-graph` or `-fregs-iterative`, a procedure that outgrows the preallocated spill slots reserves them a second time, `regAlloc` returning the pool's highest slot number as the extra stack

Filed as GHC [#28214](https://gitlab.haskell.org/ghc/ghc/-/work_items/28214) on 2026-11-29. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **Under `-fregs-graph` or `-fregs-iterative`, a procedure that outgrows the preallocated spill slots reserves them a second time, `regAlloc` returning the pool's highest slot number as the extra stack**. The body rests on a reading of master 56bb91d95f's code and on runs of compilers of master's code on an x86-64 host, for x86-64 itself and, through `-B` and an edited target description as the Environment section says, for AArch64, and of the x86-64 programs they built; a claim marked as read in the code was not shown by a run. The links pin 56bb91d95f. Tracker search 2026-11-29, issues and merge requests, all states, for `ncgAllocMoreStack`, `allocMoreStack`, `maxSpillSlots`, "regs-graph stack", "fregs-graph spill", "spill slots" and "graph allocator stack": no report; #8657, closed, and !219, closed, are about removing `-fregs-graph`'s limit on spill slots, and #27993 is about the graph allocator's vector spills; the body names !16836. The body names #28222, the joint issue.

## Summary

Under `-fregs-graph`, a procedure that needs more spill slots than the C stack area preallocated for them reserves more C stack than it uses, in its entry and exit adjustments. On x86-64 from Haskell at `-O1`, one such function gets `subq $20416,%rsp` where the linear allocator gives `subq $96,%rsp` on the same 2050 slots, and under an AArch64 target description the graph allocator's `sub sp` adjustments total 28656 bytes against the linear allocator's 9648. Linked into a program run under a C stack limit of 37 KB, the `-fregs-graph` build crashes with a segmentation fault every time while the linear build exits 0, the default 8 MB stack not being reached.

**Where.** `GHC.CmmToAsm` gives the graph allocator the free slots 0 to `maxSpillSlots` ([lines 517--521][u23a]), and `regSpill` in `GHC.CmmToAsm.Reg.Graph.Spill` ([lines 67--71][u23b]) adds 512 slots to the pool when a round needs more than are free. `regAlloc` in `GHC.CmmToAsm.Reg.Graph` ([lines 74--78][u23c]) returns the pool's final highest slot number as the stack needed, which the driver passes whole to `ncgAllocMoreStack` ([lines 526--531][u23d]), while the linear allocator in `GHC.CmmToAsm.Reg.Linear` passes `stack_use - max_spill_slots` ([lines 182--187][u23e]), a slot too many by the bug of section 1.6 of #28222.

**What goes wrong.** The preallocated area already holds the slots 0 to `maxSpillSlots`, 2039 on x86-64. `regAlloc` returns `Just slotsCount'`, the pool's highest slot number, and `allocMoreStack` in `GHC.CmmToAsm.X86.Instr` reserves `slots * spillSlotSize` bytes more. So the stack adjustment covers the preallocated slots a second time, and the pool's unused slots too. !16836, an open draft, as read in its diff, changes `regSpill` but leaves `GHC.CmmToAsm.Reg.Graph` unchanged, so it would not cure this bug.

## Steps to reproduce

This script writes P phases of K live values each, and as `regSpill` never frees a slot it has given, in 50 phases of 50 the slots add up past 2040:

```
import sys
# gen4.py P K: P phases, each reading K Ints from a MutableByteArray#, all K live
# until their sum of squares is written back; phases run one after another
p=int(sys.argv[1]); k=int(sys.argv[2])
print('{-# LANGUAGE MagicHash, UnboxedTuples #-}\nmodule H where\nimport GHC.Exts\n')
print('f a s0 =')
si=0; out=[]
for ph in range(p):
    for j in range(k):
        out.append('  case readIntArray# a %d# s%d of { (# s%d, x%d_%d #) ->' % (ph*k+j, si, si+1, ph, j)); si+=1
    out.append('  case writeIntArray# a %d# (%s) s%d of { s%d ->' % (ph, ' +# '.join('(x%d_%d *# x%d_%d)'%(ph,j,ph,j) for j in range(k)), si, si+1)); si+=1
out.append('  s%d %s' % (si, '}'*(p*(k+1))))
print('\n'.join(out))
```

```
python3 gen4.py 50 50 > Q50x50.hs
ghc -S -O1 -fregs-graph -o q50g.s Q50x50.hs
grep -o 'subq \$[0-9]*,%rsp' q50g.s | sort | uniq -c
grep -o '[0-9]*(%rsp)' q50g.s | sort -n -u | tail -1
```

The output has `subq $20416,%rsp` and 2050 distinct `N(%rsp)` offsets, the highest `16456(%rsp)`. The linear allocator gives `subq $96,%rsp` on the same slots, and `-fregs-iterative` gives `subq $20416,%rsp`. Under an AArch64 target description the graph allocator's `sub sp` adjustments total 28656 bytes against the linear allocator's 9648. The module, as `H.hs`, linked into this program:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
import GHC.Exts
import GHC.IO (IO (..))
import H (f)

main :: IO ()
main = IO (\s -> case newByteArray# 20000# s of
  (# s1, a #) -> case f a s1 of
    s2 -> case readIntArray# a 0# s2 of
      (# s3, x #) -> case print (I# x) of IO g -> g s3)
```

```
ghc -O1 -fregs-graph -outputdir g -o main-g Main.hs H.hs
ghc -O1 -outputdir l -o main-l Main.hs H.hs
(ulimit -s 37; ./main-g); echo $?
(ulimit -s 37; ./main-l); echo $?
```

Under `ulimit -s 37` the `-fregs-graph` build crashes with a segmentation fault, exit 139, every time, and the linear build exits 0, with an environment of 0, 3 and 8 KB alike. The limits at which the two builds part move with the size of the environment. Both run at 64 KB, and under the default 8 MB.

## Expected behavior

The `-fregs-graph` and `-fregs-iterative` builds reserve C stack beyond the preallocated area only for the slots that do not fit in it, so that `main-g` exits 0 under `ulimit -s 37`, as `main-l` does.

## Environment

* GHC version used: master 56bb91d95f's code (built from a branch on it whose commits change only comments, version 10.1.20261124), as compilers for an x86-64 host. Another target was compiled by such a compiler run with `-B<lib>`, `<lib>` a copy of the compiler's `lib` directory whose target description names the target: AArch64.
* **Affected.** `-fregs-graph` and `-fregs-iterative` on every NCG target but wasm32, since 8.8.1 as read in the code, shown on x86-64 from Haskell at `-O1` and on AArch64 by the stack adjustments, and read in the code for the others.

Optional:

* Operating System: Linux
* System Architecture: x86_64 host; for AArch64, the target description above

[u23a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L517-521
[u23b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph/Spill.hs#L67-71
[u23c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Graph.hs#L74-78
[u23d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L526-531
[u23e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/Reg/Linear.hs#L182-187

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
