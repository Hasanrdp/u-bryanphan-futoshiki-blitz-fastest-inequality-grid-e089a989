import os
import sys

# Futoshiki Blitz solver.
# Domains are bitmasks (bit v-1 set <=> value v still possible).
# Propagation is queue-driven: a singleton leaves its row and column,
# and every inequality a < b trims a below b's largest remaining value
# and b above a's smallest remaining value, so bounds travel through
# still-empty cells. When the queue drains, hidden singles in each row
# and column are forced; only then does search branch, on the cell
# with the fewest remaining values (MRV), copying the small mask list.

_cache = {}
# Masks never exceed 8 bits, so popcount and extreme values are
# table lookups instead of method calls in the hot loops.
POP = [bin(v).count("1") for v in range(256)]
LOW = [(v & -v).bit_length() for v in range(256)]
HIGH = [v.bit_length() for v in range(256)]


def tables(n):
    t = _cache.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + j for j in range(n) if j != c]
                ps += [i * n + c for i in range(n) if i != r]
                peers.append(ps)
        units = [[r * n + j for j in range(n)] for r in range(n)]
        units += [[i * n + c for i in range(n)] for c in range(n)]
        below = [0] + [(1 << (v - 1)) - 1 for v in range(1, n + 2)]
        above = [((1 << n) - 1) ^ ((1 << v) - 1) for v in range(n + 2)]
        t = (peers, units, below, above, (1 << n) - 1)
        _cache[n] = t
    return t


def solve(n, grid, ineq):
    peers, units, below, above, full = tables(n)
    m = n * n
    dom = [full] * m
    # Inequality adjacency: (other, True) means this cell < other,
    # (other, False) means this cell > other.
    adj = [[] for _ in range(m)]
    for a, b in ineq:
        adj[a].append((b, True))
        adj[b].append((a, False))
    # Chain bounds: the longest run of inequalities ending at a cell
    # floors its value, the longest run starting there caps it. This
    # trims empty cells before any given is even propagated.
    lo = [1] * m
    hi = [n] * m
    for _ in range(n):
        moved = False
        for a, b in ineq:
            if lo[b] <= lo[a]:
                lo[b] = lo[a] + 1
                moved = True
            if hi[a] >= hi[b]:
                hi[a] = hi[b] - 1
                moved = True
        if not moved:
            break
    for i in range(m):
        if lo[i] > 1 or hi[i] < n:
            dom[i] = full & above[lo[i] - 1] & below[hi[i] + 1]
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)

    def propagate(dom, queue):
        # Returns False on contradiction. Queue holds cells whose
        # domain just shrank; a flag byte per cell keeps each cell
        # in the queue at most once, since a shrunk cell's newest
        # domain is the only one its neighbours still need to see.
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1
        while queue:
            i = queue.pop()
            inq[i] = 0
            d = dom[i]
            if not d:
                return False
            if d & (d - 1) == 0:
                for p in peers[i]:
                    pd = dom[p]
                    if pd & d:
                        nd = pd & ~d
                        if not nd:
                            return False
                        dom[p] = nd
                        if not inq[p]:
                            inq[p] = 1
                            queue.append(p)
            for other, is_less in adj[i]:
                od = dom[other]
                if is_less:
                    # i < other: other must exceed i's smallest value.
                    nd = od & above[LOW[d]]
                else:
                    # i > other: other must stay below i's largest.
                    nd = od & below[HIGH[d]]
                if nd != od:
                    if not nd:
                        return False
                    dom[other] = nd
                    if not inq[other]:
                        inq[other] = 1
                        queue.append(other)
        return True

    def hidden_singles(dom):
        # Force values that have exactly one home in a row or column.
        # Bitwise tally: once = values seen, twice = values seen 2+.
        forced = []
        for unit in units:
            once = 0
            twice = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
            if once != full:
                return None
            singles = once & ~twice
            if singles:
                for i in unit:
                    d = dom[i]
                    hit = d & singles
                    if hit and d != hit:
                        dom[i] = hit
                        forced.append(i)
        return forced

    def search(dom, seed):
        # Seed is the only cell that changed since the parent state
        # was fully propagated, so the queue starts there alone.
        if not propagate(dom, seed):
            return None
        while True:
            forced = hidden_singles(dom)
            if forced is None:
                return None
            if not forced:
                break
            if not propagate(dom, forced):
                return None
        # Pick the open cell with fewest candidates (MRV); break ties
        # toward the cell touching the most inequalities.
        best = -1
        best_bits = 99
        best_deg = -1
        for i in range(m):
            d = dom[i]
            bits = POP[d]
            if bits > 1 and (bits < best_bits or
                             (bits == best_bits and len(adj[i]) > best_deg)):
                best = i
                best_bits = bits
                best_deg = len(adj[i])
                if bits == 2 and best_deg >= 4:
                    break
        if best < 0:
            return dom
        # Largest value first: measured on generated minimal-clue
        # puzzles this order reaches the unique solution with far
        # fewer dead ends than smallest-first under these bounds.
        d = dom[best]
        while d:
            bit = 1 << (HIGH[d] - 1)
            d ^= bit
            child = dom[:]
            child[best] = bit
            got = search(child, [best])
            if got is not None:
                return got
        return None

    solved = search(dom, list(range(m)))
    return [d.bit_length() for d in solved]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = sorted(names)[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
        name = "stdin.in"
    nums = list(map(int, data.split()))
    pos = 0
    out = []
    if nums:
        t = nums[0]
        pos = 1
        for _ in range(t):
            n, k = nums[pos], nums[pos + 1]
            pos += 2
            grid = nums[pos:pos + n * n]
            pos += n * n
            ineq = []
            for _ in range(k):
                r1, c1, r2, c2 = nums[pos:pos + 4]
                pos += 4
                ineq.append((r1 * n + c1, r2 * n + c2))
            vals = solve(n, grid, ineq)
            for r in range(n):
                out.append(" ".join(map(str, vals[r * n:(r + 1) * n])))
    text = "\n".join(out) + ("\n" if out else "")
    if names:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
