# GHC issue: RTS: under the selectbis I/O manager, `threadWaitRead` on a descriptor outside select's range aborts with "syncIOWaitReady result encoding error" instead of raising an `IOError`, because the test `result < 0::CInt` in `stg_handleIOSubmitResult` is unsigned

Filed as GHC [#28208](https://gitlab.haskell.org/ghc/ghc/-/work_items/28208) on 2026-11-28. The text from "## Summary" down is the body as drafted for filing, in the tracker's bug template, under a preface of Mikolaj's naming Claude as its author, which is not carried here. Title as drafted, its length and the labels left to him: **RTS: under the selectbis I/O manager, `threadWaitRead` on a descriptor outside select's range aborts with "syncIOWaitReady result encoding error" instead of raising an `IOError`, because the test `result < 0::CInt` in `stg_handleIOSubmitResult` is unsigned**. The body rests on a reading of master 56bb91d95f's code (2026-11-28) and on runs on 2026-11-28, on x86-64 Linux, of an x86-64 compiler built from a branch on master 56bb91d95f whose commits change only comments, its RTS and libraries identical to master's: the reproducer under each non-threaded I/O manager and under `-threaded`, copies of `stg_handleIOSubmitResult` compiled at `-S` with the test as written and made signed, and a copy of `stg_waitReadzh` with the signed test linked against master's RTS in place of `waitRead#`. The RTS was not rebuilt with the suggested fix, nothing was run on macOS, and `threadWaitWrite`, a negative descriptor and Handle reads were not run. The reproducer in the body is the file run. The links pin 56bb91d95f. Tracker search 2026-11-28, issues and merge requests, all states, for `handleIOSubmitResult`, "result encoding error", `syncIOWaitReady`, `raisePrimIOException`, `IOSubmitResult`, `SelectBis`, "EBADF select", "waitRead# EBADF", `FD_SETSIZE`, "unsigned comparison cmm" and "Cmm unsigned", and the description of !16609 and the comments of !16609 and !16359, searched for the same terms: no report; #20652 is about Cmm's lack of signedness information in general and #9168 about the old select I/O manager.

## Summary

`stg_handleIOSubmitResult` in `rts/PrimOps.cmm` ([lines 2437-2469][handle]), which `waitRead#` and `waitWrite#` jump to with the result of `syncIOWaitReady`, tests for a synchronous failure with `if (result < 0::CInt)` ([line 2454][test]), under the comment "negative numbers are -errno error codes", as Note [Encoding of result of I/O manager operations] ([`rts/IOManager.h`, lines 364-378][note]) encodes it. Cmm's `<` is unsigned: `GHC.Cmm.Parser` maps it to `MO_U_Lt` ([line 888][lt]), the signed comparison being `lt` ([line 1083][slt]). So the test is never true, and a negative result falls through to `ccall sbarf("syncIOWaitReady result encoding error")`.

The selectbis I/O manager returns such a result: `asyncIOWaitReadySelectBis` returns `-EBADF` for a descriptor not below `FD_SETSIZE` and, as read in the code, for a negative one ([`rts/posix/SelectBis.c`, lines 195-199][ebadf]). The user's guide says that selectbis supports descriptors "up to 1024 but no higher" and "will throw an IO exception if this limit is exceeded" ([lines 1522-1525][guide]). As read in the code, poll's and select's submit paths return no negative result, the threaded RTS's `threadWaitRead` does not use `waitRead#`, and selectbis is the default I/O manager of the non-threaded RTS on macOS ([`rts/configure.ac`, lines 391-396][darwin], [user's guide, line 1466][default]), where poll is disabled; on other Posix platforms `+RTS --io-manager=selectbis` selects it, an option that needs `-rtsopts`.

The test came with f09c09d8e20 ("Change the encoding of results from the I/O manager to I/O primops", !16609), whose message says "We don't use these two new cases yet"; the `-EBADF` return came with selectbis (!16359).

A suggestion: make the test signed, `` if (result `lt` 0::CInt) ``, the form `rts/HeapStackCheck.cmm` uses for the allocation limit ([line 141][hsc]). It was not built into the RTS; a copy of `stg_waitReadzh` and `stg_handleIOSubmitResult` with that test, called by `foreign import prim` in place of `waitRead#` and linked against master's RTS, raises the `IOError` (see Expected behavior).

## Steps to reproduce

`T.hs`:

```haskell
import Control.Concurrent (threadWaitRead)
import Control.Exception (IOException, try)
import System.Posix.IO (createPipe, dupTo, fdWrite)
import System.Posix.Types (Fd (..))

main :: IO ()
main = do
  (r, w) <- createPipe
  _ <- fdWrite w "x"             -- the read end is ready
  fd <- dupTo r (Fd 1500)        -- a descriptor at or above FD_SETSIZE
  res <- try (threadWaitRead fd) :: IO (Either IOException ())
  print res
```

```
ghc -rtsopts T.hs -o T
./T +RTS --io-manager=selectbis
```

prints

```
T: internal error: syncIOWaitReady result encoding error
    (GHC version 10.1.20261124 for x86_64_unknown_linux)
    Please report this as a GHC bug:  https://www.haskell.org/ghc/reportabug
```

and aborts (SIGABRT, exit status 134). With `--io-manager=poll`, and with `-threaded`, it prints `Right ()`.

The procedure, copied verbatim into a file after `#include "Cmm.h"` and compiled with `ghc -O2 -S`, tests the result with an unsigned branch after `test`, which clears the carry flag, so the branch is never taken:

```
.Lc7:
	testl %ebx,%ebx
	jb .Lc8
```

With `` `lt` `` in place of `<`, the branch is `jl .Lc8`.

## Expected behavior

`threadWaitRead` raises an `IOError` for `EBADF`, so that `T` prints `Left` and exits normally. A version of `T` that calls the copy with the signed test in place of `threadWaitRead`, run under selectbis, prints

```
Left threadWaitRead/Write: invalid argument (Bad file descriptor)
```

## Environment

* GHC version used: master 56bb91d95f's code (10.1.20261124, built from a branch on it whose commits change only comments), the non-threaded RTS

Optional:

* Operating System: Linux
* System Architecture: x86_64

[handle]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/PrimOps.cmm#L2437-2469
[test]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/PrimOps.cmm#L2454
[note]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/IOManager.h#L364-378
[lt]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Parser.y#L888
[slt]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/compiler/GHC/Cmm/Parser.y#L1083
[ebadf]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/posix/SelectBis.c#L195-199
[guide]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/docs/users_guide/runtime_control.rst#L1522-1525
[darwin]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/configure.ac#L391-396
[default]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/docs/users_guide/runtime_control.rst#L1466
[hsc]: https://gitlab.haskell.org/ghc/ghc/-/blob/56bb91d95f89509cb351a5eb4a7406825675866c/rts/HeapStackCheck.cmm#L141

/label ~"T::bug"
/label ~"needs triage"
