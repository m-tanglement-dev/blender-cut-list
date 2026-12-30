"""Lengths are kept in millimetres; this turns them into text and back."""
import re
from fractions import Fraction

NAMES = {"MM": "mm", "CM": "cm", "IN": "inches"}


def fmt(mm, units, denom=16):
    if units == "MM":
        return f"{mm:.1f}".removesuffix(".0")
    if units == "CM":
        s = f"{mm / 10:.2f}"
        return s[:-1] if s.endswith("0") else s
    total = Fraction(round(mm / 25.4 * denom), denom)
    whole, rest = divmod(total.numerator, total.denominator)
    if not rest:
        return f'{whole}"'
    f = f"{rest}/{total.denominator}"
    return f'{whole} {f}"' if whole else f'{f}"'


def parse(text, units):
    """'720', '96', '3/4', '30 1/2', '8 ft', '600 mm' -> mm, or None."""
    s = str(text).strip().lower().replace(",", ".")
    if not s:
        return None
    m = re.fullmatch(r"(?:(\d+(?:\.\d*)?)(?:\s+|$|(?=[a-z\"'])))?(?:(\d+)\s*/\s*(\d+))?\s*(mm|cm|m|in|\"|ft|')?", s)
    if not m or (m[1] is None and m[2] is None) or m[3] == "0":
        return None
    value = float(m[1] or 0) + (int(m[2]) / int(m[3]) if m[2] else 0)
    unit = m[4] or {"MM": "mm", "CM": "cm", "IN": "in"}[units]
    return value * {"mm": 1, "cm": 10, "m": 1000, "in": 25.4, '"': 25.4, "ft": 304.8, "'": 304.8}[unit]
