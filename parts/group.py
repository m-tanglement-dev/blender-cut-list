"""Equal parts (same material, size within 0.2 mm, same shape and holes) are counted together."""
import math


def shape(p):
    """Points and holes in every way the same board can be laid down again: turned round or turned over, never mirrored."""
    L, W, T = p.size
    pts = [p.local(v) for v in p.verts]
    out = []
    for fx, fy, ft in ((0, 0, 0), (1, 1, 0), (0, 1, 1), (1, 0, 1)):
        flip = lambda x, y: (L - x if fx else x, W - y if fy else y)
        holes = [flip(h["x"], h["y"]) + (h["d"], h["depth"] or 0, -1 if h["face"] is None else h["face"] ^ ft) for h in p.holes]
        out.append((sorted(flip(x, y) + (T - z if ft else z,) for x, y, z in pts), sorted(holes)))
    return out


def close(a, b, tol=0.3):
    if len(a) != len(b):
        return False
    left = list(b)
    for q in a:
        k = next((i for i, r in enumerate(left) if all(abs(x - y) <= tol for x, y in zip(q, r))), None)
        if k is None:
            return False
        left.pop(k)
    return True


def same(a, b, shapes):
    if a.material != b.material or a.grain != b.grain or a.curved != b.curved:
        return False
    if any(abs(x - y) > 0.2 for x, y in zip(a.size, b.size)):
        return False
    if abs(a.volume - b.volume) > 0.002 * max(a.volume, 1) or len(a.holes) != len(b.holes) or len(a.edge_holes) != len(b.edge_holes):
        return False
    for p in (a, b):
        shapes.setdefault(id(p), shape(p))
    pts, holes = shapes[id(a)][0]
    return any(close(pts, q) and close(holes, h) for q, h in shapes[id(b)])


def group(parts):
    """[[part, ...]] in cut list order: by material, thickness, then biggest first."""
    out, shapes, buckets = [], {}, {}
    for p in sorted(parts, key=lambda p: (p.material, -round(p.size[2], 1), -p.size[0] * p.size[1], p.name)):
        near = buckets.get((p.material, round(p.size[0])), []) + buckets.get((p.material, round(p.size[0]) - 1), []) + \
            buckets.get((p.material, round(p.size[0]) + 1), [])
        found = next((g for g in near if same(g[0], p, shapes)), None)
        if found:
            found.append(p)
        else:
            out.append([p])
            buckets.setdefault((p.material, round(p.size[0])), []).append(out[-1])
    for g in out:
        g.sort(key=lambda p: p.name)
    return out
