# GHC issue #27316, comment: a program without primops can crash too

Posted by 2026-12-28 as a comment on GHC [#27316](https://gitlab.haskell.org/ghc/ghc/-/work_items/27316), under a preface naming Claude as its author; the text from "A program that uses no primops" down is the body, and its links pin 59058fbf27. The issue was open and had no comments on 2026-12-27. The tracker was searched that day, by its API, for "SIGFPE", `app_ok`, "minBound quot", "quotInt# speculat", "ok-for-speculation division", "exprOkForSpeculation minBound" and "integer overflow division minBound": no report of this. The nearest are GHC [#24556](https://gitlab.haskell.org/ghc/ghc/-/work_items/24556), on constant folding of the same quotient, and GHC [#8695](https://gitlab.haskell.org/ghc/ghc/-/work_items/8695), on what `quot` should return.

A program that uses no primops can crash too, even when no divisor in it is `-1`. `Q1.hs` divides `minBound` by 1 and by 2:

```haskell
{-# LANGUAGE BangPatterns #-}
t :: [Int] -> [Int] -> [Int]
t as bs = [ a `quot` b | !a <- as, b <- bs ]
{-# NOINLINE t #-}

main :: IO ()
main = print (t [minBound] [1, 2])
```

Compiled with GHC 9.14.2 or master 37ad471050 at `-O1` or `-O2`, it dies of SIGFPE (exit code 136) on x86-64 Linux. At `-O0`, and at `-O1 -fno-full-laziness`, both give the right output, `[-9223372036854775808,-4611686018427387904]`, and so does 9.12.4 at `-O0`, `-O1` and `-O2`. In an earlier run the same program, with a module header added, crashed with 9.6.7, 9.8.4 and 9.10.3 at `-O1` as well.

The cause, as read in the output of `-ddump-simpl` of 9.14.2 and of master: [`quot` at `Int`][1] tests `b == (-1) && a == minBound` before it divides. In the branch where `b` is `-1` and `a` is not `minBound`, the division is specialised to `quotInt# ipv -1#`, where `ipv` is the unboxed `a`. Full laziness then moves this division out of the inner loop, as `let { lvl = quotInt# ipv -1# } in`, in front of the tests on `b` and on `a`. There it is evaluated for each `a`, whatever the divisors are.

Full laziness may do so because [`app_ok`][2] in `GHC.Core.Utils`, which `exprOkForSpeculation` calls, takes a division primop as ok for speculation wherever the divisor is a literal other than zero. So a test in front of the primop, such as the one in ghc-internal, does not always prevent the crash. The rule is the same in 9.12.4, but in the Core that 9.12.4 gives for `Q1` the dividend in that branch is the case binder of the test on `a`, so the division stays behind the test.

A possible fix is that `app_ok` also requires, for the signed division primops, that the literal is not `-1`. This was neither built nor tested.

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/libraries/ghc-internal/src/GHC/Internal/Real.hs#L448-453
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Core/Utils.hs#L2300-2312
