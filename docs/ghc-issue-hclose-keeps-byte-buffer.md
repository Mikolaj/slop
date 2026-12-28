# GHC issue: `hClose` leaves a byte buffer of 8 KB reachable from the closed handle

Filed as GHC [#28375](https://gitlab.haskell.org/ghc/ghc/-/work_items/28375) by 2026-12-28. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; its title as drafted is the one above and its links pin 59058fbf27. The tracker was searched on 2026-12-27, by its API, for `haLastDecode` (no hit), `hClose_handle_` (GHC [#4968](https://gitlab.haskell.org/ghc/ghc/-/work_items/4968) and GHC [#3128](https://gitlab.haskell.org/ghc/ghc/-/work_items/3128), both closed, on other matters), "hClose buffer" and "closed handle", the hits judged by their titles: no report. A second search that day, by `hClose`, "handle leak", "handle buffer" and a dozen more terms, in the comments too, found no report either. The nearest are GHC [#1461](https://gitlab.haskell.org/ghc/ghc/-/work_items/1461) (closed), for which `hClose` was made to free the buffer in 2007, and GHC [#28060](https://gitlab.haskell.org/ghc/ghc/-/work_items/28060).

Compile `H.hs` with `ghc -O -rtsopts H.hs` and run `./H +RTS -M20m`:

```haskell
import Control.Monad
import System.IO

main :: IO ()
main = do
  handles <- replicateM 4000 $
    withFile "H.out" WriteMode $ \h -> h <$ hPutStrLn h "a line"
  mapM_ hIsOpen handles
```

It ends with `Heap exhausted`, where it should end normally: a closed handle needs no buffer, but each of the 4000 closed handles still refers to a byte buffer of 8 KB.

<details>

## Summary

As read in the code, [`hClose_handle_`][1] puts empty buffers in place of the buffers of the handle, but does not change the field `haLastDecode`, which refers to a byte buffer too: in `H` to the one that [`mkHandleMVar`][2] puts there, after a read to the one from before the last decoding. The byte buffer of a file has [8 KB][3], and it stays live while the closed handle is reachable or its finalizer has yet to run (#28060 is about the delay of finalizers). As read in the history, the defect dates from 7b067f2d08 ("Rewrite of the IO library, including Unicode support", 2009). The buffer was freed before: in 2007, for #1461, 74859e7c25 made `hClose` replace it with an empty one.

A possible fix is one more line in `hClose_handle_`, `writeIORef haLastDecode (errorWithoutStackTrace "last_decode")`, with the error value that [`hSetEncoding`][4] puts there too: the only function that takes a value from the field, [`flushCharReadBuffer`][5], returns before it does so when the character buffer is empty, as `hClose` leaves it. It was built and tested not on master alone but on a branch over master 37ad471050 with other changes to the compiler and the RTS: `H` ends normally, and the tests of `base`, `ghc-internal`, `directory` and `file-io` gave the expected results in the ways `normal`, `optasm` and `threaded1`, except `T21336a`, which is marked fragile and failed without the fix as well.

## Steps to reproduce

`ghc -O -rtsopts H.hs && ./H +RTS -M20m` ends with `Heap exhausted` (exit code 251) with this `H.hs`:

```haskell
import Control.Monad
import System.IO

main :: IO ()
main = do
  handles <- replicateM 4000 $
    withFile "H.out" WriteMode $ \h -> h <$ hPutStrLn h "a line"
  mapM_ hIsOpen handles
```

Without the limit, `./H +RTS -s` reports 35,107,984 bytes of maximum residency, and 8,803,984 with 1000 handles in place of 4000.

## Expected behavior

It ends normally. With the fix above it does so, and `./H +RTS -s` reports 1,731,984 bytes of maximum residency, and 459,984 with 1000 handles.

## Environment

* GHC version used: 9.6.7, 9.8.4, 9.10.3, 9.12.4, 9.12.5, 9.14.2 and master 37ad471050 (10.1.20261103), each with the same result and the same residency.
* Operating System: Linux
* System Architecture: x86_64

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/IO/Handle/Internals.hs#L916-942
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/IO/Handle/Internals.hs#L712-713
[3]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/IO/FD.hs#L148-153
[4]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/IO/Handle.hs#L265
[5]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/IO/Handle/Internals.hs#L606-614

/label ~"T::bug"
/label ~"needs triage"
