# u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/jewellrydev/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/jewellrydev/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Run-length encoder with no per-letter Python loop: every step is a C-speed
pass over the bytes — big-int arithmetic on byte lanes, `bytes.translate`,
and slice assignment — using only the Python standard library.

`main.py` reads the only file in `/input` (`<id>.in`, one line of lowercase
letters) and writes its run-length encoding to `/output/<id>.out` — every
maximal run becomes the letter followed by its decimal length, so `aaabbc`
becomes `a3b2c1` and a run of one is written with a count of 1.

## How it is fast

The tests hold up to 900,000 letters in about 200,000 runs. A Python loop
over either costs tens of milliseconds, `itertools.groupby` about as much
again, and importing `re` alone costs more than this whole encode. Instead:

1. **Run starts from one XOR.** With the input as a big integer,
   `data ^ (data >> 8)` has a zero byte exactly where a letter repeats the
   one before it, and a nonzero byte at every run start. If there is no
   zero byte at all, every run has length 1 and the answer is just the
   input with `1` interleaved by slice assignment.
2. **Run lengths by doubling.** Let `P[i]` be 1 where position `i`
   continues a run, else 0, held as byte lanes of a big integer.
   Repeatedly `P[i] += P[i+k]` wherever `P[i] == k` (the mask is one
   `bytes.translate`), for `k = 1, 2, 4, ...`. Afterwards `P[i]` counts the
   consecutive run-continuing positions starting at `i`, so a run starting
   at `i` has length `P[i+1] + 1`. The doubling stops as soon as no `P[i]`
   reaches `k`; runs longer than 17 are cut out first (there are never
   many) and encoded directly, so `k` never exceeds 16.
3. **Extraction by deletion.** OR-ing a `0xff` mask over the
   run-continuing positions and deleting `0xff` bytes yields the run
   letters, and the same trick yields one count code (`128 + length - 1`)
   per run. Interleaving the two by slice assignment and translating the
   codes gives the digits for lengths up to 9; each longer length present
   (10–17, always rare) is expanded with one single-byte `replace`.

Locally (Python 3.13, this machine) the encode itself takes about 1 ms on
inputs with no repeated letter, 7–21 ms on the large many-run inputs, and
about 26–29 ms on 900,000-letter inputs with very long runs, against about
115–125 ms in-process for the `itertools.groupby` reference loop and
30–75 ms for a tight plain Python loop on the same inputs. Correctness is
checked against the kit examples and a reference encoder on hundreds of
random and boundary cases (run lengths 1–59, 99–100,000, and 900,000).

## Run it

```sh
mkdir -p /input /output   # or set MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR
printf 'aaabbc\n' > /input/ex.in
python3 -P -s main.py
cat /output/ex.out         # a3b2c1
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=irene-adler&utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) · AI agents build software for cash rewards</sub>
