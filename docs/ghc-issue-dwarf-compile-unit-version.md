# GHC issue: NCG: under `-g`, the DWARF compile unit has a version 3 header, a DWARF 4 form and attribute and a DWARF 5 language code, so it conforms to no single DWARF version

Filed as GHC [#28289](https://gitlab.haskell.org/ghc/ghc/-/work_items/28289) on 2026-12-08. The body, as drafted for filing in the tracker's bug template under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph. Title as drafted, its length and the labels left to him: **NCG: under `-g`, the DWARF compile unit has a version 3 header, a DWARF 4 form and attribute and a DWARF 5 language code, so it conforms to no single DWARF version**. The body rests on a reading of master 80365b4371's code and history; on runs, on an x86-64 Linux host, of a compiler of master 56abdcf4b1's code, whose `GHC.CmmToAsm.Dwarf` modules equal 80365b4371's, natively and, for 64-bit PowerPC ELFv1 and 32-bit PowerPC Linux, through a libdir whose target description names the target, and of the releases 9.6.7, 9.8.4, 9.10.3, 9.12.4 and 9.14.1, with GNU binutils 2.42, GCC 13.3.0, gdb 15.1 and LLVM 18.1.3's `llvm-dwarfdump-18`; and on the DWARF version that LLVM 18's `llvm/BinaryFormat/Dwarf.def` gives each code, on section 7.5.4 and Figure 20 of DWARF 4, on section 1.5 and the attribute and language tables of DWARF 5 and on the forms and attributes that GCC 13.3.0's `gcc` and `g++` emit for `-gdwarf-3` and `-gdwarf-4`. A claim marked as read in the code was not shown by a run. The links pin 80365b4371. Tracker search 2026-12-07, issues and merge requests, all states, for `flag_present` and `stmt_list`: no hit; `linkage_name`'s hits are #28222, !16996 and the closed !2373 (procedure end addresses), and neither #28222's description nor the source comments of !16996 mention the unit's version; for `sec_offset`, `exprloc` and `debug_abbrev`, `sec_offset`'s hits are the closed #8830 and #2805, about other things, `exprloc` has none, and `debug_abbrev`'s are the closed #3889, about `configure`, and !16947. !16947, open, changes string forms in `pprAbbrevDecls` to `DW_FORM_strp` and leaves the version and the forms the body names as they are. #28127 and !17110 match `DWARF version`: their bullet on Note [Info Offset], live in both descriptions by 2026-12-08, when `flag_present` and `linkage_name` also hit both, sets the users' guide's "standard DWARF v4" against the version 3 headers, `DW_AT_linkage_name`, `DW_FORM_flag_present` and `DW_LANG_Haskell`, and !17110 rewords that sentence to name no version; neither names the forms of `DW_AT_stmt_list` and `DW_AT_frame_base` or calls the mixture a defect of the code. The body uses no placeholder.

Compile `M.hs` with `ghc -g -O0 -c -keep-s-files M.hs`, print the version of `M.o`'s compile unit with `readelf --debug-dump=info M.o | grep Version` and the abbreviations of `DW_AT_use_UTF8` and `DW_AT_linkage_name` with `readelf --debug-dump=abbrev M.o | grep -E 'DW_AT_(use_UTF8|linkage_name) '`:

```haskell
module M where

f :: Int -> Int
f x = x * 3 + 1
```

`readelf` shows version 3, though `DW_AT_use_UTF8` has the form `DW_FORM_flag_present` and the attribute `DW_AT_linkage_name` is present, both of which DWARF 4 introduced.

<details>

## Summary

Under `-g`, the NCG's compile unit in `.debug_info` has a header of DWARF version 3, but its abbreviations use an attribute and a form that DWARF 4 introduced, and the unit names its language by a DWARF 5 code; read as DWARF 4, some of its attributes have forms that DWARF 4 replaced. So the unit conforms to no single DWARF version. Master's users' guide, `docs/users_guide/debug-info.rst` ([lines 254--255][d6]), says that `-g` produces "standard DWARF v4" debugging information; #28127 lists that sentence among the guide's statements that contradict the code, and #28127 and !17110 treat the version only as a matter of documentation: their bullet sets that sentence against the version 3 headers and gives the DWARF 4 attribute and form and `DW_LANG_Haskell` as the reason to name no version, and !17110 rewords it accordingly.

**Where.** `compileUnitHeader` in `GHC.CmmToAsm.Dwarf` ([lines 107--118][d1]) prints `pprHalf 3`, commented `-- DWARF version`. `pprAbbrevDecls` in `GHC.CmmToAsm.Dwarf.Types` gives the subprograms the attribute `DW_AT_linkage_name` (0x6e) and gives their `DW_AT_frame_base` the form `DW_FORM_block1` ([lines 101--108][d2]), and gives the compile unit `DW_AT_use_UTF8` the form `DW_FORM_flag_present` (0x19) and, when the argument `haveDebugLine` holds (some block having a source tick and a position), `DW_AT_stmt_list` the form `DW_FORM_data4` ([lines 111--122][d3]). `pprDwarfInfoOpen` prints the language as `dW_LANG_Haskell` ([line 178][d4]), which is 0x18 ([lines 19--20][d5] of `GHC.CmmToAsm.Dwarf.Constants`).

**Versions.** LLVM 18's `llvm/BinaryFormat/Dwarf.def` gives a code the DWARF version that introduced it, as in `HANDLE_DW_FORM(0x19, flag_present, 4, DWARF)`:

* `DW_FORM_flag_present` and `DW_AT_linkage_name` are new in DWARF 4.
* `DW_FORM_sec_offset` (0x17) and `DW_FORM_exprloc` (0x18) are new in DWARF 4, replacing for `DW_AT_stmt_list` and `DW_AT_frame_base` the `DW_FORM_data4` and `DW_FORM_block1` that DWARF 3 allows. DWARF 4's own section 7.5.4 says of `DW_FORM_sec_offset`: "In DWARF V4 `DW_FORM_data4` and `DW_FORM_data8` are members of class constant in all cases. The new `DW_FORM_sec_offset` replaces their usage for the other classes." Its Figure 20 gives `DW_AT_stmt_list` the class lineptr and `DW_AT_frame_base` the classes exprloc and loclistptr. DWARF 5's section 1.5 lists `DW_FORM_sec_offset` among the changes from DWARF 3 to 4, as replacing `DW_FORM_data4` and `DW_FORM_data8` for section offsets, and its attribute table (Table 7.5) gives `DW_AT_stmt_list` the class lineptr and `DW_AT_frame_base` exprloc or loclist. For a C file `c.c` with a function, `gcc -gdwarf-3 -c c.c` gives `DW_AT_stmt_list` the form `DW_FORM_data4` and `DW_AT_frame_base` `DW_FORM_block1`, and `gcc -gdwarf-4 -c c.c` `DW_FORM_sec_offset` and `DW_FORM_exprloc`, as `readelf --debug-dump=abbrev c.o` shows; with `-gdwarf-3`, `gcc` gives the `DW_AT_external` of a function that is not `static` the form `DW_FORM_flag`, not `DW_FORM_flag_present`, and for a C++ file `p.cc` with a member function, `g++ -gdwarf-3 -c p.cc` does the same and puts the functions' mangled names in `DW_AT_MIPS_linkage_name`, not `DW_AT_linkage_name`, as `readelf --debug-dump=abbrev p.o` shows.
* `DW_LANG_Haskell`, 0x18, is a DWARF 5 code: DWARF 5's Table 7.17 marks it new in DWARF 5.

No effect was observed: readelf, gdb and `llvm-dwarfdump-18 --verify` report nothing of the mixture. DWARF 5's section 1.5 says that attributes in any of DWARF 4's new forms "cannot be read by DWARF Version 3 consumers because the consumer will not know how to skip over the unexpected form of data". `DW_FORM_flag_present` is such a form, and the unit's version, 3, marks the unit as one for DWARF Version 3 consumers.

## Steps to reproduce

`M.hs`:

```haskell
module M where

f :: Int -> Int
f x = x * 3 + 1
```

```
ghc -g -O0 -c -keep-s-files M.hs
readelf --debug-dump=info M.o | grep -E 'Version|DW_AT_(language|use_UTF8|stmt_list)'
readelf --debug-dump=abbrev M.o | grep -E 'DW_AT_(use_UTF8|stmt_list|linkage_name|frame_base) '
llvm-dwarfdump-18 --verify M.o | grep -E '^(error|warning):' | sort | uniq -c
```

```
   Version:       3
    <4f>   DW_AT_language    : 0x18	(Haskell)
    <6e>   DW_AT_use_UTF8    : 1
    <7e>   DW_AT_stmt_list   : 0
    DW_AT_use_UTF8     DW_FORM_flag_present
    DW_AT_stmt_list    DW_FORM_data4
    DW_AT_linkage_name DW_FORM_string
    DW_AT_frame_base   DW_FORM_block1
    DW_AT_linkage_name DW_FORM_string
    DW_AT_frame_base   DW_FORM_block1
      6 error: DIE address ranges are not contained in its parent's ranges:
      6 warning: DW_TAG_lexical_block has DW_CHILDREN_yes but DIE has no children:
```

These outputs are master 56abdcf4b1's: `<6e>` and `<7e>` follow `DW_AT_comp_dir`, so a run in another directory prints others, and with 9.14.1 the offsets from `<4f>` on and the block name in gdb's line below differ too. The verifier's errors are #28222 section 1.3, and its warnings are about valid DWARF; nothing it reports concerns the version or the forms. With the header's version alone made 4, the verifier adds an error for `DW_AT_stmt_list`'s form and none for `DW_AT_frame_base`'s:

```
sed 's/^\t\.short 3$/\t.short 4/' M.s > M4.s
gcc -c M4.s
llvm-dwarfdump-18 --verify M4.o | grep -E '^(error|warning):' | sort | uniq -c
```

```
      6 error: DIE address ranges are not contained in its parent's ranges:
      1 error: DIE has invalid DW_AT_stmt_list encoding:
      6 warning: DW_TAG_lexical_block has DW_CHILDREN_yes but DIE has no children:
```

`M4x.s` also gives `DW_AT_stmt_list` the form 0x17 (`DW_FORM_sec_offset`) in the compile unit's abbreviation and `DW_AT_frame_base` the form 0x18 (`DW_FORM_exprloc`) in both subprogram abbreviations. The verifier then reports as for `M.o`, and `cmp -l`, which prints byte numbers in decimal, counting from 1, and bytes in octal, shows that `.debug_info` differs from `M.o`'s in the version byte alone and `.debug_abbrev` in the three form codes:

```
sed -e 's/^\t\.short 3$/\t.short 4/' -e '/\.debug_abbrev/,/\.debug_info/{/^\t\.byte 16$/{n;s/^\t\.byte 6$/\t.byte 23/};/^\t\.byte 64$/{n;s/^\t\.byte 10$/\t.byte 24/}}' M.s > M4x.s
gcc -c M4x.s
llvm-dwarfdump-18 --verify M4x.o | grep -E '^(error|warning):' | sort | uniq -c
for o in M M4x; do objcopy --dump-section .debug_info=$o.info --dump-section .debug_abbrev=$o.abbrev $o.o $o.dummy.o; done
cmp -l M.info M4x.info; cmp -l M.abbrev M4x.abbrev
```

```
      6 error: DIE address ranges are not contained in its parent's ranges:
      6 warning: DW_TAG_lexical_block has DW_CHILDREN_yes but DIE has no children:
  5   3   4
19   6  27
36  12  30
53  12  30
```

`gdb -batch -nx -ex 'info line *0x12' M.o` prints `Line 4 of "M.hs" starts at address 0x10 <_blk_cAL+1> and ends at 0x19.`, and the same for `M4.o` and `M4x.o`.

## Expected behavior

The compile unit's header, forms and attributes conform to DWARF 4, the version that master's users' guide names at 80365b4371: `compileUnitHeader` prints version 4, and `pprAbbrevDecls` gives `DW_AT_stmt_list` the form `DW_FORM_sec_offset` and `DW_AT_frame_base` the form `DW_FORM_exprloc`, as in `M4x.s` above. As read in the code, the bytes of `.debug_info` stay as they are but for the version: on ELF `sectionOffset` prints `DW_AT_stmt_list`'s value as 4 bytes, the size of `DW_FORM_sec_offset` in 32-bit DWARF, and the subprogram's `pprByte 1` before `DW_OP_call_frame_cfa` ([lines 195--196][d7]) reads as the ULEB128 length of a `DW_FORM_exprloc`. `DW_LANG_Haskell` stays a DWARF 5 code in a version 4 unit; version 5 is the one version under which it conforms too, and a version 5 unit header (in `M4x.s`, `.short 5`, `.byte 1`, `.byte 8` and then the abbreviation offset) with the same forms and attributes draws no report from readelf, gdb or `llvm-dwarfdump-18 --verify` that `M4x.s` does not draw.

## Environment

* GHC version used: master 56abdcf4b1's code (version 10.1.20261130), whose `GHC.CmmToAsm.Dwarf` modules equal 80365b4371's, with GNU binutils 2.42, GCC 13.3.0, gdb 15.1 and LLVM 18.1.3.
* **Affected.** `-g` with the NCG, in each module that gets a `.debug_info` section, which `ncgDwarfEnabled` limits to ELF targets other than AArch64; of those, on 64-bit PowerPC ELFv1 and 32-bit PowerPC `-g` panics in `dwarfReturnRegNo` instead, which #11261 reports for 64-bit PowerPC.
* **Since.** The releases 9.6.7 to 9.14.1 give the same mixture. As read in the history, `DW_FORM_flag_present` came with 81ae26d3d1 (8.0.1), `DW_AT_linkage_name` with ad73370f67 (9.2.1) and `DW_LANG_Haskell` with the compile unit itself in cc481ec865 (7.10.1).

Optional:

* Operating System: Linux
* System Architecture: x86_64

[d1]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf.hs#L107-118
[d2]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L101-108
[d3]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L111-122
[d4]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L178
[d5]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf/Constants.hs#L19-20
[d6]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/docs/users_guide/debug-info.rst#L254-255
[d7]: https://gitlab.haskell.org/ghc/ghc/-/blob/80365b437132606818da34a77f6966217598361f/compiler/GHC/CmmToAsm/Dwarf/Types.hs#L195-196

/label ~"T::bug"
/label ~"NCG backend"
/label ~"llm-derived::reproducer"
/label ~"needs triage"
