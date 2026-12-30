"""The cut list as rows and CSV. Shared with the free add-on."""
import csv
import pathlib

from . import units as u
from .parts import group


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def cut_list(parts, unit, denom=16):
    """Numbered groups of equal parts and the rows that print them."""
    groups = group(parts)
    rows = []
    for n, g in enumerate(groups, 1):
        p = g[0]
        L, W, T = (u.fmt(v, unit, denom) for v in p.size)
        notes = []
        if p.shaped or p.round:
            notes.append("round" if p.round else "shaped")
        if p.recesses:
            notes.append("grooves")
        for things, word in ((p.holes, "hole"), (p.edge_holes, "edge hole")):
            if things:
                notes.append(f"{len(things)} {word}{'s' if len(things) > 1 else ''}")
        if p.grain != "LENGTH":
            notes.append({"WIDTH": "grain across", "FREE": "grain any way"}[p.grain])
        rows.append((n, "; ".join(x.name for x in g), len(g), L, W, T, p.material, ", ".join(notes)))
    return groups, rows


CUT_HEAD = ["Number", "Parts", "Quantity", "Length", "Width", "Thickness", "Material", "Note"]


def write_table(out, parts, notes, settings):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    groups, rows = cut_list(parts, settings["units"], settings.get("denom", 16))
    write_csv(out / "parts.csv", CUT_HEAD, rows)
    (out / "report.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    return rows
