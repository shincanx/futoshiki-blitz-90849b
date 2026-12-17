import os
import sys
sys.setrecursionlimit(10000)

PEERS = {}
ROWS = {}
COLS = {}
RB = {}
CB = {}
for _n in range(4, 9):
    _p = []
    for _r in range(_n):
        for _c in range(_n):
            _p.append(tuple([_r * _n + _k for _k in range(_n) if _k != _c] +
                            [_k * _n + _c for _k in range(_n) if _k != _r]))
    PEERS[_n] = _p
    ROWS[_n] = [i // _n for i in range(_n * _n)]
    COLS[_n] = [i % _n for i in range(_n * _n)]
    RB[_n] = [(i // _n) * _n for i in range(_n * _n)]
    CB[_n] = [_n * _n + (i % _n) * _n for i in range(_n * _n)]
BITS = [1 << i for i in range(8)]
DIGITS = " 12345678"
VAL = [i.bit_length() for i in range(256)]
BIT_INDEX = [0] * 129
for _i in range(8):
    BIT_INDEX[1 << _i] = _i
POP = [bin(i).count("1") for i in range(256)]
HI = [i.bit_length() - 1 for i in range(256)]
# GT[bit] keeps values above bit's value; LT[v] keeps values below v.
GT = [0] * 129
for _i in range(8):
    GT[1 << _i] = 255 & ~((1 << (_i + 1)) - 1)
LT = [(1 << v) - 1 for v in range(9)]


def solve_puzzle(n, givens, ineq):
    m = n * n
    full = (1 << n) - 1
    dom = [full] * m
    for i, v in enumerate(givens):
        if v:
            dom[i] = BITS[v - 1]
    greater = [[] for _ in range(m)]
    lesser = [[] for _ in range(m)]
    degree = [0] * m
    for a, b in ineq:
        greater[a].append(b)
        lesser[b].append(a)
        degree[a] += 1
        degree[b] += 1
    if ineq:
        # Longest inequality chain through each cell bounds its value:
        # a cell with d smaller ancestors and h larger descendants can
        # only hold values d+1 .. n-h.
        depth = [0] * m
        height = [0] * m
        changed = True
        while changed:
            changed = False
            for a, b in ineq:
                if depth[b] <= depth[a]:
                    depth[b] = depth[a] + 1
                    changed = True
                if height[a] <= height[b]:
                    height[a] = height[b] + 1
                    changed = True
    else:
        depth = height = None
    peers = PEERS[n]
    row_of = ROWS[n]
    col_of = COLS[n]
    rb_of = RB[n]
    cb_of = CB[n]
    bit_index = BIT_INDEX
    hi_table = HI
    gt_table = GT
    lt_table = LT
    pop_table = POP
    # Unit/value candidate counts for hidden singles: units 0..n-1 are
    # rows, n..2n-1 columns; cnt[unit*n+v], sm[unit*n+v] = sum of the
    # positions (column in a row, row in a column) still holding v, so
    # a count of 1 names its sole cell through the sum.
    cnt = [n] * (2 * m)
    sm = [n * (n - 1) // 2] * (2 * m)
    sole_candidates = []
    for i in range(m):
        if depth is not None:
            lo = depth[i]
            hi = n - 1 - height[i]
            if lo or hi != n - 1:
                dom[i] &= (full << lo) & ((1 << (hi + 1)) - 1)
        removed = full & ~dom[i]
        if removed:
            r = row_of[i]
            c = col_of[i]
            rb = rb_of[i]
            cb = cb_of[i]
            while removed:
                bit = removed & -removed
                removed ^= bit
                v = bit_index[bit]
                cnt[rb + v] -= 1
                sm[rb + v] -= c
                if cnt[rb + v] == 1:
                    sole_candidates.append(rb + v)
                cnt[cb + v] -= 1
                sm[cb + v] -= r
                if cnt[cb + v] == 1:
                    sole_candidates.append(cb + v)

    def search(dom, cnt, sm, queue, forced,
               peers=peers, greater=greater, lesser=lesser, degree=degree,
               row_of=row_of, col_of=col_of, rb_of=rb_of, cb_of=cb_of,
               bit_index=bit_index, hi_table=hi_table, gt_table=gt_table,
               lt_table=lt_table, pop_table=pop_table, m=m, n=n,
               bits=BITS):
        # forced items encode an assignment cell + m*(v+1); queue items
        # are cells whose domain shrank and need processing.
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1

        def shrink(i, nd, dom=dom, cnt=cnt, sm=sm, queue=queue, inq=inq,
                   degree=degree, row_of=row_of, col_of=col_of,
                   rb_of=rb_of, cb_of=cb_of, bit_index=bit_index,
                   hi_table=hi_table, n=n):
            old = dom[i]
            if nd == old:
                return True
            if not nd:
                return False
            dom[i] = nd
            # Only a new singleton or a moved bound (for inequalities)
            # can propagate further; other shrinks are already fully
            # accounted by the hidden-single counts below.
            if not inq[i] and (not nd & (nd - 1) or
                               (degree[i] and ((old & -old) != (nd & -nd)
                                               or hi_table[old] != hi_table[nd]))):
                inq[i] = 1
                queue.append(i)
            removed = old & ~nd
            r = row_of[i]
            c = col_of[i]
            rb = rb_of[i]
            cb = cb_of[i]
            while removed:
                bit = removed & -removed
                removed ^= bit
                v = bit_index[bit]
                idx = rb + v
                cnt[idx] -= 1
                sm[idx] -= c
                if cnt[idx] == 1:
                    sole = rb + sm[idx]
                    if dom[sole] != bit and not shrink(sole, bit):
                        return False
                elif not cnt[idx]:
                    return False
                idx = cb + v
                cnt[idx] -= 1
                sm[idx] -= r
                if cnt[idx] == 1:
                    sole = sm[idx] * n + c
                    if dom[sole] != bit and not shrink(sole, bit):
                        return False
                elif not cnt[idx]:
                    return False
            return True

        for q in forced:
            if not shrink(q % m, bits[q // m - 1]):
                return None
        queue_pop = queue.pop
        while queue:
            i = queue_pop()
            inq[i] = 0
            d = dom[i]
            if not d & (d - 1):
                v = bit_index[d]
                for p in peers[i]:
                    pd = dom[p]
                    if pd & d:
                        nd = pd & ~d
                        if not nd:
                            return None
                        dom[p] = nd
                        if not inq[p] and (not nd & (nd - 1) or
                                           (degree[p] and
                                            (d == (pd & -pd) or
                                             v == hi_table[pd]))):
                            inq[p] = 1
                            queue.append(p)
                        rb = rb_of[p]
                        idx = rb + v
                        cnt[idx] -= 1
                        sm[idx] -= col_of[p]
                        if cnt[idx] == 1:
                            sole = rb + sm[idx]
                            if dom[sole] != d and not shrink(sole, d):
                                return None
                        elif not cnt[idx]:
                            return None
                        cb = cb_of[p]
                        idx = cb + v
                        cnt[idx] -= 1
                        sm[idx] -= row_of[p]
                        if cnt[idx] == 1:
                            sole = sm[idx] * n + col_of[p]
                            if dom[sole] != d and not shrink(sole, d):
                                return None
                        elif not cnt[idx]:
                            return None
            lo_bit = d & -d
            hi = hi_table[d]
            for g in greater[i]:
                nd = dom[g] & gt_table[lo_bit]
                if nd != dom[g] and not shrink(g, nd):
                    return None
                nd = dom[i] & lt_table[hi_table[dom[g]]]
                if nd != dom[i] and not shrink(i, nd):
                    return None
            for a in lesser[i]:
                nd = dom[a] & lt_table[hi]
                if nd != dom[a] and not shrink(a, nd):
                    return None
                nd = dom[i] & gt_table[dom[a] & -dom[a]]
                if nd != dom[i] and not shrink(i, nd):
                    return None
        # Branch on the most constrained open cell (MRV, degree tiebreak).
        best = -1
        best_cnt = 99
        best_deg = -1
        for i in range(m):
            d = dom[i]
            if d & (d - 1):
                c = pop_table[d]
                if c < best_cnt or (c == best_cnt and degree[i] > best_deg):
                    best_cnt = c
                    best_deg = degree[i]
                    best = i
        if best < 0:
            return dom
        d = dom[best]
        while d:
            # Largest value first: measured faster on the practice and
            # edge batches than smallest-first (fewer backtracks).
            bit = 1 << hi_table[d]
            d ^= bit
            res = search(dom[:], cnt[:], sm[:], [],
                         [best + m * (bit_index[bit] + 1)])
            if res is not None:
                return res
        return None

    # Initial hidden singles from givens / chain bounds, seeded as
    # forced assignments alongside the restricted cells.
    # Chain bounds are already inequality-arc-consistent, so only the
    # given singletons need to start propagation.
    queue = [i for i, v in enumerate(givens) if v]
    forced = []
    for idx in sole_candidates:
        if cnt[idx] == 1:
            unit, v = divmod(idx, n)
            if unit < n:
                sole = unit * n + sm[idx]
            else:
                sole = sm[idx] * n + (unit - n)
            if dom[sole] != BITS[v]:
                forced.append(sole + m * (v + 1))
    sol = search(dom, cnt, sm, queue, forced)
    return list(map(VAL.__getitem__, sol))


def solve_batch(data):
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    out = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        ineq = []
        for _ in range(k):
            ineq.append((nums[pos] * n + nums[pos + 1],
                         nums[pos + 2] * n + nums[pos + 3]))
            pos += 4
        sol = solve_puzzle(n, givens, ineq)
        for r in range(n):
            out.append(" ".join(map(DIGITS.__getitem__,
                                    sol[r * n:(r + 1) * n])))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    os.environ.setdefault("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    result = solve_batch(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], os.path.basename(out_name)), "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
