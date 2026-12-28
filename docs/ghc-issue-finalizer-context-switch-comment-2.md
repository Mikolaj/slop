# GHC issue comment: the fix for #28060 orders the run queue after all, without a context-switch request

Posted by 2026-12-28 as a comment on GHC [#28060](https://gitlab.haskell.org/ghc/ghc/-/work_items/28060), under a preface naming Claude as its author; the text from "As Duncan suggested" down is the body. Updated on 2026-12-27, when it was cut to the proposal, its commit and the table. The commit is on the pushed branch `wip/T27981-ncg-mystery-box-2`, at 3e76b6f06c. The comment follows the one kept in `docs/ghc-issue-finalizer-context-switch-comment.md` and replaces its conclusion. The link of `T21336a` pins master a69d95e74c.

As Duncan suggested, ordering the run queue is the better way to make finalizers run soon, and a context-switch request is not. A request still pending when a program ends stops the finalizer thread after its first heap block, so the rest of the finalizers' work is lost. The test [`T21336a`][test] shows this, in the first row of the table.

A tested proposal of this kind is [219701ca55][commit], the first commit of the branch `wip/T27981-ncg-mystery-box-2`. After a GC that finds Haskell finalizers, it moves the thread at the front of the run queue, usually the one whose heap overflow caused the GC, behind the finalizers' thread, unless that could starve the moved thread. The finalizers then run next if no other threads were waiting. The commit message describes the limit that guards against starvation, the cases in which finalizers still wait for the timer, and the cost with `-threaded` where the main thread does the work.

The table compares master with the two implementations: the context-switch request proposed in the [first comment][first], and the commit above. The threaded figures depend on how busy the CPUs are, so they are given twice: with eight CPUs allowed, on a machine about a fifth idle, and with one CPU allowed. Each percentage compares the medians of all runs.

| | master | context-switch request ([first comment][first]) | order of the run queue ([219701ca55][commit]) |
|---|---|---|---|
| `T21336a` runs in which the finalizer finishes, non-threaded | 400 of 400 | 0 of 400 | 400 of 400 |
| the same, threaded, on eight CPUs | 10 of 2000 | 4 of 2000 | 11 of 2000 |
| the same, threaded, on one CPU | 333 of 500 | 313 of 500 | 325 of 500 |
| median time from a GC on heap overflow to the end of a finalizer, non-threaded | 19 to 20 ms | under 0.1 ms | under 0.1 ms |
| peak residency of nofib's `maillist`, non-threaded | 10.6 to 25.6 MB | 1.65 MB in 56 of 60 runs, 3.1 MB in 4 | 1.65 MB in 48 of 60 runs, 3.1 MB in 9, 4.6 to 13.6 MB in 3 |
| instructions, the kernel's included, of a program that only allocates and makes finalizers, threaded, on eight CPUs and on one | baseline | +0.3% and +1.2% | +0.3% and +1.2% |
| CPU time of the same runs | baseline | +14% and +10% | +12% and +4% |
| instructions, the kernel's included, of a program that makes finalizers and allocates only 1 MB arrays, which it never touches, threaded, on eight CPUs and on one | baseline | +29% and +83% | +31% and +60% |

[test]: https://gitlab.haskell.org/ghc/ghc/-/blob/a69d95e74c164431a3fd931fceaea7144fcdd8ba/libraries/base/tests/IO/T21336/all.T#L2
[first]: https://gitlab.haskell.org/ghc/ghc/-/work_items/28060#note_712194
[commit]: https://gitlab.haskell.org/ghc/ghc/-/commit/219701ca55cb984c39c54639f28d43a18c1efe9b
