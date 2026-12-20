"""Fastest run-length encoder, pure Python standard library only.

Reads the only file in /input (<id>.in: one line of lowercase letters) and
writes its run-length encoding to /output/<id>.out, e.g. aaabbc -> a3b2c1.

Why not a loop?  The tests hold up to 900,000 letters in ~200,000 runs, and
a Python loop over either costs tens of milliseconds, while every step
below is a C-speed pass over the bytes (big-int arithmetic on byte lanes,
bytes.translate, slice assignment).  The whole encode is a handful of such
passes:

1.  Run starts from one XOR: with the input as a big integer, data XOR
    (data >> 8) has a zero byte exactly where a letter repeats the one
    before it, and a nonzero byte at every run start.
2.  Run lengths by doubling: P[i] starts as 1 where position i continues a
    run, else 0.  Repeatedly, P[i] += P[i+k] wherever P[i] == k (masked
    with a translate table), for k = 1, 2, 4, ...  After that P[i] is the
    number of consecutive run-continuing positions starting at i, so the
    run starting at i has length P[i+1] + 1.  This stops as soon as no
    P[i] reaches k, and runs longer than 17 are cut out first and encoded
    directly, so k never exceeds 16.
3.  Letters and count codes are extracted by OR-ing a 0xff mask over the
    run-continuing positions and deleting 0xff bytes, interleaved with
    slice assignment, and the count codes (128 + length - 1) are turned
    into decimal digits: one translate for lengths up to 9, and a replace
    per longer length present (those are rare, so each replace is a fast
    scan for a single byte).
"""

import os

# Translate tables, built by concatenation so import stays cheap.
_MARK = b"a" + b"A" * 255          # zero byte -> 'a', nonzero -> 'A'
_MASK = b"\xff" + b"\x00" * 255    # zero byte -> 0xff, nonzero -> 0
_CONT = b"\x01" + b"\x00" * 255    # zero byte -> 1 (run continues), else 0
_EQ = {k: b"\x00" * k + b"\xff" + b"\x00" * (255 - k) for k in (1, 2, 4, 8)}
_CODE_DIGIT = bytes(range(128)) + b"123456789" + bytes(range(137, 256))
_B_CODE = bytes(range(128, 145)) + bytes(239)  # length-1 (0..16) -> code


def _encode(data):
    n = len(data)
    if n == 0:
        return b""
    x = int.from_bytes(data, "big")
    xb = (x ^ (x >> 8)).to_bytes(n, "big")
    if 0 not in xb[1:]:
        # No repeated letter: every run has length 1, so the answer is the
        # input with '1' interleaved.
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        return bytes(out)

    marked = xb.translate(_MARK)  # 'A' at each run start, 'a' elsewhere
    long_pat = b"A" + b"a" * 17   # a run of length 18 or more
    if long_pat in marked:
        # Cut very long runs out and encode the pieces between them; there
        # are never many, and the pieces then have runs of at most 17.
        parts = []
        last = 0
        pos = marked.find(long_pat)
        while pos != -1:
            end = marked.find(b"A", pos + 1)
            if end == -1:
                end = n
            if pos > last:
                parts.append(_encode(data[last:pos]))
            parts.append(bytes([data[pos]]) + str(end - pos).encode())
            last = end
            pos = marked.find(long_pat, end)
        if last < n:
            parts.append(_encode(data[last:]))
        return b"".join(parts)

    # Doubling scan for run lengths (step 2 in the module docstring).
    p_bytes = xb.translate(_CONT)
    p = int.from_bytes(p_bytes, "big")
    k = 1
    while k < 16 and k in p_bytes:
        mask = int.from_bytes(p_bytes.translate(_EQ[k]), "big")
        p += (p << (8 * k)) & mask
        k *= 2
        p_bytes = p.to_bytes(n, "big")
    # b[i] = p[i+1] = (length of the run starting at i) - 1, at run starts.
    b = p_bytes[1:] + b"\x00"

    mask = int.from_bytes(xb.translate(_MASK), "big")
    letters = (x | mask).to_bytes(n, "big").translate(None, delete=b"\xff")
    counts = (
        (int.from_bytes(b.translate(_B_CODE), "big") | mask)
        .to_bytes(n, "big")
        .translate(None, delete=b"\xff")
    )
    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = counts
    result = bytes(out).translate(_CODE_DIGIT)
    # Lengths 10..17 left their code byte (137..144) in place; expand each
    # code that actually occurs into its two decimal digits.
    for code in range(137, 129 + k):
        if code in result:
            result = result.replace(bytes([code]), str(code - 127).encode())
    return result


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = next(f for f in os.listdir(in_dir) if f.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read().rstrip(b"\r\n")
    result = _encode(data)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
        fh.write(result)
        fh.write(b"\n")


if __name__ == "__main__":
    main()
