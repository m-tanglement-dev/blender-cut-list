"""One mesh (world coordinates in mm) -> parts with their length, width, thickness, outline and holes."""
import math
from dataclasses import dataclass, field


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def newell(pts):
    x = y = z = 0.0
    for i, p in enumerate(pts):
        q = pts[i - 1]
        x += (q[1] - p[1]) * (q[2] + p[2])
        y += (q[2] - p[2]) * (q[0] + p[0])
        z += (q[0] - p[0]) * (q[1] + p[1])
    n = math.sqrt(x * x + y * y + z * z)
    return ((x / n, y / n, z / n) if n > 1e-12 else (0.0, 0.0, 0.0)), n / 2


@dataclass
class Part:
    name: str
    material: str
    verts: list
    faces: list
    tris: list
    size: tuple = (0.0, 0.0, 0.0)
    axes: tuple = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    origin: tuple = (0, 0, 0)
    volume: float = 0.0
    area: float = 0.0
    holes: list = field(default_factory=list)
    edge_holes: list = field(default_factory=list)
    recesses: list = field(default_factory=list)
    round: bool = False
    shaped: bool = False
    curved: bool = False
    closed: bool = True
    grain: str = "LENGTH"

    def local(self, p):
        d = sub(p, self.origin)
        return (dot(d, self.axes[0]), dot(d, self.axes[1]), dot(d, self.axes[2]))


def weld(verts, faces, tris, tol=0.01):
    index, out, remap = {}, [], []
    for v in verts:
        k = (round(v[0] / tol), round(v[1] / tol), round(v[2] / tol))
        if k not in index:
            index[k] = len(out)
            out.append(tuple(v))
        remap.append(index[k])
    nf = []
    for f in faces:
        g = [remap[i] for i in f]
        g = [a for n, a in enumerate(g) if a != g[n - 1]]
        if len(set(g)) >= 3:
            nf.append(g)
    nt = [t for t in ([remap[i] for i in t] for t in tris) if len(set(t)) == 3]
    return out, nf, nt


def pieces(faces):
    """Groups of faces that share corners."""
    parent = {}

    def find(i):
        while parent.setdefault(i, i) != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for f in faces:
        for i in f[1:]:
            parent[find(i)] = find(f[0])
    out = {}
    for n, f in enumerate(faces):
        out.setdefault(find(f[0]), []).append(n)
    return list(out.values())


def hull2d(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(p)
        return h[:-1]

    return half(pts) + half(pts[::-1])


def min_rect(pts):
    """Smallest rectangle round 2D points: (area, direction of one side, its two lengths)."""
    h = hull2d(pts)
    best = None
    for i in range(len(h)):
        ex, ey = h[i][0] - h[i - 1][0], h[i][1] - h[i - 1][1]
        n = math.hypot(ex, ey)
        if n < 1e-9:
            continue
        ex, ey = ex / n, ey / n
        a = [p[0] * ex + p[1] * ey for p in h]
        b = [-p[0] * ey + p[1] * ex for p in h]
        w, d = max(a) - min(a), max(b) - min(b)
        if best is None or w * d < best[0] - 1e-6:
            best = (w * d, (ex, ey), (w, d))
    return best or (0.0, (1.0, 0.0), (0.0, 0.0))


def round_outline(pts):
    """(centre, corner, radius) when the outline is a circle drawn with straight pieces, else None."""
    h = hull2d(pts)
    if len(h) < 12:
        return None
    cx, cy = sum(q[0] for q in h) / len(h), sum(q[1] for q in h) / len(h)
    r = [math.hypot(q[0] - cx, q[1] - cy) for q in h]
    step = max(math.dist(h[i], h[i - 1]) for i in range(len(h)))
    if max(r) - min(r) > 0.01 * max(r) or step > 0.6 * max(r):
        return None
    return (cx, cy), h, max(r)


def across_corners(p, own_axes):
    """A round part is as wide as the circle it was drawn from, not as the flats between its corners."""
    for k in (2, 0, 1):
        i, j = [n for n in range(3) if n != k]
        got = round_outline([(q[i], q[j]) for q in (p.local(v) for v in p.verts)])
        if not got:
            continue
        (cx, cy), h, r = got
        along = [tuple((q[0] - cx) / r * p.axes[i][n] + (q[1] - cy) / r * p.axes[j][n] for n in range(3)) for q in h]
        a_i = norm(max(along, key=lambda a: max(abs(dot(a, o)) for o in own_axes)))
        if dot(a_i, p.axes[i]) < 0:
            a_i = (-a_i[0], -a_i[1], -a_i[2])
        a_j = cross(p.axes[k], a_i)
        if dot(a_j, p.axes[j]) < 0:
            a_j = (-a_j[0], -a_j[1], -a_j[2])
        middle = [p.origin[n] + cx * p.axes[i][n] + cy * p.axes[j][n] for n in range(3)]
        axes, size = list(p.axes), list(p.size)
        axes[i], axes[j] = a_i, a_j
        size[i] = size[j] = 2 * r
        p.origin = tuple(middle[n] - r * a_i[n] - r * a_j[n] for n in range(3))
        p.axes, p.size, p.round = tuple(axes), tuple(size), True
        return


def basis(n):
    u = norm(cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0)))
    return u, cross(n, u)


def extent(verts, a):
    v = [dot(p, a) for p in verts]
    return min(v), max(v)


def min_box(verts, normals, own_axes):
    """Smallest box: try each face direction as one box axis. Ties go to the object's own axes."""
    found = []
    for n in [*own_axes, *normals]:
        u, v = basis(n)
        area, (ex, ey), _ = min_rect([(dot(p, u), dot(p, v)) for p in verts])
        a = tuple(u[i] * ex + v[i] * ey for i in range(3))
        axes = (n, a, cross(n, a))
        sizes = [hi - lo for lo, hi in (extent(verts, x) for x in axes)]
        found.append((sizes[0] * sizes[1] * sizes[2], axes, sizes))
    least = min(f[0] for f in found)

    def aligned(axes):
        return sum(max(abs(dot(a, o)) for o in own_axes) for a in axes)

    good = [f for f in found if f[0] <= least * 1.001 + 1e-6]
    return max(good, key=lambda f: (round(aligned(f[1]), 6), -f[0]))


def unique_normals(face_normals, areas, limit=80):
    seen = []
    for n, a in sorted(zip(face_normals, areas), key=lambda x: -x[1]):
        if a > 1e-6 and not any(abs(dot(n, m)) > 0.99999 for m in seen):
            seen.append(n)
            if len(seen) >= limit:
                break
    return seen


def analyse(name, material, verts, faces, tris, own_axes, grain="LENGTH"):
    """Returns (parts, notes). Loose pieces of one object are separate parts."""
    verts, faces, tris = weld(verts, faces, tris)
    if not faces:
        return [], [f"{name}: has no faces, so it is not listed. Delete it, or give it a shape."]
    groups = pieces(faces)
    out, notes = [], []
    if len(groups) > 1:
        notes.append(f"{name}: holds {len(groups)} loose pieces. Each one is listed as its own part.")
    for gi, g in enumerate(groups):
        label = name if len(groups) == 1 else f"{name} piece {gi + 1}"
        ids = sorted({i for n in g for i in faces[n]})
        at = {i: k for k, i in enumerate(ids)}
        p = Part(label, material, [verts[i] for i in ids], [[at[i] for i in faces[n]] for n in g],
                 [[at[i] for i in t] for t in tris if t[0] in at], grain=grain)
        note = measure(p, own_axes)
        if note:
            notes.append(note)
        if p.size[2] >= 0.5:
            out.append(p)
    return out, notes


def measure(p, own_axes):
    normals, areas = zip(*(newell([p.verts[i] for i in f]) for f in p.faces))
    _, axes, sizes = min_box(p.verts, unique_normals(normals, areas), own_axes)
    order = sorted(range(3), key=lambda i: (-round(sizes[i], 3), -max(abs(a) for a in axes[i][:2])))
    a_l, a_w = (axes[order[0]], axes[order[1]])
    a_t = cross(a_l, a_w)
    # point the axes the same way on every part, so that equal parts read alike
    def pointing(a):
        k = max(range(3), key=lambda i: (round(abs(a[i]), 4), -i))
        return a if a[k] > 0 else (-a[0], -a[1], -a[2])

    a_l, a_t = pointing(a_l), pointing(a_t)
    a_w = cross(a_t, a_l)
    p.axes = (a_l, a_w, a_t)
    lows = [extent(p.verts, a)[0] for a in p.axes]
    p.origin = tuple(sum(lows[i] * p.axes[i][k] for i in range(3)) for k in range(3))
    p.size = tuple(sizes[order[i]] for i in range(3))
    if p.size[2] >= 0.5:
        across_corners(p, own_axes)
        a_t = p.axes[2]
    L, W, T = p.size
    if T < 0.5:
        return f"{p.name}: has no thickness, so it is not listed. Add a Solidify modifier with the board's thickness."
    edges = {}
    for f in p.faces:
        for i, a in enumerate(f):
            k = (min(a, f[i - 1]), max(a, f[i - 1]))
            edges[k] = edges.get(k, 0) + 1
    p.closed = all(c == 2 for c in edges.values())
    c = p.verts[0]
    signed = sum(dot(sub(p.verts[t[0]], c), cross(sub(p.verts[t[1]], c), sub(p.verts[t[2]], c))) for t in p.tris) / 6
    p.volume = abs(signed)
    p.area = sum(areas)
    level = [p.local(v)[2] for v in p.verts]
    side = {0: [], 1: []}
    for n, f in enumerate(p.faces):
        if abs(dot(normals[n], a_t)) > 0.995:
            z = sum(level[i] for i in f) / len(f)
            if z < 0.05:
                side[0].append(n)
            elif z > T - 0.05:
                side[1].append(n)
    flat = max(sum(areas[n] for n in side[s]) for s in side)
    if not p.closed:
        return f"{p.name}: the mesh has open edges. It is listed by its outer size; close the mesh for holes and shape."
    p.curved = flat * T < 0.5 * p.volume
    p.shaped = p.curved or p.volume < 0.9 * L * W * T
    at = [p.local(v) for v in p.verts]
    p.holes = find_holes(p, side, at)
    p.edge_holes = find_edge_holes(p, normals, at)
    p.recesses = find_recesses(p, normals, at, -1 if signed < 0 else 1)
    if p.curved:
        return f"{p.name}: is curved or round. It is listed by the board it is cut from; shape it from the part drawing."


def loops(p, face_ids):
    count = {}
    for n in face_ids:
        f = p.faces[n]
        for i, a in enumerate(f):
            count.setdefault((min(a, f[i - 1]), max(a, f[i - 1])), []).append(n)
    links = {}
    for (a, b), used in count.items():
        if len(used) == 1:
            links.setdefault(a, []).append(b)
            links.setdefault(b, []).append(a)
    seen, out = set(), []
    for start in links:
        if start in seen:
            continue
        loop, prev, cur = [], None, start
        while cur not in seen:
            seen.add(cur)
            loop.append(cur)
            step = [n for n in links[cur] if n != prev and n not in seen]
            if not step:
                break
            prev, cur = cur, step[0]
        out.append(loop)
    return out


def circle(at, loop, i=0, j=1):
    if len(loop) < 8:
        return None
    pts = [(at[n][i], at[n][j]) for n in loop]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    r = [math.hypot(x - cx, y - cy) for x, y in pts]
    mean = sum(r) / len(r)
    if max(r) - min(r) > 0.04 * mean + 0.02:
        return None
    return cx, cy, 2 * max(r)


def levels(p, at, x, y, d, beyond=-1.0, i=0, j=1, k=2):
    """How far in the corners lie that belong to a hole: inside its circle, and outside a narrower one on the same centre."""
    out = []
    for f in p.faces:
        r = [math.hypot(at[n][i] - x, at[n][j] - y) for n in f]
        if max(r) < d / 2 + 0.1:
            out += [at[n][k] for n, q in zip(f, r) if q > beyond]
    return out


def find_holes(p, side, at):
    """Round holes in the two faces: {x, y, d, depth (None = through), face, sunk (a countersink)}."""
    T = p.size[2]
    rims = {s: [c for c in (circle(at, lp) for lp in loops(p, side[s])) if c and c[2] < 0.9 * p.size[1]] for s in (0, 1)}
    out, used = [], set()

    def add(x, y, d, face, beyond=-1.0):
        deep = 0.0
        if face is not None:
            z = levels(p, at, x, y, d, beyond)
            deep = (T - min(z) if face == 1 else max(z)) if z else 0.0
            if deep < 0.05 and beyond < 0:
                return
        sunk = face is not None and deep < 0.05
        out.append({"x": x, "y": y, "d": d, "depth": None if face is None else deep, "face": face, "sunk": sunk})

    for x, y, d in rims[1]:
        k = next((k for k, (a, b, _) in enumerate(rims[0]) if math.hypot(a - x, b - y) < 0.2), None)
        if k is None:
            add(x, y, d, 1)
            continue
        used.add(k)
        e = rims[0][k][2]
        add(x, y, min(d, e), None)
        if abs(d - e) >= 0.2:  # counterbored or countersunk from the wider side
            add(x, y, max(d, e), 1 if d > e else 0, min(d, e) / 2 + 0.1)
    for k, (x, y, d) in enumerate(rims[0]):
        if k not in used:
            add(x, y, d, 0)
    return sorted(out, key=lambda h: (round(h["x"], 1), round(h["y"], 1), h["d"]))


EDGES = (("left", "right"), ("bottom", "top"))


def find_edge_holes(p, normals, at):
    """Round holes in the four edges, for dowels and screws: {x, y, up (from the back face), d, depth, edge}."""
    out = []
    for i, names in enumerate(EDGES):
        j = 1 - i
        for s, edge in enumerate(names):
            level = p.size[i] if s else 0.0
            ids = [n for n, f in enumerate(p.faces) if abs(dot(normals[n], p.axes[i])) > 0.995 and all(abs(at[v][i] - level) < 0.05 for v in f)]
            for c in (circle(at, lp, j, 2) for lp in loops(p, ids)):
                if not c or c[2] > 0.95 * p.size[2]:
                    continue
                along, up, d = c
                z = levels(p, at, along, up, d, i=j, j=2, k=i)
                deep = (level - min(z) if s else max(z)) if z else 0.0
                if deep >= 0.05:
                    out.append({"x": along if i else level, "y": level if i else along, "up": up, "d": d, "depth": deep, "edge": edge})
    return sorted(out, key=lambda h: (h["edge"], round(h["x"], 1), round(h["y"], 1)))


def triangle(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def find_recesses(p, normals, at, outward):
    """Grooves, rebates and pockets: flat floors below a face, {x0, y0, x1, y1, at (a point on the floor), depth, face}."""
    T = p.size[2]
    beside = {}
    for n, f in enumerate(p.faces):
        for i, a in enumerate(f):
            beside.setdefault((min(a, f[i - 1]), max(a, f[i - 1])), []).append(n)

    def rounded(n):
        """A strip of a curved wall: the next face turns away a little."""
        f = p.faces[n]
        near = (m for i, a in enumerate(f) for m in beside[(min(a, f[i - 1]), max(a, f[i - 1]))] if m != n)
        return any(0.82 < abs(dot(normals[n], normals[m])) < 0.9999 for m in near)

    floors = []
    for n, f in enumerate(p.faces):
        up = dot(normals[n], p.axes[2]) * outward
        z = at[f[0]][2]
        if abs(up) < 0.995 or z < 0.05 or z > T - 0.05 or rounded(n):
            continue
        if any(all(math.hypot(at[v][0] - h["x"], at[v][1] - h["y"]) < h["d"] / 2 + 0.1 for v in f) for h in p.holes):
            continue
        floors.append((up > 0, round(z, 1), f))
    out = []
    for key in sorted({f[:2] for f in floors}):
        here = [f[2] for f in floors if f[:2] == key]
        for g in pieces(here):
            pts = [at[v] for n in g for v in here[n]]
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            face = 1 if key[0] else 0
            corners = {v for n in g for v in here[n]}
            spot = max((t for t in p.tris if corners.issuperset(t)), key=lambda t: triangle(*(at[v] for v in t)), default=here[g[0]])
            out.append({"x0": min(xs), "y0": min(ys), "x1": max(xs), "y1": max(ys), "face": face, "at": tuple(sum(at[v][i] for v in spot) / len(spot) for i in (0, 1)),
                        "depth": T - pts[0][2] if face else pts[0][2]})
    return out
