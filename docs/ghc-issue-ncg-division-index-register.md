# GHC issue: NCG: x86-64: at `-O1`, a division by an array element whose index is a quotient reads the wrong element, so the program crashes or prints a wrong number

Filed as GHC [#28385](https://gitlab.haskell.org/ghc/ghc/-/work_items/28385) on 2026-12-29. The body, as drafted for filing under a preface of Mikolaj's naming Claude as its author, which is not carried here, begins below this paragraph; its title as drafted is the one above and its links pin 92ba17a136. The tracker was searched on 2026-12-29, by its API, over issues and merge requests in every state, for `getRegOrMem`, `quotInt#`, `timesWord2#`, `getNonClobberedAmode`, "wrong divisor", SIGFPE, "floating point exception" and 28105, and on 2026-12-23 for `div_code` and `genQuotRem`: no report. The nearest are GHC [#28222](https://gitlab.haskell.org/ghc/ghc/-/work_items/28222) (open), whose sections 2.15 (`genAtomicRMW`) and 2.16 (`genXchg`) have two faults of the same family, both reached from Cmm written by hand, where the register of a result is also a register of the address; GHC [#19933](https://gitlab.haskell.org/ghc/ghc/-/work_items/19933) (closed), another fault, of `quotRemWord2#`, with the same signal; and GHC [#27316](https://gitlab.haskell.org/ghc/ghc/-/work_items/27316) (open), the division of `minBound` by `-1`, with the same signal too.

On x86-64, compile `Base.hs` with GHC 9.12.5, 9.14.2 or master, `ghc -O1 Base.hs`, and run `./Base`:

```haskell
import Data.Array.Base (UArray, listArray, unsafeAt)
import GHC.Base (quotInt)

f :: UArray Int Int -> Int -> Int -> Int -> Int
f a x i k = x `quotInt` unsafeAt a (i `quotInt` k)
{-# NOINLINE f #-}

main :: IO ()
main = print (f (listArray (0, 15) [2 ..]) 60 34 10)
```

It ends with a floating point exception (SIGFPE), where it should print `12`: the divisor should be the element at index 34 `quot` 10 = 3, which is 5, but the program reads it at index 60, past the end of the array, where the memory held 0.

<details>

## Summary

The x86 native code generator can compile a division so that the address of the divisor uses `%rax` as its index register, and the dividend is moved to `%rax` before the divisor is read. In the code of `f` with master at `-O1`, `%rdi` is `i`, `%r8` is `k`, `%rsi` is `x` and `%r14` points to the array:

```
	idivq %r8
	movq %rsi,%rax
	cqto
	idivq 16(%r14,%rax,8)
```

The first `idivq` leaves the index in `%rax`, the `movq` overwrites it with `x`, and the second `idivq` divides by the element of `a` at index `x`, not at index ``i `quot` k``. This is not #27316: no operand here is `minBound` or `-1`, and the right result fits in the type.

As read in the source of master, [`div_code`][1], [`genQuotRem`][2], [`genUnsignedLargeMul`][3] and [`genSignedLargeMul`][4] take the divisor or the second factor from [`getRegOrMem`][5], which for a load returns the address that `getAmode` gives. [`x86_complex_amode`][6] takes the index of that address from `getSomeReg`, which returns `%rax` for a quotient and `%rdx` for a remainder. Each of the four functions then moves its other operand to `%rax`, and the two that divide write `%rdx` too, before the instruction that uses the address. This breaks the [Rule of the Game for Amodes][7], which asks for `getNonClobberedAmode` where other code comes between the code of an address and its use. The same functions generate code for i386, but no 32-bit program was run.

The usual `quot`, `quotRem` and `div` are not affected. As read in the source of `quot`, it tests the divisor before it divides, so the divisor is in a variable by then, and the division does not read it from memory. A program reaches the fault through the primops, such as `quotInt#`, `quotRemInt#`, `timesWord2#` and `timesInt2#`, or through functions that use them without a test of the divisor, such as `quotInt` of `GHC.Base`. With the usual `quot`, `quotRem` and `div`, and with a product of two `Integer`s, a program with the same kind of index prints the right results with 9.12.5, 9.14.2 and master at `-O0`, `-O1` and `-O2`.

The fault is older than master: `Base.hs` crashes with 9.12.5 and 9.14.2 too, and `QuotRem.hs` below prints the same wrong numbers with them.

A possible fix is to take the address of the operand by [`getNonClobberedAmode`][8] in these four functions. This was neither built nor tested.

## Steps to reproduce

1. With 9.12.5, 9.14.2 and master, `ghc -O1 Base.hs && ./Base` ends with a floating point exception (exit code 136), and so it does at `-O2`. At `-O0` it prints `12`, and so it does at `-O1 -fno-cmm-sink`. `Base.hs`:

```haskell
import Data.Array.Base (UArray, listArray, unsafeAt)
import GHC.Base (quotInt)

f :: UArray Int Int -> Int -> Int -> Int -> Int
f a x i k = x `quotInt` unsafeAt a (i `quotInt` k)
{-# NOINLINE f #-}

main :: IO ()
main = print (f (listArray (0, 15) [2 ..]) 60 34 10)
```

2. `QuotRem.hs` prints wrong numbers and does not crash, because its array is long enough to have an element at the wrong index too. With 9.12.5, 9.14.2 and master, `ghc -O1 QuotRem.hs && ./QuotRem` prints the following, and so it does at `-O2`:

```
quotRem: want (12,1) got (0,61)
timesWord2: want (0,300) got (0,3720)
timesInt2: want (0,300) got (0,3720)
```

At `-O0` all three results are right. `QuotRem.hs`:

```haskell
{-# LANGUAGE MagicHash, UnboxedTuples #-}
module Main where
import GHC.Exts
data B = B ByteArray#
arr :: B
arr = case runRW# (\s0 -> case newByteArray# 800# s0 of
        (# s1, a #) -> let fill j s | isTrue# (j >=# 100#) = s
                                    | otherwise = fill (j +# 1#) (writeIntArray# a j (j +# 2#) s)
                       in unsafeFreezeByteArray# a (fill 0# s1)) of (# _, b #) -> B b
{-# NOINLINE arr #-}
qr :: B -> Int -> Int -> Int -> (Int, Int)
qr (B a) (I# i) (I# k) (I# x) = case quotRemInt# x (indexIntArray# a (quotInt# i k)) of (# y, z #) -> (I# y, I# z)
w :: B -> Int -> Int -> Word -> (Word, Word)
w (B a) (I# i) (I# k) (W# x) = case timesWord2# x (indexWordArray# a (quotInt# i k)) of (# y, z #) -> (W# y, W# z)
t :: B -> Int -> Int -> Int -> (Int, Int)
t (B a) (I# i) (I# k) (I# x) = case timesInt2# x (indexIntArray# a (quotInt# i k)) of (# _, y, z #) -> (I# y, I# z)
{-# OPAQUE qr #-}
{-# OPAQUE w #-}
{-# OPAQUE t #-}
main :: IO ()
main = do
  putStrLn ("quotRem: want (12,1) got " ++ show (qr arr 30 10 61))
  putStrLn ("timesWord2: want (0,300) got " ++ show (w arr 30 10 60))
  putStrLn ("timesInt2: want (0,300) got " ++ show (t arr 30 10 60))
```

## Expected behavior

`Base` prints `12`, and `QuotRem` prints the wanted results, `(12,1)`, `(0,300)` and `(0,300)`, at every optimisation level.

## Environment

* GHC version used: 9.12.5, 9.14.2 and master 92ba17a136 (10.1.20261227), each wrong at `-O1` and `-O2` and right at `-O0`. The LLVM backend was not tried.
* Operating System: Linux
* System Architecture: x86_64

[1]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L1828-1846
[2]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L7260-7300
[3]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L7239-7257
[4]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L7213-7237
[5]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3796-3808
[6]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3638-3653
[7]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L397-404
[8]: https://gitlab.haskell.org/ghc/ghc/-/blob/92ba17a1366602b33a79f9eeee27cf77848905ec/compiler/GHC/CmmToAsm/X86/CodeGen.hs#L3606-3622

/label ~"T::bug"
/label ~"needs triage"
