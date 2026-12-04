# GHC issue: `-fexpose-internal-symbols` is implied by `-g3` and above, not by `-g` and `-g2` as documented, and only the x86 and x86-64 NCG acts on it

Filed as GHC [#28262](https://gitlab.haskell.org/ghc/ghc/-/work_items/28262) on 2026-12-04. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; from "## Summary" down it follows the tracker's bug template. Title as drafted, its length and the labels left to him: **`-fexpose-internal-symbols` is implied by `-g3` and above, not by `-g` and `-g2` as documented, and only the x86 and x86-64 NCG acts on it**. The body rests on a reading of master 56abdcf4b1's code and history and on runs of a compiler of master's code on an x86-64 host, for x86-64 and, by libdirs whose target description names AArch64, RISC-V 64, LoongArch 64 or 64-bit PowerPC ELFv2 in place of x86-64, for those targets, their assembly assembled and listed (for LoongArch 64 also linked) by each target's GNU binutils 2.42, and on runs for x86-64 of the releases 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 and of `perf` on programs that master's compiler built; a claim marked as read in the code was not shown by a run, except that the wasm32 symbol was also seen in the `-S` output of a libdir naming wasm32 with x86-64's 64-bit word, which does not assemble. The links pin 56abdcf4b1. Tracker search 2026-12-03, issues and merge requests, all states, for `setDebugLevel`, `expose-internal-symbols`, "expose internal symbols", `ExposeInternalSymbols`, "internal symbols", "local symbols", "g2 implies", "internal symbols aarch64", "internal symbols riscv", `ppInternalProcLabel`, `pprExposedInternalProcLabel`, "perf symbols aarch64" and "perf report aarch64": no report; #28127 lists the documentation, !2378 and !2380 are the flag's own merge requests, and #15501 and #27909, on perf's unknown addresses and on ELF and MachO symbol information, are other items. A second search, 2026-12-04, same scope, for "implied by -g2", "local symbols for module-internal", "perf annotate aarch64 haskell symbols" and "NCG internal symbol table", found no report either; the further items on the flag are !3700, closed and not merged, the third approach (C) to #17605, which names symbols without their module, and #28128, which lists the users' guide entries of `-g` and of the flag among what an owner of the NCG finds on master in part. The body uses no placeholder. #28127's bullets 54 and 56, MR 16995's description and the first commit of wip/ncg-comment-fixes and wip/ncg-notes (its message's items 54 and 56 and the users' guide entries of `-g` and `-fexpose-internal-symbols`) cite it by its number, as `ISSUE 28262` in the commit message.

On x86-64, compile `E.hs` with `ghc -S -O -g -fforce-recomp E.hs -o E.s`, assemble it with `as E.s -o E.o` and look for a symbol for `go`'s internal worker `$wgo` with `nm E.o | grep zdwgo`, then do the same with `-g3` in place of `-g`:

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

The commands print nothing under `-g`, though the users' guide says that `-g` implies `-fexpose-internal-symbols`; under `-g3`, which does imply it, they print `0000000000000000 t _E_zdwgo_rHH_entry`.

<details>

## Summary

`-fexpose-internal-symbols` asks GHC for a local symbol for each procedure internal to a module, for `perf` and other tools that name code by the symbol table. The users' guide says that `-g2` and above imply it, but only `-g3` and above do: `-g`, which is `-g2`, does not. And, as read in the code, only the native code generator (NCG) for x86 and x86-64 acts on the flag: for AArch64, RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2 the flag, and `-g3` with it, adds no symbol for such a procedure. The runs below show the first defect on x86-64 and the second for those four targets.

**Where.** `setDebugLevel` in `GHC.Driver.Session` ([lines 3033--3040][x1a]) sets `Opt_ExposeInternalSymbols` only where `n > 2`, `n` being the debug level. `pprNatCmmDecl` in `GHC.CmmToAsm.X86.Ppr` calls `pprExposedInternalProcLabel` ([lines 108--110][x1b]), which tests `ncgExposeInternalSymbols` and prints the label that `ppInternalProcLabel` in `GHC.Cmm.CLabel` returns ([lines 140--147][x1c]); `ppInternalProcLabel` ([lines 1626--1639][x1d]) tests no flag. As read in the code, no other module reads `ncgExposeInternalSymbols` or calls `ppInternalProcLabel`, so the AArch64, PowerPC, RISC-V 64, LoongArch 64 and wasm32 NCGs emit no such label.

**What goes wrong.** On x86-64, with `M.hs` holding `import E (f)` and `main = print (f 1000000000)`, the commands `ghc -O -g E.hs M.hs -o m`, `perf record ./m` and `perf report --stdio --sort symbol` (perf 7.0.14) list nearly all samples, which fall in `$wgo`, as three unresolved addresses under `-g` and `-g2`, and as `_E_zdwgo_rHH_entry` under `-g3` and with `-fexpose-internal-symbols`.

584058ddff (in 9.2.1), titled "Enable -fexpose-internal-symbols when debug level >=2", added both users' guide sentences that say level 2 implies the flag and, with them, the guard `n > 2`, which contradicts them and the title. c6264a2d65 ("codeGen: Produce local symbols for module-internal functions", also in 9.2.1) added the flag, with its users' guide entry and Note [Internal proc labels], and printed the label in `GHC.CmmToAsm.X86.Ppr` alone, though the PowerPC and SPARC NCGs existed then; the AArch64, RISC-V 64 and LoongArch 64 NCGs came later without it. As read in the history and the tree (`git log -S` and `--grep` on master and `git grep` at 56abdcf4b1, for the names of the flag and of the two functions), no commit message, comment or document limits the flag to a target; the sentence "Currently only DWARF debug information is supported on x86-64 and i386." of the `-g` entry is about the debug information. Nothing in the description or the notes of !2380, the merge request both commits came from, limits it to one either.

As read in the code, the wasm32 NCG gives an internal function a local symbol whatever the flag, named by its unique and a suffix, without module or name (`symNameFromCLabel` and `symVisibilityFromCLabel`, [lines 83--99][x1i]). The `-S` output of `E.hs` through a libdir naming wasm32 agrees: it defines `rHH_entry` for `$wgo` with no `.globl`, with and without the flag (that libdir keeps x86-64's 64-bit word, so the output does not assemble). GNU as 2.42 for LoongArch keeps `$wgo`'s assembler-local label `.LrHH_info`, which has neither `$wgo`'s module nor its name, in the symbol table, with and without the flag; GNU ld 2.42 drops it from an executable linked from that object and a stub object defining the object's undefined symbols. GNU as for the other three targets run does not keep it.

**Documentation.** The `-g` entry of the users' guide, in `docs/users_guide/debug-info.rst`, says in its `:implies:` field that `-g` implies `-fexpose-internal-symbols` "when `<n>` >= 2" ([line 17][x1e]; the angle brackets are U+27E8 and U+27E9 there). The entry of `-fexpose-internal-symbols` in `docs/users_guide/phases.rst` ([lines 837--849][x1f]) says "Request that GHC emits verbose symbol tables which include local symbols for module-internal functions. [...] This is implied by :ghc-flag:`-g2 <-g>` and above.", and its short description is "Produce symbols for all functions, including internal functions." Note [Internal proc labels] in `GHC.Cmm.CLabel` ([lines 1607--1625][x1g]) says "we provide the (enabled by default) -fexpose-all-symbols flag which causes GHC to produce symbols even for symbols with are internal to a module". Neither that entry, its short description nor the Note names a target. The haddock of `ppInternalProcLabel` below the Note says "Generate a label for a procedure internal to a module (if 'Opt_ExposeAllSymbols' is enabled).", but `ppInternalProcLabel` returns the label for every `IdLabel` of an internal name: its only caller, `pprExposedInternalProcLabel`, tests the flag. #28127 lists the entries and the haddock as its bullets 54 and 56, and the Note's flag name and "(enabled by default)" as its bullet 51.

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

On x86-64:

```
for g in -g -g2 -g3 -fexpose-internal-symbols; do
  echo "== $g"
  ghc -S -O $g -fforce-recomp E.hs -o E.s
  as E.s -o E.o
  nm E.o | grep zdwgo
done
```

```
== -g
== -g2
== -g3
0000000000000000 t _E_zdwgo_rHH_entry
== -fexpose-internal-symbols
0000000000000000 t _E_zdwgo_rHH_entry
```

With a compiler for aarch64-linux-gnu:

```
ghc -S -O -fforce-recomp E.hs -o a.s
ghc -S -O -fexpose-internal-symbols -fforce-recomp E.hs -o b.s
cmp a.s b.s && echo identical
ghc -S -O -g3 -fforce-recomp E.hs -o c.s
aarch64-linux-gnu-as b.s -o b.o
aarch64-linux-gnu-as c.s -o c.o
aarch64-linux-gnu-nm b.o c.o | grep -c zdwgo
```

```
identical
0
```

The commands print the same two lines for riscv64-linux-gnu, loongarch64-linux-gnu and powerpc64le-linux-gnu (64-bit PowerPC ELFv2), with a compiler for that target and `aarch64-linux-gnu` replaced by its name in `as` and `nm`. `$wgo`'s code is in each target's assembly under the label `.LrHH_info`, the libdirs having `tgtTablesNextToCode = True`; for powerpc64le with `False`, [`configure`'s default for 64-bit PowerPC][x1h], the code is under `.LrHH_entry` and the commands print the same two lines.

## Expected behavior

`-g` and `-g2` imply `-fexpose-internal-symbols`, as 584058ddff's title and the users' guide say, so that the x86-64 commands print `0000000000000000 t _E_zdwgo_rHH_entry` under `-g` and `-g2` too. On every NCG target the flag gives `$wgo` a local symbol with its module and name, as on x86-64, so that the AArch64 commands print 2 in place of 0 and do not print `identical`. For whichever of these two behaviors GHC does not provide, the users' guide entries and the Note state the behavior it does provide: which levels imply the flag, or on which targets it acts.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux; for AArch64, RISC-V 64, LoongArch 64 and 64-bit PowerPC ELFv2 the same build was run with `-S` and with `-B` pointing at a libdir whose target description names the target; GNU binutils 2.42.
* **Affected.** `-g` and `-g2`: x86 and x86-64, the targets on which the flag acts; shown on x86-64 with master and with the releases 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1 (each release prints a unique of its own in place of `rHH`), read in the code for i386. The flag and `-g3`: every NCG target but x86 and x86-64; shown with master for the four targets above, read in the code for 32-bit PowerPC and for wasm32. Both since 9.2.1, or since 9.6.1 for wasm32, 9.12.1 for RISC-V 64 and 9.14.1 for LoongArch 64, the first releases with their NCGs, as read in the code of each release tag from 9.2.1 to 9.14.1; the releases before 9.6.7 were not run. The flag adds one local symbol: on x86-64 at `-O` only the sizes of `.symtab` and `.strtab` differ with it, `.text` and `.data` are identical, no relocation names the label and the relocations differ only in the indexes of global symbols, each shifted by one. The effect on `perf` was shown for x86-64 only.

Optional:

* Operating System: Linux
* System Architecture: x86_64

[x1a]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Session.hs#L3033-3040
[x1b]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L108-110
[x1c]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/X86/Ppr.hs#L140-147
[x1d]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/CLabel.hs#L1626-1639
[x1e]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/debug-info.rst#L17
[x1f]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/phases.rst#L837-849
[x1g]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/CLabel.hs#L1607-1625
[x1h]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/m4/ghc_tables_next_to_code.m4#L20-21
[x1i]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/Wasm/FromCmm.hs#L83-99

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
