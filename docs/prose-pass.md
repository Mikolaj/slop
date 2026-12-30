# A prose pass: texts made readable without changing a fact

A prose pass rewrites the message and the comments of a commit, or the body
of an issue or a merge request, for readability and a natural tone. No fact
and no code changes. This document has the style, the procedure, and a brief
each for the agent that writes and for the agent that compares old and new.
`tools/prose-pass.py` does the mechanical part; its docstring lists its checks.

It was made for GHC's code generator and its texts, so the examples
are from there. The rules hold for other projects too, below those
of the project itself.

## The reader

The reader is a developer who reviews the change, or who meets the comment while
changing the code beside it. They may not know this part of the code,
and English may not be their first language. They should understand each
sentence at the first reading.

## What to do

1. Make one point a sentence. The main fault of generated texts is compression:
   a cause, a condition, an example and an exception share one sentence, verbs
   are left out, and "that" and "which" are chained. Split such a sentence
   and say who does what. A longer text is fine if it's plainer. Padding is not.
2. First say what changes or what is wrong, in plain words. Then say why,
   if the code beside the text doesn't show it. Then say what it leads to,
   and last where it happens and what the exceptions are.
3. Write "if" or "when" for a condition, not "where", and "because"
   for a reason, not "as", "for" or a colon. Write "with `-fflag`" and "without
   `-fflag`", not "under".
4. Use active verbs with their subject: "the allocator puts a block
   on the edge". "We" is fine in comments and commit messages. Contractions
   are fine (it's, don't).
5. Use the plain verb. Code "is deleted" or "is removed" and doesn't "go".
   A text "contains", "has" or "says" something and doesn't "carry", "hold"
   or "stand".
6. A function, a pass or a flag is no person. It returns, uses, checks, skips,
   computes or compares. It doesn't know, want, see, read, answer, ask or owe.
7. Use few possessives: seldom two in a sentence, and never one that stands
   for a noun left out.
8. Leave out "own", "whole", "itself", "alone" and "nothing" where they only add
   emphasis, and "hence", "thus" and "nor". Use "so" at most once a paragraph.
   Write "X, not Y" only if a reader would expect Y. Delete a sentence that only
   announces or sums up its neighbour.
9. Make a bulleted list of a series of three or more, if the place allows one.
10. Delete what repeats the code beside the comment, or a definition
    that the comment names.

A comment before the pass:

```haskell
-- BUG #28222 section 2.2: under -g a block that holds only its jump can
-- also hold the location and unwinding information that -g adds, and is
-- then kept where without -g it is shorted: the code jumps through it,
-- and on x86 and x86-64 static prediction and block layout get another
-- CFG than without -g. This costs only speed and code size, under -g and
-- -fasm-shortcutting, on x86 and x86-64, not on Darwin.
```

and after it:

```haskell
-- BUG #28222 section 2.2: -g changes which blocks are shortcut. With -g, a
-- block with only a jump can also contain location and unwinding
-- information. Such a block is kept, and the code jumps through it. Static
-- prediction and block layout also get a different CFG than without -g.
-- This costs only speed and code size. It happens on x86 and x86-64 with
-- -fasm-shortcutting, except on Darwin.
```

A sentence of a commit message before the pass: "Of vregs that are equally far,
one that is in its slot too goes, as it needs no store." After it: "If several
virtual registers are read equally late, the allocator evicts one that is also
in its stack slot, because that one needs no store."

## What must not change

1. The facts. Each statement keeps its cause, consequence, conditions,
   exceptions, figures and degree of certainty. If a sentence can be read in two
   ways, read the code and write the true one. If a claim is false or doubtful,
   keep it and list it with the evidence.
2. The code, and every line that the commit doesn't add. A quotation stays
   verbatim.
3. Issue numbers, the titles of Notes, and labels such as TODO and BUG
   with the statement that each one heads.
4. In a commit message: the subject, the trailers, the tables, the figures,
   and the job of the first paragraph, which says what the commit is for.
5. Parallel statements stay parallel, word for word where they were.
6. The form that the destination needs: 80 columns in code, 72 in a message,
   Basic Latin only, and no haddock mark on a comment that had none.

A pass adds no new fact, example or Note.

## A pass over commits

1. Run `python3 ~/slop/tools/prose-pass.py setup -C REPO BASE..TIP DIR [N...]`.
   The numbers count the commits of the range from the oldest. Put DIR where
   a restart doesn't delete it.
2. Start one agent for the batch, with the writer's brief below. In the prompt,
   name what is special about these commits: sentences that somebody ordered,
   terms that readers already know, a paragraph that waits for figures.
3. When the agent reports, run `prose-pass.py check DIR` and look into each
   doubt that the agent lists. It can be wrong.
4. Compare old and new, sentence by sentence, with the questions of the reader's
   brief. For a few commits the session does this. For more than seven,
   or for code that the session doesn't know, it's the work of a fresh agent.
5. Put the texts into the commits. For the last commit, amend it. For older ones
   use `tools/rewrite-fold.py`, then `tools/rewrite-check.py`. Afterwards
   `tools/codeonly.py OLD_BASE..OLD_TIP NEW_BASE..NEW_TIP` has to report only
   `comments` and `doc`, and `unread` for a Python file, which it can't read.
   A later commit that touches the same comment needs a decision by hand.

## A pass over an issue or a description

Copy the body to a second file, let the agent edit the copy, and compare the two
by `prose-pass.py doc OLD NEW` and `tools/tokdiff.py OLD NEW`. Beside the style
above:

- If a section is about one thing, open it with what is wrong and then what
  is true. If it's about several things, open with a sentence that says what
  they have in common, and give each a bullet.
- Keep the headings, their order, the fenced blocks and the `<details>` lines.
- Explain a term in a few words at its first use in a section, if the reader
  needs it.
- Walk through a listing in the order of its lines, one step a sentence.
- If somebody else posts the text, it has no "I", "we" or "our".
- Leave each paragraph and bullet on one line.

## The writer's brief

> Runs no builds. You rewrite texts so that they are easy to read and natural,
> without changing a fact. Read `~/slop/docs/prose-pass.md` first: "The reader",
> "What to do" and "What must not change" are your rules.
>
> Your files are in DIR. Edit `DIR/msg/N.new` and the files under `DIR/tree/N/`
> in place. Beside these, write only `DIR/NOTES.md`. `git -C REPO show HASH`,
> with the hashes in `DIR/batch`, shows a commit. Read the code of a statement
> before you reword the statement.
>
> Write a message with one line a paragraph or bullet, and wrap it once
> at the end by `python3 ~/slop/tools/commit-wrap.py -i DIR/msg/N.new`. Refill
> a paragraph of a comment
> by `python3 ~/slop/tools/prose-pass.py fill FILE START END`, and a wrapped
> Markdown file by `wrap80 -i`. Never wrap by hand.
>
> `python3 ~/slop/tools/prose-pass.py check DIR` has to end with ALL PASS.
> Settle each "look:" line by reading. The counts of possessives, overused words
> and long sentences should fall.
>
> At the end read the new text from top to bottom as a stranger. Then compare
> it with the old one, sentence by sentence, and ask which fact was lost, added
> or bent. Write in `DIR/NOTES.md` the claims that you doubt, with the evidence,
> what you dropped and what you left.
>
> Post nothing, commit nothing and spawn no agents. Report in at most thirty
> lines: what is done, the last line and the counts of the check, your doubts,
> and what you missed.

Say in the prompt too which CPUs the agent may use, if that is limited.

## The reader's brief

> Runs no builds. A writer has rewritten the texts in DIR to be easier to read.
> No fact was to change. Find where one did. A rewrite of this size bends some,
> so expect to find them. `DIR/msg/N.old` and `DIR/msg/N.new` are the messages,
> and `git -C REPO show HASH:PATH` compared with `DIR/tree/N/PATH` shows
> the comments. `DIR/NOTES.md` lists what the writer dropped on purpose and what
> they doubt.
>
> For each statement, ask:
>
> 1. Are the cause, the consequence, each condition and exception,
>    and the degree of certainty the same? If old and new differ, or if the new
>    text can be read in a way that the old one couldn't, read the code and say
>    which is true.
> 2. Since long sentences were split, do "this", "it", "there",
>    "then" and "such" refer to the right thing? Does "only" limit the right
>    word? Does a consequence now seem to follow from the wrong cause?
> 3. Is each list complete, and does the sentence before it fit every item?
> 4. Do the comment, the message and the description still say the same about
>    the same thing?
> 5. Is a statement about how a fact was found ("confirmed by running", "found
>    by reading") still what the old text says?
> 6. Is a new sentence hard to understand, wrong English or clumsy? Report only
>    what a careful editor would change.
>
> Go through all of it. Report the findings in the order of their weight, each
> with the file, the old wording, the new wording, the evidence
> and a correction. Say how much you compared and what you didn't reach. Edit
> nothing, post nothing, commit nothing and spawn no agents.
