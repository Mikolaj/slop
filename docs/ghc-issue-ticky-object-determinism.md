# GHC issue: `-fobject-determinism` objects differ between runs under `-ticky`, `-dtag-inference-checks`, `-finfo-table-map` or `-fllvm`, or with a C stub merged in

Filed as GHC [#28292](https://gitlab.haskell.org/ghc/ghc/-/work_items/28292) on 2026-12-08. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph with a reproducer and, from "## Summary" down, follows the tracker's bug template. Title as drafted, its length and the labels left to him: **`-fobject-determinism` objects differ between runs under `-ticky`, `-dtag-inference-checks`, `-finfo-table-map` or `-fllvm`, or with a C stub merged in**. The body rests on runs on x86-64 Linux of a compiler of master 56abdcf4b1's code and of the releases 9.10.3, 9.12.4 and 9.14.1, and on a reading of master's code and history; a claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1. Tracker search 2026-12-06, issues and merge requests, all states, for "ticky determinism", "ticky object-determinism", "ticky deterministic", "ticky unique", "ticky counter name", "ticky reproducible", `object-determinism`, "object determinism", `sdocPprDebug` and `emitTickyCounter`, and for `dtag-inference-checks`, "tag-inference-checks determinism", `TagCheck`, "tag inference determinism" and "Tag inference failed", and for "info-table-map determinism", "finfo-table-map object-determinism", "info table map deterministic", "IPE determinism", "IPE deterministic", "IPE unique", `convertInfoProvMap`, `detRenameIPEMap`, `tyString`, `ghc_tmp`, "Deterministic base name", "temporary file determinism", `STT_FILE`, "foreign export determinism" and "stub determinism": no report but #25269, which the body cites; #12935, !12680 and #25909 do not mention ticky in title, description or notes, #25273 is the like item for `-fcmm-thread-sanitizer` and section 2.1 of #28222 the one for `-g`, and #25224, closed by 9c354beba3 in 2024, reported a temporary `.c` file's name reaching objects and varying with the order of threads. Tracker search 2026-12-08, issues and merge requests, all states, for `object-determinism`, `fobject-determinism`, "ticky determinism", `ghc_tmp`, "info-table-map determinism", "temporary file", "llvm determinism", "hpc determinism", "reproducible builds", "deterministic object", "non-deterministic object" and "nondeterministic", and for issues created since 2026-12-05: no new report; it found #25274, closed by 64e876bc0a in 2024, which the body cites. The body uses no placeholder.

In a directory holding only `T.hs`, compile it twice with `ghc -c -fobject-determinism -ticky T.hs -o a.o` and `ghc -c -fobject-determinism -ticky T.hs -o b.o`, compare the objects with `cmp a.o b.o` and print the name of the function's counter in each with `strings -a -f a.o b.o | grep '(fun)'`:

```haskell
module T (f) where

f :: Int -> Int
f n = go n 0
  where
    go :: Int -> Int -> Int
    go 0 acc = acc
    go k acc = go (k - 1) (acc + k)
```

The two compilations have one source and the same flags, so `-fobject-determinism` should give equal objects, but `cmp` prints `a.o b.o differ: byte 41, line 1`, and `strings` shows `T.f{(x) v ruK} (fun)` in `a.o` but `T.f{(x) v r1} (fun)` in `b.o`.

<details>

## Summary

Under `-fobject-determinism -ticky`, two compilations of one source with the same flags can give different objects; without `-ticky` they gave identical ones in the runs, except where `-ticky-tag-checks` adds counters, `-dtag-inference-checks` adds tag checks, `-finfo-table-map` adds an info table map or a C stub is merged into the object, or, in `--make` builds, `-fllvm` compiles through a temporary `.ll` file. The counters' names, the checks' messages and the map's type strings that mention a free type variable carry uniques, as the names of `-ticky`'s counters do. With `-fllvm`, the `-ticky` pairs of the Steps and the `--make` pair with `-O -dtag-inference-checks` differ too. A merged C stub, as under `-finfo-table-map`, can make objects differ by another cause, not uniques: the names of temporary files reach the object's ELF FILE symbols, the symbol-table entries that name an input file, and these names differ between `--make` builds that compile different modules and between reruns of one `--make -j2` command. The string that names a ticky counter carries the unique of the counter's binder and, for a counter nested in another, of the enclosing binder; uniques vary between compilations, and the renaming that `-fobject-determinism` adds does not reach the string. In both `-ticky` pairs of objects of the Steps, `.text` and `.rela.text` are identical and `.rodata.str`, which holds the strings, differs; `.rela.data` and `.symtab`, which hold offsets into it, differ too in the first pair, where the strings differ in length.

**Where.** `emitTickyCounter` in `GHC.StgToCmm.Ticky` builds a counter's name from `pprTickyName` of the binder and, for a counter nested in another, `ppr (nameUnique pname)` of the enclosing binder ([lines 324--339][t1]), and renders it with `defaultSDocContext {sdocPprDebug = True}` into a string literal ([lines 370--371][t2]). With `sdocPprDebug` set, `pprExternal`, `pprInternal` and `pprSystem` in `GHC.Types.Name` print a name's unique ([lines 868--872][t3], [lines 884--898][t4]), external names included. `-fobject-determinism` runs `detRenameCmmGroup` on the Cmm that `StgToCmm` yields ([lines 95--101][t5]), after the string is rendered. That pass renames only "non-external" uniques (Note [Renaming uniques deterministically], [lines 44--47][t6]), and passes a `CmmString`, the form `newStringCLit` emits, through unchanged ([line 164][t7]).

Note [Unique Determinism] says that the order of allocated uniques is not stable across rebuilds, mainly because typechecking interface files pulls uniques from the supply and the interface file of the module being compiled may or may not exist ([lines 445--448][t8]). In the runs below the uniques change with whether that file exists from an earlier compilation and, for a reason not traced, with whether `ghc --make` compiled another module first in the same session. They also change between reruns of one command: in a set of twelve reruns on one CPU of `ghc --make -j2 -fobject-determinism -ticky -outputdir oN A.hs T.hs`, each with its own `N`, the `T.o` held several different names of `f`'s counter, and in a set with `-O -dtag-inference-checks` in place of `-ticky` several different texts of the first tag-check message in `T.o`.

**Documentation.** The users' guide entry of `-fobject-determinism` says that the flag's renaming pass "renames all Uniques deterministically" and that the flag "guarantees deterministic objects" ([lines 1072--1075][t9]), Note [Unique Determinism and code generation] says "we also guarantee bit-for-bit identical binaries (when -fobject-determinism is given)" ([lines 466--468][t10]), and Note [Object determinism] in `GHC.StgToCmm` says "Object determinism means that GHC, for the same exact input, produces, deterministically, byte-for-byte identical objects (.o files, executables, libraries...) on separate multi-threaded runs" ([lines 152--154][t31]). None of the three names an exception.

**Other ticky flags.** `-ticky-LNE` and `-ticky-dyn-thunk` add, with `-ticky`, counters for let-no-escape bindings and for dynamic thunks and constructor allocations, named by internal binders the same way. With `-ticky -ticky-LNE` in place of `-ticky` in the `--make` pair of the Steps, `strings -a` shows `go{v tGR} (T) (LNE) in ruK` in `o1/T.o` and `go{v tHX} (T) (LNE) in rBc` in `o2/T.o`, so internal uniques vary too, and with `-ticky -ticky-dyn-thunk` the uniques in the names of the thunk and constructor counters differ likewise. `-ticky-allocd` adds no counter in the runs. Each of these three flags without `-ticky` gives identical objects in the runs, `emitTickyCounter` acting only under `ifTicky`. `-ticky-tag-checks` needs no `-ticky`: as read in the code, it adds a counter wherever `cgIdApp` takes the call method `InferedReturnIt` ([lines 1059--1068][t13]), that is, at the return of a binder of thunk or unknown form that tag inference inferred tagged ([lines 553--559][t15], [lines 592--603][t16]); the counter is named with `stgToCmmContext` ([lines 432--446][t11]), a dump style ([line 28][t12]) in which, without `-dsuppress-uniques`, `pprInternal` and `pprSystem` print an internal name's unique ([lines 884--898][t4]). The users' guide entry of `-ticky-tag-checks` shows such a name with a unique, `u10_s98c (Main) at nofib/spectral/simple/Main.hs:677:1 in u10` ([lines 1884--1886][t14]). With `-O -ticky-tag-checks` in place of `-ticky` in the `--make` pair of the Steps, `strings -a` shows the counters `ds_tHL (T) at T.hs:7:5 in ds` and `acc_tHM (T) at T.hs:7:5 in acc` in `o1/T.o` and `ds_tIQ (T) at T.hs:7:5 in ds` and `acc_tIR (T) at T.hs:7:5 in acc` in `o2/T.o`, which differ in `.rodata.str`; `-O` alone gives identical objects, and `-ticky-tag-checks` without `-O` gives no counter for this module.

**Tag inference checks.** `-dtag-inference-checks` needs no `-ticky` either, and adds tag checks to this module under `-O` only. For each check, `emitTagAssertion` in `GHC.StgToCmm.TagCheck` passes its message to `emitBarf`, which puts the message in a `CmmString` with `newStringCLit` and passes the string's label to a call of the RTS's `sbarf` ([lines 82--97][t17], [lines 186--191][t18]); `detRenameCmmGroup` passes a `CmmString` through unchanged ([line 164][t7]). Every caller of `emitTagAssertion` renders the message with `showPprUnsafe`, `checkFunctionArgTags` and `cgIdApp` among them ([lines 46--54][t19], [lines 1071--1075][t20]), and `showPprUnsafe` renders with `defaultSDocContext` ([lines 689--690][t21]), whose style is a dump style ([lines 468--470][t22]), so internal names print with their uniques ([lines 884--898][t4]). The message of `cgIdApp` also holds `pdoc platform fun`; a local register in it prints with its unique in any style unless `sdocSuppressUniques` is set ([lines 139--151][t23]). With `-O -dtag-inference-checks` in place of `-ticky` in the `--make` pair of the Steps, `strings -a` shows, among four such messages, `Tag inference failed on:TagCheck failed - Argument to local function:f_go ds_tHL` and `Tag inference failed on:TagCheck failed on entry in T - value:ds_tHL _tHL::P64` in `o1/T.o`, and the same with `ds_tIQ` and `_tIQ` in `o2/T.o`, the two objects differing in `.rodata.str` alone; `-O` alone gives identical objects. The one-shot pair of the Steps gives identical objects with `-O -dtag-inference-checks` in place of `-ticky`.

**Info table map.** #25269 reports that objects differ under `-fobject-determinism -finfo-table-map`, with no reproducer or cause. For a closure that has an entry in the info table map's closure map, `convertInfoProvMap` in `GHC.StgToCmm.Utils` renders the closure's type with `defaultSDocContext` ([lines 694--699][t24]), whose style is a dump style ([lines 468--470][t22]), so a type variable free in the type prints with its unique and a bound one without ([lines 101--105][t30], [lines 884--898][t4]): the `.ipe` section of `a.o` of the Steps for `M.hs` holds `forall a b. (a -> b) -> a -> [b]` and `b_awv`. Under `-fobject-determinism`, `detRenameIPEMap` renames the names of the closures in the map after the Cmm pipeline and passes each closure's type through unchanged ([lines 265--279][t25], [lines 996--1004][t26]). In the Steps for `M.hs`, `a.o` and `b.o` differ in `.ipe` alone, in the type string `b_awv` against `b_aww`.

**Temporary file names.** A second cause differs from the rest of this issue: the objects differ by the names of temporary files, which reach their FILE symbols (in `.strtab`), and not by a unique in a string that `StgToCmm` renders. It affects a module whose object is merged with a C stub, whether or not the stub is the info table map's, and, under `-fllvm`, any module. The C stub that registers the info table map ([lines 404--417][t27]) is compiled from a temporary `.c` file, and `runMergeForeign` copies the module's object to a temporary `.o` file and merges the copy and the stub's object into the module's object with `ld -r`, through `joinObjectFiles` ([lines 167--180][t28]). On master, the merged object of `M.hs` has a FILE symbol naming the stub's `.c` file and another naming the copy. Note [Deterministic base name] says that the prefixes of these names "are drawn from a counter shared by all TmpFs forked from the same parent, in whatever order threads happen to fork them, so temporary file names are NOT stable from one run to the next: nothing that affects compilation output may depend on the name of a temporary file" ([lines 407--410][t29]). The one-shot pair of `M.hs` gives the same names, and the `--make` pair different ones; with `-finfo-table-map` in place of `-ticky` in the `--make` pair of the Steps for `T.hs`, the two `T.o` differ in `.strtab` alone, by the names of temporary files. Repeated runs of `ghc --make -j2 -fobject-determinism -finfo-table-map -outputdir oN A.hs M.hs`, each with its own `N`, gave `M.o` that differ between runs in the type strings or in the FILE symbols or in both; the same runs without `-finfo-table-map`, and with it but without `-j2`, gave identical ones. #25224, closed by 9c354beba3 in 2024, reported a temporary `.c` file's name reaching objects and varying with the order of threads. A module with a `foreign export`, a `foreign import ccall "wrapper"` or a `foreign import capi`, or one compiled with `-fhpc`, whose stub is merged the same way, gives in the `--make` pair without `-finfo-table-map` two objects that differ in `.strtab` alone, by the names of temporary files. With `-fllvm` (LLVM 18's `opt-18`, `llc-18` and `clang-18`) and no other flag, the `--make` pairs differ only in `.strtab`, by the FILE symbols that name the temporary `.ll` files, though #25274, closed by 64e876bc0a in 2024, tracked object determinism under `-fllvm`; `-finfo-table-map` is off under `-fllvm` (#26435).

## Steps to reproduce

`T.hs`:

```haskell
module T (f) where

f :: Int -> Int
f n = go n 0
  where
    go :: Int -> Int -> Int
    go 0 acc = acc
    go k acc = go (k - 1) (acc + k)
```

In a directory holding only `T.hs`:

```
ghc -c -fobject-determinism -ticky T.hs -o a.o
ghc -c -fobject-determinism -ticky T.hs -o b.o
cmp a.o b.o
strings -a -f a.o b.o | grep '(fun)'
```

```
a.o b.o differ: byte 41, line 1
a.o: T.f{(x) v ruK} (fun)
b.o: T.f{(x) v r1} (fun)
```

The first compilation finds no `T.hi`, the second the one the first wrote: each further compilation gives an object equal to `b.o`, and each one after `rm T.hi` an object equal to `a.o`. Without `-ticky`, `cmp` prints nothing, with `rm T.hi` between the two `ghc` commands or without it. Likewise, with this `A.hs`, a module that `T` does not import, `ghc --make -fobject-determinism -ticky -outputdir o1 T.hs` and `ghc --make -fobject-determinism -ticky -outputdir o2 A.hs T.hs` leave `o1/T.o` with `T.f{(x) v ruK} (fun)` and `o2/T.o` with `T.f{(x) v rBc} (fun)`, and without `-ticky` the two `T.o` are identical:

```haskell
module A where

h :: Int -> Int
h x = x * 2
```

For `-finfo-table-map`, `M.hs`:

```haskell
module M (f, T (..)) where

data T = T

f :: (a -> b) -> a -> [b]
f k x = [k x]
```

In a directory holding only `M.hs` and `A.hs`:

```
ghc -c -fobject-determinism -finfo-table-map M.hs -o a.o
ghc -c -fobject-determinism -finfo-table-map M.hs -o b.o
cmp a.o b.o
strings -a -f a.o b.o | grep b_a
```

```
a.o b.o differ: byte 420, line 1
a.o: b_awv
b.o: b_aww
```

Then `ghc --make -fobject-determinism -finfo-table-map -outputdir o1 M.hs` and `ghc --make -fobject-determinism -finfo-table-map -outputdir o2 A.hs M.hs` leave `o1/M.o` with `b_awv` and `o2/M.o` with `b_aBm`, and `nm -a -A o1/M.o o2/M.o | grep ghc_tmp` prints `o1/M.o:0000000000000000 a ghc_tmp_10_2.c`, `o1/M.o:0000000000000000 a ghc_tmp_10_5.o`, `o2/M.o:0000000000000000 a ghc_tmp_13_1.c` and `o2/M.o:0000000000000000 a ghc_tmp_13_4.o`. Without `-finfo-table-map` both pairs give identical objects.

## Expected behavior

`cmp` prints nothing with `-ticky` and with `-finfo-table-map`, as without them, and the `--make` pairs give identical objects with `-ticky`, with `-O -dtag-inference-checks` and with `-finfo-table-map`: under `-fobject-determinism` no ticky counter's name, no tag check's message and no type string of the info table map carries a unique that varies between compilations of one source with the same flags, and no object depends on the name of a temporary file.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), built for x86-64 Linux. 9.10.3 rejects `-fobject-determinism` as an unrecognised flag; as read in the history, 9.12.1 is the first release with it (3bbe4af48c). On the releases 9.12.4 and 9.14.1 the same commands make `cmp` report a difference and print the counter's name without the `(x)` and with other uniques (9.14.1: `T.f{v rhj} (fun)` for `a.o`, then `T.f{v r1} (fun)` for `b.o`); without `-ticky` the objects are identical. With master's compiler and `-B` of a libdir whose `default.target` names AArch64, RISC-V 64 or LoongArch 64, the two compilations with `-S` in place of `-c` and `a.s` and `b.s` in place of `a.o` and `b.o` leave `.string "T.f{(x) v ruK} (fun)"` in `a.s` and `.string "T.f{(x) v r1} (fun)"` in `b.s`, and without `-ticky` the two assemblies are identical; nothing was assembled for these targets. With `-O -dtag-inference-checks` the `--make` pair gives differing `T.o` on 9.12.4 and 9.14.1 too (9.14.1: `f_go ds_sR0` against `f_go ds_sSf`), and `-O` alone identical ones. `--make` refuses `-S`, so for AArch64, RISC-V 64 and LoongArch 64 the same libdirs take the one-shot pair of the Steps with `-S` and `-O -dtag-inference-checks` in place of `-c` and `-ticky`, and `-dinitial-unique=16777215 -dunique-increment=-1` added to the second command: `a.s` and `b.s` differ in the `.string` lines of the tag-check messages alone, and without `-dtag-inference-checks` the seeds change nothing. With `-finfo-table-map` the one-shot and `--make` pairs of `M.hs` give differing `M.o` on 9.12.4 and 9.14.1 too (9.14.1: `b_aAF` against `b_aAG` in the one-shot pair), and without it identical ones. On these releases the merged object has a FILE symbol for the stub's temporary `.c` file alone, and the `--make` pair of `T.hs` with `-finfo-table-map` gives `T.o` that differ in that name, as reruns of the `-j2` command of `M.hs` can, though both releases carry 9c354beba3. Through libdirs whose `default.target` names Darwin x86-64 or Darwin AArch64, the one-shot pairs with `-S` give `a.s` and `b.s` that differ, with `-ticky`, in the counter's `.string` line alone, with `-O -dtag-inference-checks` and the seeds above, in the tag-check messages alone, and with `-finfo-table-map`, for `M.hs`, in one `.string` line, `b_awv` against `b_aww`; Windows x86-64 gives the same for `-ticky` and the tag checks and no pair with `-finfo-table-map`, the assembly of its stub failing on this host (`as: unrecognized option '-mbig-obj'`).

Optional:

* Operating System: Linux
* System Architecture: x86_64

[t1]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Ticky.hs#L324-339
[t2]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Ticky.hs#L370-371
[t3]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Types/Name.hs#L868-872
[t4]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Types/Name.hs#L884-898
[t5]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm.hs#L95-101
[t6]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/UniqueRenamer.hs#L44-47
[t7]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/UniqueRenamer.hs#L164
[t8]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Types/Unique.hs#L445-448
[t9]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/using-optimisation.rst#L1072-1075
[t10]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Types/Unique.hs#L466-468
[t11]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Ticky.hs#L432-446
[t12]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Config/StgToCmm.hs#L28
[t13]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Expr.hs#L1059-1068
[t14]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/docs/users_guide/profiling.rst#L1884-1886
[t15]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Closure.hs#L553-559
[t16]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Closure.hs#L592-603
[t17]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/TagCheck.hs#L82-97
[t18]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Utils.hs#L186-191
[t19]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/TagCheck.hs#L46-54
[t20]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Expr.hs#L1071-1075
[t21]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Utils/Outputable.hs#L689-690
[t22]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Utils/Outputable.hs#L468-470
[t23]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/Reg.hs#L139-151
[t24]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Utils.hs#L694-699
[t25]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Cmm/UniqueRenamer.hs#L265-279
[t26]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Main/Compile.hs#L996-1004
[t27]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/CodeOutput.hs#L404-417
[t28]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Pipeline/Execute.hs#L167-180
[t29]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Utils/TmpFs.hs#L407-410
[t30]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Core/TyCo/Ppr.hs#L101-105
[t31]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm.hs#L152-154

/label ~"T::bug"
/label ~"determinism"
/label ~"ticky ticky"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
