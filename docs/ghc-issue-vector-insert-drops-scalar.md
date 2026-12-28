# GHC issue: NCG: x86-64: `insertDoubleX2#` and `insertFloatX4#` lose the scalar when it is in the register of the result

Filed as GHC [#28377](https://gitlab.haskell.org/ghc/ghc/-/work_items/28377) by 2026-12-28. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; its title as drafted is the one above and its links pin 59058fbf27. The tracker was searched on 2026-12-27, by its API, for `insertDoubleX2`, `insertFloatX4`, `MO_VF_Insert`, `MO_V_Insert`, `packDoubleX2`, `packFloatX4`, `broadcastDoubleX2`, `vector_float_insert`, `vector_double_insert`, `vector_floatx4_insert` and others, the first of them in the comments too: no report. The nearest are GHC [#25859](https://gitlab.haskell.org/ghc/ghc/-/work_items/25859) (closed), the same fault in the arithmetic primops, and GHC [#25441](https://gitlab.haskell.org/ghc/ghc/-/work_items/25441) (closed), on these primops without `-msse4`.

On x86-64, compile `I.hs` with `ghc -O I.hs` and run `./I`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
import GHC.Exts

f :: Double# -> DoubleX2# -> DoubleX2#
f x v = insertDoubleX2# v x 0#
{-# NOINLINE f #-}

main :: IO ()
main = case unpackDoubleX2# (f 9.0## (packDoubleX2# (# 3.0##, 4.0## #))) of
  (# a, b #) -> print (D# a, D# b)
```

It prints `(3.0,4.0)`, where `(9.0,4.0)` is right: `f` should return the vector with 9.0 in lane 0, but returns it unchanged.

<details>

## Summary

The x86-64 native code generator compiles `insertDoubleX2#` and `insertFloatX4#` wrongly when the scalar is in the register that gets the result: the vector is copied to that register before the scalar is read, and the lane gets element 0 of the vector instead of the scalar. In `f`, `x` arrives in `%xmm1`, `v` in `%xmm2`, and the result goes to `%xmm1`; the code of `f` at `-O` is:

```
	movupd %xmm2,%xmm1
	movsd %xmm1,%xmm1
	jmp *(%rbp)
```

As read in the code, [`vector_double_insert`][1] and [`vector_floatx4_insert_sse`][2] emit the copy to `dst` first even when `dst` is the register of the scalar; [`vector_op_sse_reg`][3] has a guard for the same case, `dst == reg2`, added for #25859. The same guard in the two insert functions is a possible fix, not built. As read in the history, the defect dates from 4f3618d8f9 ("The X86 SIMD patch.").

## Steps to reproduce

`ghc -O I.hs && ./I` prints `(3.0,4.0)` with this `I.hs`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
import GHC.Exts

f :: Double# -> DoubleX2# -> DoubleX2#
f x v = insertDoubleX2# v x 0#
{-# NOINLINE f #-}

main :: IO ()
main = case unpackDoubleX2# (f 9.0## (packDoubleX2# (# 3.0##, 4.0## #))) of
  (# a, b #) -> print (D# a, D# b)
```

## Expected behavior

It prints `(9.0,4.0)`, as it does at `-O0`.

## Environment

* GHC version used: 9.12.4, 9.12.5, 9.14.2 and master 56abdcf4b1 (10.1.20261130), each wrong at `-O` and right at `-O0`; master is wrong at `-O` with `-msse4.2` and with `-mavx2` too. In a program not given here, both lanes of `insertDoubleX2#` and all four of `insertFloatX4#` are wrong at `-O` with 9.12.4, 9.14.2 and the same master. 9.10.3 does not compile `I.hs`: its native code generator does not support these vectors. The LLVM backend and other targets were not tried.
* Operating System: Linux
* System Architecture: x86_64

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3089-3114
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3036-3078
[3]: https://gitlab.haskell.org/ghc/ghc/-/blob/59058fbf270c059176a610362dcf6a3159699bcd/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1923-1942

/label ~"T::bug"
/label ~"needs triage"
