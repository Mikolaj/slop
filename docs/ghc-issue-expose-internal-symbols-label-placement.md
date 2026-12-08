# GHC issue: NCG: x86-64 and i386: the symbol `-fexpose-internal-symbols` adds for an internal procedure is defined at its info table, not at its entry code, so a gdb breakpoint on it corrupts the table

Filed as GHC [#28291](https://gitlab.haskell.org/ghc/ghc/-/work_items/28291) on 2026-12-08. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph with a reproducer and, from "## Summary" down, follows the tracker's bug template. Title as drafted, its length and the labels left to him: **NCG: x86-64 and i386: the symbol `-fexpose-internal-symbols` adds for an internal procedure is defined at its info table, not at its entry code, so a gdb breakpoint on it corrupts the table**. The body rests on a reading of master 56abdcf4b1's code and history; on runs on an x86-64 Linux host of a compiler of master's code and of the releases 9.6.7 and 9.14.1 with `-S`, and of gdb 15.1, lldb 18.1.3, `perf` 7.0.14, `nm`, `objdump` and `readelf` (GNU binutils 2.42) on the programs they linked; on `-S` of master's compiler through a libdir whose target description sets `tgtTablesNextToCode = False`, for x86-64 without tables next to code, and through one that names i386, for a variant of `E.hs` that imports `GHC.Prim` alone, assembled by GNU as; and on hand edits of master's assembly that move the labels, assembled, linked and run; a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-06, issues and merge requests, all states, for "expose-internal-symbols", "internal symbols", "internal proc label", `ppInternalProcLabel`, `pprExposedInternalProcLabel`, "info table breakpoint", "gdb breakpoint info table", "symbol before info table", "local symbols", "entry label info table", "perf annotate", "objdump info table", "symbol points into the info table", "label before the info table" and "_entry symbol": no report; #28262 is on the same flag's `-g` levels and targets, #28222 section 1.9 on a DWARF address inside an info table, and #16286 on continuations having no symbol, each another item.

On x86-64 Linux, in a directory holding `E.hs` and `M.hs` below, link them with `ghc -O -fexpose-internal-symbols E.hs M.hs -o m` and run the program with a breakpoint on the symbol of the worker `$wgo` by `gdb -batch -ex 'rbreak _E_zdwgo' -ex run ./m`:

`E.hs`:

```haskell
module E (f) where

f :: Int -> Int
f n = go n 0
  where
    go :: Int -> Int -> Int
    go 0 acc = acc
    go k acc = go (k - 1) (acc + k)
{-# NOINLINE f #-}
```

`M.hs`:

```haskell
import E (f)
main = print (f 1000)
```

gdb sets the breakpoint (`Breakpoint 1 at 0x4088c0` here) but does not stop at it, though the program runs `$wgo`: the program prints `500500` and `exited normally`, because the symbol is at `$wgo`'s info table and not at its entry code, 24 bytes further on.

<details>

## Summary

On x86-64, the local symbol that `-fexpose-internal-symbols` (implied by `-g3`) gives a procedure internal to a module, named with the suffix `_entry`, is defined at the start of the procedure's info table, not at its entry code, which in the reproducer is 24 bytes further on. A gdb breakpoint on the symbol is not hit when the procedure runs, and gdb writes its `int3` over the info table's first byte; gdb's `info symbol` names the entry code `_E_zdwgo_rHH_entry + 24`; `objdump -d` decodes the info table as instructions and runs on into the entry code, so that the entry's first instruction is not shown, as it is not without the flag either, while `objdump` restarts the decoding at each symbol; `perf annotate`, which the message of c6264a2d65, the commit that added the flag, names as a use of it, decodes the info table from the symbol as instructions too, and without the flag `perf report` gives the worker's samples no symbol. An exported function's `_info` symbol, by contrast, is at its entry code, and so is the internal symbol without tables next to code. #28222 section 1.9 is another defect: there a subprogram DIE's `DW_AT_low_pc` is the procedure's entry minus 1, the info table's last byte, while the symbol of `-fexpose-internal-symbols` is at the table's start; built with `ghc -O -g3`, the second program under Steps to reproduce has, in `E.o`, `go`'s symbol at 0, its entry code at 0x18 and, in the subprogram DIE whose linkage name is `_blk_cHR`, `DW_AT_low_pc` 0x17, and in the linked program `rbreak _E_go_r` sets gdb's breakpoint at 0x408948, the symbol, and `break _blk_cHR` at 0x40895f, the entry minus 1.

**Crashes.** Where the program loads the info table's first field while the breakpoint is in place, the `int3` byte can crash it. For an internal function that allocates, in the second program under Steps to reproduce, gdb's breakpoint on the symbol ends the program with SIGSEGV at address 0, with master's compiler, with 9.14.1, and with master's compiler at `-g3` in place of `-fexpose-internal-symbols`: at `__stg_gc_fun` the table's first field, `go`'s `fun_type`, holds `0xcc`, and `__stg_gc_fun` jumps through `stg_stack_save_entries` at that index. In programs not given here, for one thunk the breakpoint on its symbol ends the program with "evacuate: strange closure type 32", and for one `ArgGen` function, whose table begins with its slow-entry offset, called through an unknown call, with SIGSEGV inside another procedure's code. lldb 18's breakpoint on the symbol is likewise not hit in the reproducer and ends the allocating function with SIGSEGV at address 0. A breakpoint at the entry address, deleted at its first stop, lets each of these programs run to the end, and so does the breakpoint on the symbol in the allocating function and the thunk once the labels are moved by hand to follow the info labels in the assembly.

**Where.** `pprNatCmmDecl` in `GHC.CmmToAsm.X86.Ppr` ([lines 78--136][p1a]) prints the procedure's alignment and then the label from `pprExposedInternalProcLabel` ([lines 106--110][p1b]), before the blocks ([line 124][p1c]); `pprBasicBlock` prints the top info table and then the info label ahead of the entry block ([lines 179--187][p1d]), so the info table falls between the internal label and the code. Without tables next to code the info table goes to a data section and the internal label is followed by the entry label ([lines 119--121][p1e]). Note [Internal proc labels] in `GHC.Cmm.CLabel` ([lines 1607--1621][p1f]) says that these labels are for diagnostics and that no code refers to them. The placement dates from c6264a2d65 ("codeGen: Produce local symbols for module-internal functions", in 9.2.1), which printed the label before the info table in the case of a procedure with one. Printing the label after the top info table's label would put it at the entry code, as moving it there by hand in `E.s` does; the printer was not changed.

## Steps to reproduce

`E.hs`:

```haskell
module E (f) where

f :: Int -> Int
f n = go n 0
  where
    go :: Int -> Int -> Int
    go 0 acc = acc
    go k acc = go (k - 1) (acc + k)
{-# NOINLINE f #-}
```

`M.hs`:

```haskell
import E (f)
main = print (f 1000)
```

On x86-64 Linux, `ghc -S -O -fexpose-internal-symbols -fforce-recomp E.hs -o E.s` gives, at the start of `E.s`, the label of the worker `$wgo` followed by its info table and only then by the info label `.LrHH_info`, at which the code begins:

```
.section .text
.align 8
_E_zdwgo_rHH_entry:
.align 8
	.long	12 
	.long	2 
	.long	0 
	.long	0 
	.long	14 
	.long	0 
.LrHH_info:
.LcI4:
	jmp .LcHX
```

Linked, with the unique and the addresses of this build:

```
ghc -O -fexpose-internal-symbols E.hs M.hs -o m
nm m | grep zdwgo_r
objdump -d --start-address=0x4088c0 --stop-address=0x4088e0 m
gdb -batch -ex 'break _E_zdwgo_rHH_entry' -ex run -ex 'info symbol 0x4088d8' ./m
gdb -batch -ex 'break *0x4088d8' -ex run ./m
```

`nm` prints `00000000004088c0 t _E_zdwgo_rHH_entry`, and `objdump` (its header lines omitted):

```
00000000004088c0 <_E_zdwgo_rHH_entry>:
  4088c0:	0c 00                	or     $0x0,%al
  4088c2:	00 00                	add    %al,(%rax)
  4088c4:	02 00                	add    (%rax),%al
	...
  4088ce:	00 00                	add    %al,(%rax)
  4088d0:	0e                   	(bad)
  4088d1:	00 00                	add    %al,(%rax)
  4088d3:	00 00                	add    %al,(%rax)
  4088d5:	00 00                	add    %al,(%rax)
  4088d7:	00 eb                	add    %ch,%bl
  4088d9:	06                   	(bad)
  4088da:	4c 01 f6             	add    %r14,%rsi
  4088dd:	49 ff ce             	dec    %r14
```

The entry code starts at `0x4088d8` with `jmp` (`eb 06`), whose first byte the decoding from the symbol takes, with the table's last byte, as the instruction `add %ch,%bl` at `0x4088d7`. The first gdb command does not stop at the breakpoint, and prints (debuginfod and thread lines omitted, the path shortened):

```
Breakpoint 1 at 0x4088c0
500500
[Inferior 1 (process 44) exited normally]
_E_zdwgo_rHH_entry + 24 in section .text of /path/to/m
```

The second stops at the entry: `Thread 1 "m" hit Breakpoint 1, 0x00000000004088d8 in _E_zdwgo_rHH_entry ()`. With `set breakpoint always-inserted on`, the process's memory at `0x4088c0`, the info table's first byte (`0c` in `m`), holds the breakpoint's `cc`:

```
gdb -batch -ex 'set breakpoint always-inserted on' -ex 'break _E_zdwgo_rHH_entry' -ex starti -ex 'python f = open("/proc/%d/mem" % gdb.selected_inferior().pid, "rb"); f.seek(0x4088c0); print(f.read(1).hex())' ./m
```

prints `cc` last. In the same program `nm` puts the exported `E_f_info` at `0x408928`, where `objdump -d --start-address=0x408928 --stop-address=0x40892c m` shows `f`'s first instruction. The releases 9.6.7 and 9.14.1 give the same results for the commands on the linked program, each with its own unique (`rNf` and `rQW`) in place of `rHH` and its own addresses, and the same order of label, table and code further down `E.s`. The same `ghc -S` of master's compiler through a libdir whose target description sets `tgtTablesNextToCode = False` gives `_E_zdwgo_rHH_entry:` directly followed by `.LrHH_entry:` and the code, the info table being in `.data.rel.ro`.

The second program, an allocating function, in another directory, `E.hs`:

```haskell
module E (f) where

f :: Int -> [Int]
f n = go n []
  where
    go :: Int -> [Int] -> [Int]
    go k acc = let x = k : acc in if k == 0 then x else go (k - 1) x
{-# NOINLINE f #-}
```

`M.hs`:

```haskell
import E (f)
main = print (length (f 10000000))
```

```
ghc -O -fexpose-internal-symbols E.hs M.hs -o m
./m
gdb -batch -ex 'rbreak _E_go_r' -ex run ./m
```

`./m` prints `10000001`; gdb sets the breakpoint (`Breakpoint 1 at 0x408948`, on `_E_go_rHl_entry`, here) and prints, among other lines, `Thread 1 "m" received signal SIGSEGV, Segmentation fault.` and `0x0000000000000000 in ?? ()`.

## Expected behavior

The symbol is defined at the procedure's entry code, the address of `.LrHH_info` here, as an exported function's `_info` symbol is and as the internal symbol is without tables next to code: `break _E_zdwgo_rHH_entry` stops at `0x4088d8` and leaves the info table intact, and `info symbol 0x4088d8` names the symbol without an offset; and in the second program the breakpoint on the symbol stops at `go`'s entry code, after which the program, the breakpoint deleted, runs to the end and prints `10000001`. Each of these holds when the label is moved by hand in `E.s` to follow the info label and `E.s` is assembled and linked, the info table's first byte in the first program then staying `0c` under `set breakpoint always-inserted on` and that program run alone still printing `500500`.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; gdb 15.1, lldb 18.1.3, `perf` 7.0.14, GNU binutils 2.42.
* **Affected.** x86-64 with tables next to code, since 9.2.1: shown on Linux with master, 9.6.7 and 9.14.1, and read in the code of every release from 9.2.1 to 9.14.1, only 9.6.7 and 9.14.1 of them run; i386, shown in assembly only, by `-S` of master's compiler through a libdir whose target description names i386, for a variant of `E.hs` on `Int#` that is not given here (`ncgX86` is `ncgX86_64`, so its assembly comes from the same `pprNatCmmDecl`: [lines 24--37][p1g]). As read in the code, no other NCG prints this label (#28262).

Optional:

* Operating System: Linux
* System Architecture: x86_64

[p1a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L78-136
[p1b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L106-110
[p1c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L124
[p1d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L179-187
[p1e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L119-121
[p1f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/CLabel.hs#L1607-1621
[p1g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86.hs#L24-37

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
