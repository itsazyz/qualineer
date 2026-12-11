"""Renders the engines' Plotly JSON to static PNG / SVG / PDF with matplotlib (no browser needed).

Supports exactly the subset the engines emit: bar, scatter, box, heatmap traces; line shapes; annotations
(text boxes and arrows); secondary y-axis; log and category axes. Arabic text is shaped and reordered.
"""
from __future__ import annotations

import io
import re
from functools import lru_cache
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, to_rgba  # noqa: E402

from ..config import FONTS_DIR  # noqa: E402

_ARABIC = re.compile(r"[؀-ۿ]")


@lru_cache(maxsize=1)
def _setup_fonts() -> str:
    family = "DejaVu Sans"
    for name in ("IBMPlexSansArabic-Regular.ttf", "IBMPlexSansArabic-Bold.ttf"):
        path = FONTS_DIR / name
        if path.exists():
            font_manager.fontManager.addfont(str(path))
            family = "IBM Plex Sans Arabic"
    plt.rcParams.update({"font.family": [family, "DejaVu Sans"], "pdf.fonttype": 42, "svg.fonttype": "path", "axes.unicode_minus": False})
    return family


_NATIVE_LAYOUT = tuple(int(p) for p in matplotlib.__version__.split(".")[:2]) >= (3, 11)


def _plain(text: Any) -> str:
    s = re.sub(r"<br\s*/?>", "\n", str(text if text is not None else ""))
    return re.sub(r"</?b>", "", s)


def shape_text(text: Any) -> str:
    """Text for matplotlib. Matplotlib 3.11+ shapes Arabic and applies bidi itself; older versions need help."""
    s = _plain(text)
    if _NATIVE_LAYOUT or not _ARABIC.search(s):
        return s
    return visual_rtl(s)


def visual_rtl(text: Any) -> str:
    """Joins Arabic letters and reorders them visually, for renderers without text shaping (fpdf2)."""
    s = _plain(text)
    if not _ARABIC.search(s):
        return s
    import arabic_reshaper

    try:
        from bidi import get_display
    except ImportError:  # python-bidi < 0.5
        from bidi.algorithm import get_display
    return "\n".join(get_display(arabic_reshaper.reshape(line)) for line in s.split("\n"))


def _color(c: Any, default: str = "#1F6B45"):
    if c is None:
        return default
    if isinstance(c, str) and c.startswith("rgba("):
        nums = [float(x) for x in c[5:-1].split(",")]
        return (nums[0] / 255, nums[1] / 255, nums[2] / 255, nums[3])
    return c


def _cmap(scale) -> LinearSegmentedColormap:
    stops = [(float(p), to_rgba(_color(c))) for p, c in scale]
    return LinearSegmentedColormap.from_list("q", stops)


def _dash(d: str | None) -> str:
    return {"dash": "--", "dot": ":", "dashdot": "-."}.get(d or "", "-")


def _axis_text(ax_layout: dict) -> str:
    t = (ax_layout or {}).get("title")
    if isinstance(t, dict):
        return shape_text(t.get("text") or "")
    return shape_text(t or "")


def draw_figure(ax, fig: dict[str, Any]) -> None:
    layout = fig.get("layout", {})
    data = fig.get("data", [])
    ax2 = None
    xl, yl = layout.get("xaxis", {}), layout.get("yaxis", {})
    categorical_x: list[str] = []

    def xpos(values):
        out = []
        for v in values:
            if isinstance(v, str):
                if v not in categorical_x:
                    categorical_x.append(v)
                out.append(categorical_x.index(v))
            else:
                out.append(v)
        return out

    bar_traces = [t for t in data if t.get("type") == "bar" and t.get("orientation", "v") == "v"]
    group = layout.get("barmode") == "group" and len(bar_traces) > 1
    stack_base: dict[Any, float] = {}
    box_i = 0
    for t in data:
        kind = t.get("type", "scatter")
        target = ax
        if t.get("yaxis") == "y2":
            if ax2 is None:
                ax2 = ax.twinx()
            target = ax2
        name = shape_text(t.get("name") or "")
        if kind == "bar":
            color = t.get("marker", {}).get("color")
            colors = [_color(c) for c in color] if isinstance(color, list) else _color(color)
            if t.get("orientation") == "h":
                ys = [shape_text(y) if isinstance(y, str) else y for y in t["y"]]
                target.barh(ys, t["x"], left=t.get("base"), color=colors, label=name)
            else:
                xs = xpos(t["x"])
                if group:
                    k = bar_traces.index(t)
                    w = 0.8 / len(bar_traces)
                    xs = [x - 0.4 + w * (k + 0.5) for x in xs]
                    target.bar(xs, t["y"], width=w, color=colors, label=name)
                elif layout.get("barmode") == "stack":
                    bottoms = [stack_base.get(x, 0.0) for x in xs]
                    target.bar(xs, t["y"], bottom=bottoms, color=colors, label=name, width=0.7)
                    for x, y in zip(xs, t["y"]):
                        stack_base[x] = stack_base.get(x, 0.0) + (y or 0)
                else:
                    numeric_x = sorted({x for x in xs if isinstance(x, (int, float))})
                    if categorical_x or len(numeric_x) < 2:
                        width = 0.7
                    else:  # histogram-style bars on a numeric axis: touch each other
                        width = min(b - a for a, b in zip(numeric_x, numeric_x[1:])) * 0.95
                    target.bar(xs, t["y"], bottom=t.get("base"), color=colors, label=name, width=width)
        elif kind == "scatter":
            mode = t.get("mode", "lines+markers")
            xs = xpos(t.get("x", []))
            ys = t.get("y", [])
            line = t.get("line", {})
            marker = t.get("marker", {})
            if t.get("name") == "edges" or "lines" in mode:
                segx, segy = [], []
                for x, y in zip(xs, ys):
                    if x is None or y is None:
                        if segx:
                            target.plot(segx, segy, color=_color(line.get("color"), "#1B2620"), linestyle=_dash(line.get("dash")),
                                        linewidth=line.get("width", 2) * 0.8, label=name if name and name != "edges" else None)
                            name = ""
                        segx, segy = [], []
                    else:
                        segx.append(x)
                        segy.append(y)
                if segx:
                    target.plot(segx, segy, color=_color(line.get("color"), "#1B2620"), linestyle=_dash(line.get("dash")),
                                linewidth=line.get("width", 2) * 0.8, label=name if name and name != "edges" else None)
            if "markers" in mode and marker.get("size", 6) > 2:
                mc = marker.get("color")
                colors = [_color(c) for c in mc] if isinstance(mc, list) else _color(mc)
                pts = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
                if pts:
                    target.scatter([p[0] for p in pts], [p[1] for p in pts], s=(marker.get("size", 7) ** 2) * 0.6, c=colors, zorder=3,
                                   label=None if "lines" in mode else name)
        elif kind == "box":
            ys = [v for v in t.get("y", []) if v is not None]
            bp = ax.boxplot([ys], positions=[box_i], widths=0.5, patch_artist=True)
            for patch in bp["boxes"]:
                patch.set_facecolor(to_rgba(_color(t.get("marker", {}).get("color")), 0.35))
            categorical_x.append(t.get("name") or str(box_i))
            box_i += 1
        elif kind == "heatmap":
            z = t["z"]
            zmin = t.get("zmin", min(min(r) for r in z))
            zmax = t.get("zmax", max(max(r) for r in z))
            ax.imshow(z, cmap=_cmap(t.get("colorscale") or [[0, "#F2F6F3"], [1, "#1F6B45"]]), vmin=zmin, vmax=zmax if zmax > zmin else zmin + 1,
                      aspect="auto", origin="lower")
            ax.set_xticks(range(len(t["x"])), [shape_text(v) for v in t["x"]])
            ax.set_yticks(range(len(t["y"])), [shape_text(v) for v in t["y"]])
            for i, row in enumerate(t.get("text") or []):
                for j, txt in enumerate(row):
                    if txt:
                        ax.text(j, i, shape_text(txt), ha="center", va="center", fontsize=8)
    if categorical_x:
        ax.set_xticks(range(len(categorical_x)), [shape_text(c) for c in categorical_x],
                      rotation=abs(xl.get("tickangle", 0)) or (30 if len(categorical_x) > 6 else 0), ha="right" if len(categorical_x) > 6 else "center")
    for shape in layout.get("shapes", []):
        if shape.get("type") != "line":
            continue
        ln = shape.get("line", {})
        tgt = ax2 if shape.get("yref") == "y2" and ax2 is not None else ax
        kw = dict(color=_color(ln.get("color"), "#5E6B64"), linestyle=_dash(ln.get("dash")), linewidth=ln.get("width", 1.5) * 0.8)
        if shape.get("xref") == "paper":
            tgt.axhline(shape["y0"], **kw)
        elif shape.get("yref") == "paper":
            tgt.axvline(shape["x0"], **kw)
        else:
            tgt.plot([shape["x0"], shape["x1"]], [shape["y0"], shape["y1"]], **kw)
    for a in layout.get("annotations", []):
        text = shape_text(a.get("text", ""))
        font = a.get("font", {})
        if a.get("showarrow") and a.get("axref") == "x":
            # standoff/startstandoff (px) keep arrowheads clear of the boxes they point at
            ax.annotate("", xy=(a["x"], a["y"]), xytext=(a["ax"], a["ay"]),
                        arrowprops=dict(arrowstyle="-|>", color=_color(a.get("arrowcolor"), "#5E6B64"), lw=a.get("arrowwidth", 1.2),
                                        shrinkA=a.get("startstandoff", 0) * 0.75, shrinkB=a.get("standoff", 0) * 0.75))
            continue
        if not text:
            continue
        tgt = ax2 if a.get("yref") == "y2" and ax2 is not None else ax
        bbox = None
        if a.get("bordercolor"):
            bbox = dict(boxstyle="round,pad=0.35", fc=_color(a.get("bgcolor"), "#FFFFFF"), ec=_color(a.get("bordercolor")), lw=0.8)
        ha = {"left": "left", "right": "right"}.get(a.get("xanchor", "center"), "center")
        if a.get("xref") == "paper" or a.get("yref") == "paper":
            trans = ax.get_yaxis_transform() if a.get("xref") == "paper" else ax.get_xaxis_transform()
            tgt.text(a["x"], a["y"], text, transform=trans if tgt is ax else tgt.get_yaxis_transform(), ha=ha,
                     va="bottom", fontsize=font.get("size", 10) * 0.75, color=_color(font.get("color"), "#1B2620"))
        else:
            dy = a.get("yshift", 0)
            tgt.annotate(text, (a["x"], a["y"]), xytext=(0, dy * 0.7), textcoords="offset points", ha=ha, va="center",
                         fontsize=font.get("size", 10) * 0.75, color=_color(font.get("color"), "#1B2620"), bbox=bbox)
    if xl.get("visible") is False:
        ax.axis("off")
    else:
        ax.set_xlabel(_axis_text(xl))
        ax.set_ylabel(_axis_text(yl))
        if yl.get("type") == "log":
            ax.set_yscale("log")
        if yl.get("range"):
            ax.set_ylim(*yl["range"])
        if xl.get("range"):
            ax.set_xlim(*xl["range"])
        if ax2 is not None:
            y2 = layout.get("yaxis2", {})
            ax2.set_ylabel(_axis_text(y2))
            if y2.get("range"):
                ax2.set_ylim(*y2["range"])
        ax.grid(axis="y", color="#E3E8E4", linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        handles, labels = ax.get_legend_handles_labels()
        if ax2 is not None:
            h2, l2 = ax2.get_legend_handles_labels()
            handles, labels = handles + h2, labels + l2
        if layout.get("showlegend", True) and any(labels):
            ax.legend(handles, labels, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.42 if len(categorical_x) > 6 else -0.18), ncol=min(4, len(labels)))
    if xl.get("visible") is False and xl.get("range"):
        ax.set_xlim(*xl["range"])
        ax.set_ylim(*yl.get("range", ax.get_ylim()))
    if (yl.get("scaleanchor") == "x"):
        ax.set_aspect("equal", adjustable="datalim")


def render_charts(charts: list[dict[str, Any]], lang: str, fmt: str) -> bytes:
    """All charts of a result stacked into one image/document."""
    _setup_fonts()
    heights = [max(3.2, (c["figures"][lang]["layout"].get("height", 380)) / 100) for c in charts]
    fig, axes = plt.subplots(len(charts), 1, figsize=(10, sum(heights) + 0.6 * len(charts)), gridspec_kw={"height_ratios": heights}, squeeze=False)
    for ax, chart in zip(axes[:, 0], charts):
        draw_figure(ax, chart["figures"][lang])
        ax.set_title(shape_text(chart["title"][lang]), loc="right" if lang == "ar" else "left", fontsize=12, color="#1B2620", pad=10)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, dpi=160 if fmt == "png" else None, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()
