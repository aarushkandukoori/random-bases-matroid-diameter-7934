"""Brute-force helpers for tiny matroids. Toy illustration on synthetic data.

Inspired by Goswami et al., The Power of Sampling for Finding Far-Apart Bases
in Matroids (arXiv:2611.27934). Nothing here implements an algorithm from that
paper. Bases are enumerated exhaustively, so only very small instances work.

Pure standard library (no numpy). A basis is stored as an int bitmask over the
ground set (edges, for graphs): bit e is set when element e is in the basis.
"""
import itertools

MAX_M = 16  # largest ground set supported by the popcount table

# POP[x] = number of set bits in x, for every x < 2**MAX_M (works on Python 3.8+).
POP = [0] * (1 << MAX_M)
for _i in range(1, 1 << MAX_M):
    POP[_i] = POP[_i >> 1] + (_i & 1)


# ---------------------------------------------------------------- union-find
def _find(parent, x):
    """Union-find root lookup with path halving."""
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def is_forest(edges, n):
    """True if the multigraph edge list on n vertices contains no cycle."""
    parent = list(range(n))
    for u, v in edges:
        ru, rv = _find(parent, u), _find(parent, v)
        if ru == rv:
            return False
        parent[ru] = rv
    return True


def is_connected(n, edges):
    """True if the multigraph on n vertices is connected."""
    parent = list(range(n))
    comps = n
    for u, v in edges:
        ru, rv = _find(parent, u), _find(parent, v)
        if ru != rv:
            parent[ru] = rv
            comps -= 1
    return comps == 1


# ------------------------------------------------------- basis enumeration
def _mask(combo):
    """Bitmask with the bits of the given index tuple set."""
    x = 0
    for i in combo:
        x |= 1 << i
    return x


def graphic_bases(n, edges):
    """All spanning trees of a connected multigraph (bases of its graphic matroid)."""
    m = len(edges)
    if m > MAX_M:
        raise ValueError(f"ground set too large for this toy ({m} > {MAX_M})")
    return [_mask(c) for c in itertools.combinations(range(m), n - 1)
            if is_forest([edges[i] for i in c], n)]


def uniform_bases(r, m):
    """All r-subsets of an m-element ground set (bases of the uniform matroid U(r, m))."""
    if m > MAX_M:
        raise ValueError(f"ground set too large for this toy ({m} > {MAX_M})")
    return [_mask(c) for c in itertools.combinations(range(m), r)]


def pair_stats(masks, r):
    """Exact diameter and exact mean of d(B, B') = |B \\ B'| = r - |B and B'|.

    The mean is over all ordered pairs including B = B', which is exactly the
    expected distance between two independent uniform bases.
    """
    pop = POP
    total, min_ov = 0, r
    for a in masks:
        ov = [pop[a & b] for b in masks]
        total += sum(ov)
        lo = min(ov)
        if lo < min_ov:
            min_ov = lo
    n = len(masks)
    return r - min_ov, r - total / (n * n)


def edge_marginals(masks, m):
    """Fraction of bases containing each ground-set element."""
    counts = [0] * m
    for b in masks:
        for e in range(m):
            if (b >> e) & 1:
                counts[e] += 1
    return [c / len(masks) for c in counts]


def closest_pair(sel, r):
    """Smallest pairwise distance among the given bases (repeats give 0)."""
    pop = POP
    best = 0
    k = len(sel)
    for i in range(k):
        a = sel[i]
        for j in range(i + 1, k):
            o = pop[a & sel[j]]
            if o > best:
                best = o
                if best == r:
                    return 0
    return r - best


# ---------------------------------------------------- Kirchhoff (check only)
def _inverse(M):
    """Gauss-Jordan inverse with partial pivoting of a small dense matrix."""
    n = len(M)
    A = [[float(x) for x in row] + [1.0 if i == j else 0.0 for j in range(n)]
         for i, row in enumerate(M)]
    for col in range(n):
        piv = max(range(col, n), key=lambda i: abs(A[i][col]))
        if abs(A[piv][col]) < 1e-12:
            raise ValueError("singular matrix (graph not connected?)")
        A[col], A[piv] = A[piv], A[col]
        p = A[col][col]
        A[col] = [x / p for x in A[col]]
        for i in range(n):
            if i != col and A[i][col] != 0.0:
                f = A[i][col]
                A[i] = [x - f * y for x, y in zip(A[i], A[col])]
    return [row[n:] for row in A]


def kirchhoff_marginals(n, edges):
    """P(edge in a uniform spanning tree) = effective resistance of the edge (Kirchhoff).

    Uses the inverse of the Laplacian with vertex 0 grounded. Used only as an
    independent check on the brute-force enumeration.
    """
    L = [[0.0] * n for _ in range(n)]
    for u, v in edges:
        L[u][u] += 1
        L[v][v] += 1
        L[u][v] -= 1
        L[v][u] -= 1
    inv = _inverse([row[1:] for row in L[1:]])
    G = [[0.0] * n for _ in range(n)]
    for i in range(1, n):
        for j in range(1, n):
            G[i][j] = inv[i - 1][j - 1]
    return [G[u][u] + G[v][v] - 2 * G[u][v] for u, v in edges]


# --------------------------------------------------------- small graph zoo
def cycle(n):
    """Cycle on n vertices."""
    return n, [(i, (i + 1) % n) for i in range(n)]


def wheel(k):
    """Hub vertex 0 joined to a rim cycle on vertices 1..k."""
    edges = [(0, i) for i in range(1, k + 1)]
    edges += [(i, i % k + 1) for i in range(1, k + 1)]
    return k + 1, edges


def ladder(length):
    """2 x length grid graph."""
    edges = []
    for row in range(2):
        edges += [(row * length + c, row * length + c + 1) for c in range(length - 1)]
    edges += [(c, length + c) for c in range(length)]
    return 2 * length, edges


def complete(n):
    """Complete graph K_n."""
    return n, list(itertools.combinations(range(n), 2))


def complete_bipartite(a, b):
    """Complete bipartite graph K_{a,b}."""
    return a + b, [(i, a + j) for i in range(a) for j in range(b)]


def petersen():
    """Petersen graph (outer 5-cycle, inner pentagram, 5 spokes)."""
    edges = [(i, (i + 1) % 5) for i in range(5)]
    edges += [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    edges += [(i, i + 5) for i in range(5)]
    return 10, edges


def cube():
    """3-dimensional hypercube Q3."""
    edges = [(u, u ^ (1 << b)) for u in range(8) for b in range(3) if u < u ^ (1 << b)]
    return 8, edges


def theta(paths, length):
    """Two terminals (0 and 1) joined by several internally disjoint paths."""
    edges, nxt = [], 2
    for _ in range(paths):
        walk = [0] + list(range(nxt, nxt + length - 1)) + [1]
        nxt += length - 1
        edges += list(zip(walk[:-1], walk[1:]))
    return nxt, edges


def doubled_path(n):
    """Path on n vertices where every edge has a parallel copy (a multigraph)."""
    edges = []
    for i in range(n - 1):
        edges += [(i, i + 1), (i, i + 1)]
    return n, edges


def necklace(count, size):
    """A chain of cycles of the given size, consecutive cycles sharing one vertex."""
    edges, anchor, nxt = [], 0, 1
    for _ in range(count):
        cyc = [anchor] + list(range(nxt, nxt + size - 1))
        nxt += size - 1
        edges += [(cyc[i], cyc[(i + 1) % size]) for i in range(size)]
        anchor = cyc[size // 2]
    return nxt, edges


def dumbbell():
    """Two copies of K4 joined through a middle vertex by a path of two edges."""
    left = list(itertools.combinations(range(4), 2))
    right = [(u + 4, v + 4) for u, v in left]
    return 9, left + right + [(3, 8), (8, 4)]


def random_graphs(rng, count, n, p, m_lo, m_hi):
    """Seeded Erdos-Renyi graphs, kept only if connected with m_lo..m_hi edges.

    rng is a random.Random instance.
    """
    out = []
    while len(out) < count:
        edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
        if m_lo <= len(edges) <= m_hi and is_connected(n, edges):
            out.append((n, edges))
    return out
