"""Graph data for a solved problem: the function and its derivative."""
import io
import math

import numpy as np
import sympy as sp

from app.math_engine import X, parse

X_MIN, X_MAX, POINTS = -5.0, 5.0, 241
Y_LIMIT = 50.0


def _values(expr: sp.Expr, xs: np.ndarray) -> list[float | None]:
    fn = sp.lambdify(X, expr, modules=["numpy"])
    with np.errstate(all="ignore"):
        raw = np.asarray(fn(xs), dtype=complex) * np.ones_like(xs)
    out: list[float | None] = []
    for v in raw:
        if not np.isfinite(v) or abs(v.imag) > 1e-9 or abs(v.real) > Y_LIMIT:
            out.append(None)
        else:
            out.append(round(float(v.real), 5))
    return out


def graph_data(problem: dict) -> dict:
    f = parse(problem["expression"])
    df = parse(problem["reference_derivative"])
    xs = np.linspace(X_MIN, X_MAX, POINTS)
    return {
        "x": [round(float(v), 4) for v in xs],
        "f": _values(f, xs),
        "df": _values(df, xs),
        "f_latex": sp.latex(f),
        "df_latex": sp.latex(df),
        "x_min": X_MIN, "x_max": X_MAX, "y_limit": Y_LIMIT,
    }


def graph_png(data: dict, title: str = "Function and derivative") -> bytes:
    """The two curves as a PNG on graph paper, for emails (Gmail does not show SVG images)."""
    from PIL import Image, ImageDraw, ImageFont

    scale, w, h = 2, 1200, 680
    left, right, top, bottom = 84, 40, 140, 76
    W, H = w * scale, h * scale
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    def font(size):
        try:
            return ImageFont.load_default(size=size * scale)
        except TypeError:
            return ImageFont.load_default()

    ys = [v for key in ("f", "df") for v in data[key] if v is not None] or [0.0]
    y_lo, y_hi = min(ys + [0.0]), max(ys + [0.0])
    if y_hi - y_lo < 1e-9:
        y_lo, y_hi = y_lo - 1, y_hi + 1
    margin = (y_hi - y_lo) * 0.06
    y_lo, y_hi = y_lo - margin, y_hi + margin

    def sx(x): return scale * (left + (x - data["x_min"]) / (data["x_max"] - data["x_min"]) * (w - left - right))
    def sy(y): return scale * (h - bottom - (y - y_lo) / (y_hi - y_lo) * (h - top - bottom))

    grid, axis, ink, muted = "#E6EBF1", "#C3CCD9", "#15203B", "#4A5570"
    for x in range(int(data["x_min"]), int(data["x_max"]) + 1):
        draw.line([(sx(x), sy(y_hi)), (sx(x), sy(y_lo))], fill=grid, width=scale)
    step = _nice_step((y_hi - y_lo) / 6)
    y = step * math.ceil(y_lo / step)
    while y <= y_hi:
        draw.line([(sx(data["x_min"]), sy(y)), (sx(data["x_max"]), sy(y))], fill=grid, width=scale)
        draw.text((sx(data["x_min"]) - 12 * scale, sy(y)), f"{y:g}", fill=muted, font=font(22), anchor="rm")
        y += step
    if y_lo <= 0 <= y_hi:
        draw.line([(sx(data["x_min"]), sy(0)), (sx(data["x_max"]), sy(0))], fill=axis, width=2 * scale)
    if data["x_min"] <= 0 <= data["x_max"]:
        draw.line([(sx(0), sy(y_hi)), (sx(0), sy(y_lo))], fill=axis, width=2 * scale)
    for x in range(int(data["x_min"]), int(data["x_max"]) + 1):
        draw.text((sx(x), sy(y_lo) + 14 * scale), f"{x}", fill=muted, font=font(22), anchor="mt")

    def curve(values, colour, dashed):
        run = []
        for x, v in list(zip(data["x"], values)) + [(None, None)]:
            if v is None:
                if len(run) > 1:
                    if dashed:
                        for i in range(0, len(run) - 1, 2):
                            draw.line(run[i:i + 2], fill=colour, width=4 * scale)
                    else:
                        draw.line(run, fill=colour, width=4 * scale, joint="curve")
                run = []
            else:
                run.append((sx(x), sy(v)))

    curve(data["f"], "#2441C4", dashed=False)
    curve(data["df"], "#C2410C", dashed=True)

    draw.text((left * scale, 22 * scale), title, fill=ink, font=font(32))
    key_y = 96 * scale
    draw.line([(left * scale, key_y), ((left + 40) * scale, key_y)], fill="#2441C4", width=4 * scale)
    draw.text(((left + 52) * scale, key_y), "f(x)", fill=ink, font=font(24), anchor="lm")
    for i in range(0, 40, 12):
        draw.line([((left + 140 + i) * scale, key_y), ((left + 147 + i) * scale, key_y)], fill="#C2410C", width=4 * scale)
    draw.text(((left + 192) * scale, key_y), "f'(x), the derivative", fill=ink, font=font(24), anchor="lm")

    out = io.BytesIO()
    img.resize((w, h), Image.LANCZOS).save(out, format="PNG", optimize=True)
    return out.getvalue()


def _nice_step(raw: float) -> float:
    power = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for m in (1, 2, 5, 10):
        if raw <= m * power:
            return m * power
    return 10 * power
