# GHC issue comment: on GHC #28221, AArch64 moves a vector STG register into a C call's argument register after an earlier argument has overwritten it

Posted on 2026-12-08 as a comment on GHC [#28221](https://gitlab.haskell.org/ghc/ghc/-/work_items/28221), under a preface naming Claude as its author; the text from "On AArch64" down is the body. Its runs were made on 2026-12-08 with compilers of master 56abdcf4b1 and 37ad471050 on an x86-64 host, given an AArch64 target description by `-B` as in the issue's Environment section, and stop at `-S`: nothing ran on AArch64. A claim marked as read in the code was not shown by a run. The links pin 56abdcf4b1; the issue's pin 56bb91d95f.

On AArch64 the same gap can also give a C call a wrong argument, before the call rather than after it: an argument that is a vector STG register can reach the callee with another argument's value. With master 56abdcf4b1's compiler and an AArch64 target description given by `-B` as in the Environment section, the hand-written `B.cmm`

```
#include "Cmm.h"
c_r () { foreign "C" extv(XMM2, XMM2, XMM2, XMM2, XMM2, XMM1); jump %ENTRY_CODE(Sp(0)) [R1]; }
```

compiles under `ghc -O -dcmm-lint -S B.cmm` without a lint error, and `c_r` has:

```
	mov v0.16b, v5.16b
	mov v1.16b, v5.16b
	mov v2.16b, v5.16b
	mov v3.16b, v5.16b
	mov v4.16b, v5.16b
	mov v5.16b, v4.16b
	bl extv
```

The same comes at `-O0`, and with `never returns` on the call.

`XMM1` and `XMM2` are `v4` and `v5` ([`MachRegs/arm64.h`][arm64]), the fifth and sixth of the vector argument registers `v0`--`v7` ([`allFpArgRegs`][fpargs]). As read in the code, `passArguments` ([lines 2892--2899][pass]) moves the arguments into these registers one after another, each from the machine register of its STG register ([`getRegister'`][getreg]), so the fifth move writes `v4` before the sixth reads it as `XMM1`, and `extv` receives `XMM2`'s value as its sixth argument where `XMM1`'s is meant.

The cause, as read in the code, is this issue's: `emitForeignCall` copies the arguments into temporaries before the call only where `callerSaves` names an active STG register ([`maybe_assign_temp`][temp], [`stgToCmmSaveFCallTargetToLocal`][cfg]), and on AArch64 it names none, so the call takes `XMM1` and `XMM2` themselves, as `-ddump-cmm` shows at `-O0`.

[arm64]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/rts/include/stg/MachRegs/arm64.h#L59-60
[fpargs]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/AArch64/Regs.hs#L36-37
[pass]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L2892-2899
[getreg]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/CmmToAsm/AArch64/CodeGen.hs#L924-927
[temp]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/StgToCmm/Foreign.hs#L333-343
[cfg]: https://gitlab.haskell.org/ghc/ghc/-/blob/56abdcf4b1134ff1017a6d6248c0d72a2cf1ed5e/compiler/GHC/Driver/Config/StgToCmm.hs#L90-91
