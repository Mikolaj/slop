# GHC issue: In a `let`, a variable to the right of an or-pattern is not bound: an outer one is used silently, or it is not in scope

Filed as GHC [#28376](https://gitlab.haskell.org/ghc/ghc/-/work_items/28376) by 2026-12-28. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; its title as drafted is the one above and its links pin 59058fbf27. The tracker was searched on 2026-12-27, by its API, for "or-pattern", `OrPatterns`, `OrPat`, `collect_pat`, "or-pattern scope", "OrPatterns not in scope" and "or-patterns not in scope": no report. The nearest are GHC [#22596](https://gitlab.haskell.org/ghc/ghc/-/work_items/22596) (closed), the feature, and GHC [#28045](https://gitlab.haskell.org/ghc/ghc/-/work_items/28045) (open), on HPC and or-patterns.

Compile `O7.hs` with `ghc O7.hs` and run `./O7`:

```haskell
{-# LANGUAGE OrPatterns #-}
f :: Int -> Int
f y =
  let ((Left _; Right _), y) = (Left 1 :: Either Int Int, 5 :: Int)
  in y

main :: IO ()
main = print (f 0)
```

It compiles without a warning and prints `0`, where it should print `5`: the `let` does not bind `y`, so the argument `y` of `f` is used. The or-pattern binds no variables, but `y` stands outside it, and the [User's Guide][1] says that or-patterns "can be used wherever other patterns can be used".

<details>

## Summary

In a `let`, the variables to the right of an or-pattern are not bound, nor are those of the later bindings of the group. An outer variable of the same name is used silently; without one, the name is not in scope. The pattern of `O1.hs` below gives the same error in a `where` and in an `mdo` statement; in a top-level binding before `main`, the error is that the type signature for `main` lacks an accompanying binding.

Variables to the left of the or-pattern are bound. Those to the right are too in a function argument, a `case` alternative, a lambda, a list comprehension and a `do` statement.

As read in the source, [`collect_pat`][2] takes as its last argument, `bndrs`, the binders already collected to the right of the pattern. For the other patterns without binders, such as `WildPat` and `LitPat`, it returns `bndrs`, but [for `OrPat`][3] it returns `[]`, which drops them. [`collect_bind`][4] passes the binders of the later bindings in the same argument. The line is the same in 38757c305e, which added or-patterns (#22596), and in every release since, from 9.12.1 on.

A possible fix is `OrPat _ _ -> bndrs`. This was neither built nor tested.

## Steps to reproduce

1. `ghc O7.hs && ./O7` prints `0`. With `-Wall` there is one warning, `[GHC-61367] [-Wunused-pattern-binds]`, "This pattern-binding binds no variables", which is false of this binding. `O7.hs`:

```haskell
{-# LANGUAGE OrPatterns #-}
f :: Int -> Int
f y =
  let ((Left _; Right _), y) = (Left 1 :: Either Int Int, 5 :: Int)
  in y

main :: IO ()
main = print (f 0)
```

2. Without an outer `y`, `ghc O1.hs` fails with `Variable not in scope: y`:

```haskell
{-# LANGUAGE OrPatterns #-}
main :: IO ()
main = do
  let ((Left _; Right _), y) = (Left 1 :: Either Int Int, 5 :: Int)
  print y
```

3. For a later binding of the group, `ghc O8.hs` fails with the same error; with the two bindings in the other order it prints `5`:

```haskell
{-# LANGUAGE OrPatterns #-}
main :: IO ()
main = do
  let (Left _; Right _) = Left 1 :: Either Int Int
      y = 5 :: Int
  print y
```

## Expected behavior

`O7.hs`, `O1.hs` and `O8.hs` compile and print `5`.

## Environment

* GHC version used: 9.12.4, 9.14.2 and master 37ad471050 (10.1.20261103), each with the same result.
* Operating System: Linux
* System Architecture: x86_64

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/docs/users_guide/exts/or_patterns.rst#L60-61
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Hs/Utils.hs#L1261-1293
[3]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Hs/Utils.hs#L1276-1279
[4]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/Hs/Utils.hs#L1140-1149

/label ~"T::bug"
/label ~"needs triage"
