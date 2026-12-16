import os
from math import gcd, isqrt

# Small primes up to 1000, sieved once at start-up.  Their product lets one
# C-speed gcd decide whether a number has any small factor at all, which
# spares a Python-level trial-division loop for the hard semiprimes.
def _sieve(limit=1000):
    flags = bytearray(b"\x01") * (limit + 1)
    flags[0:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if flags[i]:
            flags[i * i :: i] = b"\x00" * ((limit - i * i) // i + 1)
    return [i for i in range(limit + 1) if flags[i]]

_SMALL = _sieve()
_PRIMORIAL = 1
for _p in _SMALL:
    _PRIMORIAL *= _p

# Deterministic Miller-Rabin bases, valid for every n below 2**64.
_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)

def _is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    r = (d & -d).bit_length() - 1
    d >>= r
    for a in _BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

def _brent(n):
    """One nontrivial factor of composite n, via Brent's Pollard rho."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    y = n % 1000003 + 2
    c = 1
    while True:
        g = 1
        r = 1
        q = 1
        x = y
        ys = y
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                step = r - k
                if step > 128:
                    step = 128
                for _ in range(step):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                k += step
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        # Degenerate polynomial for this n; retry with the next constant.
        c += 1
        y = (y + c) % n
        if y < 2:
            y += 2

def _factor_into(n, counts):
    while n > 1:
        if _is_prime(n):
            counts[n] = counts.get(n, 0) + 1
            return
        root = isqrt(n)
        if root * root == n:
            sub = {}
            _factor_into(root, sub)
            for p, e in sub.items():
                counts[p] = counts.get(p, 0) + 2 * e
            return
        d = _brent(n)
        _factor_into(d, counts)
        n //= d

def sigma(x):
    """Sum of all positive divisors of x, exact for x below 2**62.

    Repeated values are memoised by the caller, so each distinct input
    pays the factorisation cost only once per run.
    """
    counts = {}
    n = x
    if gcd(n, _PRIMORIAL) > 1:
        for p in _SMALL:
            if p * p > n:
                break
            if n % p == 0:
                e = 0
                while n % p == 0:
                    n //= p
                    e += 1
                counts[p] = e
                if n == 1:
                    break
    if n > 1:
        _factor_into(n, counts)
    total = 1
    for p, e in counts.items():
        # (p**(e+1) - 1) // (p - 1), built iteratively to stay exact.
        term = 1
        power = 1
        for _ in range(e):
            power *= p
            term += power
        total *= term
    return total

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(os.listdir(in_dir))
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read().split()
    numbers = [int(tok) for tok in data[1:]]
    cache = {}
    lines = []
    for x in numbers:
        ans = cache.get(x)
        if ans is None:
            ans = sigma(x)
            cache[x] = ans
        lines.append(str(ans))
    os.makedirs(out_dir, exist_ok=True)
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(out_dir, stem + ".out"), "w") as fh:
        fh.write("\n".join(lines))
        if lines:
            fh.write("\n")

if __name__ == "__main__":
    main()
