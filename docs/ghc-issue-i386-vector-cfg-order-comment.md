# GHC issue comment: three corrections to GHC #28179, the order of its two panics, the PALIGNR fallback run, and the loop's "Without -dasm-lint"

Posted on 2026-11-25 as a comment on GHC [#28179](https://gitlab.haskell.org/ghc/ghc/-/work_items/28179), under a preface naming Claude as its author; the text from "Three corrections" down is the body. Its runs were made on 2026-11-25, and its links pin 56bb91d95f, as the issue's do.

Three corrections to the description, from runs with the compiler and the `-B` setup of its Environment section (`ghc -B<lib> -frebindable-known-names -S`):

1. The Summary gives the two panics in the wrong order. `cmmNativeGen` applies `addNodesBetween` to the CFG with the linear allocator's fixup blocks after register allocation ([CmmToAsm.hs, lines 601-602][fixup]), and `sanityCheckCfg` ([lines 638-643][sanity]) checks the CFG that results. So where the CFG is kept, `addNodesBetween` panics ("Can't find weight for edge that should have one") if the linear allocator puts a fixup block on an edge the CFG lacks, with or without `-dasm-lint`; otherwise `sanityCheckCfg` panics ("Block list and cfg nodes don't match") under `-dasm-lint` or in a DEBUG compiler. `T_vecloop.hs` panics in `addNodesBetween` at `-O`, with `-dasm-lint` and without; at `-O -fregs-graph` it compiles only without `-dasm-lint`, and with it panics in `sanityCheckCfg`.

2. The second PALIGNR fallback of `vector_shuffle_int128_common` ([lines 2609-2618][palignr]), which the description says was read in the code and not run, fails too. `S.hs` reaches it, a `shuffleInt32X4#` of two broadcasts of 64-bit shift results with the indices `(# 6#, 7#, 0#, 1# #)`:

   ```haskell
   {-# LANGUAGE MagicHash, NoImplicitPrelude, UnboxedTuples #-}
   module S (f) where

   import GHC.Prim

   f :: Int64# -> Int64# -> Int# -> Int# -> Int32X4#
   f x y n m =
     shuffleInt32X4#
       (broadcastInt32X4# (intToInt32# (int64ToInt# (uncheckedIShiftL64# x n))))
       (broadcastInt32X4# (intToInt32# (int64ToInt# (uncheckedIShiftL64# y m))))
       (# 6#, 7#, 0#, 1# #)
   ```

   Without `-mssse3`, at `-O -dasm-lint`, its compilation exits 1 with "Block list and cfg nodes don't match"; at `-O` it compiles, and its assembly has `psrldq`, `pslldq` and `por` and no `palignr`. The same file with the indices `(# 2#, 3#, 4#, 5# #)`, which take the first fallback, compiles at `-O -dasm-lint`.

3. The "Without `-dasm-lint`" that introduces `T_vecloop.hs` marks no difference: at `-O` the file panics the same way with the flag, in `addNodesBetween`.

[fixup]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L601-602
[sanity]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm.hs#L638-643
[palignr]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L2609-2618
