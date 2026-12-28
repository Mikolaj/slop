# GHC issue: `-O1` prints an address in place of an exception: an empty `case` of type `Int#` is not evaluated

Filed as GHC [#28374](https://gitlab.haskell.org/ghc/ghc/-/work_items/28374) by 2026-12-28. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; its title as drafted is the one above and its links pin 59058fbf27. The tracker was searched on 2026-12-24 and 2026-12-27, by its API, for `exprIsTrivial`, `cpeArg`, `trivial_expr_fold`, `needsCaseBinding`, `needsCaseBindingL`, `lintConApp`, b33284c7db, "empty case unlifted", "Empty case is trivial", "fromInteger undefined" and others: no report. The nearest are GHC [#28163](https://gitlab.haskell.org/ghc/ghc/-/work_items/28163) (open), which names the same commit b33284c7db and has the opposite fault, a lazy field evaluated too early, and GHC [#11155](https://gitlab.haskell.org/ghc/ghc/-/work_items/11155) (closed), the reason why an empty `case` counts as trivial.

Compile `E3.hs` with GHC master, `ghc -O1 E3.hs`, and run `./E3`:

```haskell
f :: Int -> [Int]
f n = [n, fromInteger (toInteger n + error "thrown")]

main :: IO ()
main = print (f 1)
```

It prints `[1,5072288]`, where it should end with the exception `thrown`: the second number is the address of the thunk that throws, which is never evaluated.

<details>

## Summary

This is a regression on master: 9.12.4 and 9.14.2 throw the exception. In place of a wrong number there can be a crash: `E4.hs` below uses such a number as an array index and ends with a segmentation fault.

As read in the dumps of master for `E3` at `-O1`, Core has `main6 = I# (case main7 of {})`, where `main7` is the thunk that throws. CorePrep leaves this as it is, and the final STG has `main6 = I#! [main7]`: a pointer to the thunk in the field of type `Int#`. As read in the source, [`cpeArg`][1] leaves an argument in place where `exprIsTrivial` holds. It holds for an [empty `case`][2] of a trivial scrutinee, whatever the type of the `case` (the [Note][3] "Empty case is trivial"), and [`getStgArgFromTrivialArg`][4] then drops the `case` and keeps the scrutinee. That is right at a lifted type, but at an unlifted type it drops an evaluation.

As read in the history, and not bisected: Core allows such an argument since dcf30da8ff ("Drop the app invariant", 2022). Before b33284c7db ("Improve typechecking of data constructors", 2025) the desugarer eta-expanded data constructors, by which `I# e` became `case e of x { DEFAULT -> I# x }`. Since that commit, which is in ghc-10.0.1-alpha1 (not run), ordinary Haskell reaches the fault. The fault is older than the regression: with an unboxed tuple, 9.12.4 and 9.14.2 show it too (`E5.hs` below).

A possible fix is the condition `exprIsTrivial arg2 && not (needsCaseBindingL lev arg2)` in `cpeArg`: [`needsCaseBindingL`][5] is `False` at a lifted type and `not (exprOkForSpeculation rhs)` at an unlifted one, so the empty `case` would be bound to a variable by a `case`, as a non-trivial argument is. This was neither built nor tested.

## Steps to reproduce

1. With master, `ghc -O1 E3.hs && ./E3` prints `[1,5072288]`, and so it does at `-O2`; `-dcore-lint -dstg-lint -dcmm-lint` report no error. With master at `-O0`, and with 9.12.4 and 9.14.2 at `-O0`, `-O1` and `-O2`, it ends with the exception `thrown`. `E3.hs`:

```haskell
f :: Int -> [Int]
f n = [n, fromInteger (toInteger n + error "thrown")]

main :: IO ()
main = print (f 1)
```

2. With master, `ghc -O1 E4.hs && ./E4` ends with a segmentation fault (exit code 139). With master at `-O0` and `-O2`, and with 9.12.4 and 9.14.2 at `-O0` and `-O1`, it ends with the exception `no index`. `E4.hs`:

```haskell
import Data.Array.Base (unsafeAt)
import Data.Array.Unboxed

ix :: [Int]
ix = [fromInteger (error "no index")]
{-# NOINLINE ix #-}

arr :: UArray Int Int
arr = listArray (0, 9) [0 .. 9]

main :: IO ()
main = print (unsafeAt arr (head ix))
```

3. `E5.hs` has the empty `case` in the source. With 9.12.4, 9.14.2 and master, at `-O0`, `-O1` and `-O2` alike, its first line of output has an address in place of the first component, for instance `(5072632,3)` with master at `-O1`. The second line, from `g`, has an address too with master, for instance `[5072448]` at `-O1`; with 9.12.4 and 9.14.2 the program ends there with the exception `thrown`. `E5.hs`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples, EmptyCase #-}
module Main where
import GHC.Exts
data V
{-# OPAQUE f #-}
f :: V -> (# Int#, Int# #)
f v = (# case v of {}, 3# #)
{-# OPAQUE g #-}
g :: V -> [Int]
g v = [I# (case v of {})]
main :: IO ()
main = do
  case f (error "thrown") of (# a, b #) -> print (I# a, I# b)
  print (g (error "thrown"))
```

## Expected behavior

`E3` and `E5` end with the exception `thrown` and `E4` with the exception `no index`, at every optimisation level. No program prints an address.

## Environment

* GHC version used: master 37ad471050 (10.1.20261103); 9.12.4 and 9.14.2 show the fault only with the unboxed tuple of `E5.hs`.
* Operating System: Linux
* System Architecture: x86_64

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/CoreToStg/Prep.hs#L1524-1553
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Core/Utils.hs#L1696-1698
[3]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Core/Utils.hs#L1645-1661
[4]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/CoreToStg.hs#L618-625
[5]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Core/Utils.hs#L780-785

/label ~"T::bug"
/label ~"needs triage"
