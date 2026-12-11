"""Plotly figure builders shared by all engines.

Engines only emit a small, well-defined subset of Plotly (bar, scatter, box, heatmap, shapes,
annotations) so the same JSON renders interactively in the browser and statically in exports.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

FONT = "IBM Plex Sans, IBM Plex Sans Arabic, Segoe UI, sans-serif"
INK = "#1B2620"
MUTED = "#5E6B64"
GRID = "#E3E8E4"
ACCENT = "#1F6B45"
ACCENT_SOFT = "#8DBB9C"
NEUTRAL = "#A9B5AD"
AMBER = "#B25E09"
DANGER = "#B42318"
INFO = "#2F5D8A"
SERIES = [ACCENT, "#2F5D8A", AMBER, "#6B5B95", "#4F7F7A", "#8C6D46", "#9C3F5A", "#56624F"]
HEAT = [[0.0, "#F2F6F3"], [0.5, "#8DBB9C"], [1.0, "#1F6B45"]]
RISK_COLORS = {"low": "#CFE3D5", "medium": "#F3DFA2", "high": "#F0B27A", "critical": "#E8857A"}


def tr(lang: str, en: str, ar: str) -> str:
    return ar if lang == "ar" else en


def layout(x_title: str | None = None, y_title: str | None = None, y2_title: str | None = None,
           *, height: int = 380, legend: bool = True, x_type: str | None = None, y_type: str | None = None,
           y_range: list[float] | None = None, y2_range: list[float] | None = None, barmode: str | None = None,
           x_tickangle: int | None = None, margin_l: int = 60) -> dict[str, Any]:
    axis = {"gridcolor": GRID, "zerolinecolor": GRID, "linecolor": "#C7D0CA", "tickfont": {"color": MUTED}, "automargin": True}
    lay: dict[str, Any] = {
        "font": {"family": FONT, "size": 13, "color": INK},
        "paper_bgcolor": "#FFFFFF",
        "plot_bgcolor": "#FFFFFF",
        "height": height,
        "margin": {"l": margin_l, "r": 60 if y2_title else 24, "t": 16, "b": 60},
        "xaxis": {**axis, "title": {"text": x_title or ""}},
        "yaxis": {**axis, "title": {"text": y_title or ""}},
        "showlegend": legend,
        "legend": {"orientation": "h", "y": -0.22, "x": 0},
        "hovermode": "closest",
    }
    if x_type:
        lay["xaxis"]["type"] = x_type
    if x_tickangle is not None:
        lay["xaxis"]["tickangle"] = x_tickangle
    if y_type:
        lay["yaxis"]["type"] = y_type
    if y_range:
        lay["yaxis"]["range"] = y_range
    if y2_title is not None:
        lay["yaxis2"] = {**axis, "title": {"text": y2_title}, "overlaying": "y", "side": "right", "showgrid": False}
        if y2_range:
            lay["yaxis2"]["range"] = y2_range
    if barmode:
        lay["barmode"] = barmode
    return lay


def bar(x, y, name: str, color: Any = ACCENT, *, yaxis: str | None = None, orientation: str = "v",
        base=None, text=None, hover: str | None = None) -> dict[str, Any]:
    t: dict[str, Any] = {"type": "bar", "x": list(x), "y": list(y), "name": name, "marker": {"color": color},
                         "orientation": orientation}
    if yaxis:
        t["yaxis"] = yaxis
    if base is not None:
        t["base"] = list(base)
    if text is not None:
        t["text"] = list(text)
        t["textposition"] = "auto"
    if hover:
        t["hovertemplate"] = hover
    return t


def line(x, y, name: str, color: str = INK, *, mode: str = "lines+markers", dash: str | None = None,
         yaxis: str | None = None, width: float = 2, marker_color: Any = None, marker_size: int = 7,
         text=None, hover: str | None = None) -> dict[str, Any]:
    t: dict[str, Any] = {"type": "scatter", "mode": mode, "x": list(x), "y": list(y), "name": name,
                         "line": {"color": color, "width": width}, "marker": {"color": marker_color or color, "size": marker_size}}
    if dash:
        t["line"]["dash"] = dash
    if yaxis:
        t["yaxis"] = yaxis
    if text is not None:
        t["text"] = list(text)
    if hover:
        t["hovertemplate"] = hover
    return t


def markers(x, y, name: str, color: Any = ACCENT, size: int = 9, symbol: str = "circle", text=None) -> dict[str, Any]:
    t = {"type": "scatter", "mode": "markers", "x": list(x), "y": list(y), "name": name,
         "marker": {"color": color, "size": size, "symbol": symbol}}
    if text is not None:
        t["text"] = list(text)
    return t


def hline(y: float, color: str, label: str | None = None, dash: str = "dash", yref: str = "y") -> tuple[dict, dict | None]:
    shape = {"type": "line", "xref": "paper", "x0": 0, "x1": 1, "yref": yref, "y0": y, "y1": y,
             "line": {"color": color, "width": 1.5, "dash": dash}}
    ann = None
    if label:
        ann = {"xref": "paper", "x": 1, "yref": yref, "y": y, "text": label, "showarrow": False,
               "xanchor": "right", "yanchor": "bottom", "font": {"size": 11, "color": color}}
    return shape, ann


def vline(x: float, color: str, label: str | None = None, dash: str = "dash") -> tuple[dict, dict | None]:
    shape = {"type": "line", "yref": "paper", "y0": 0, "y1": 1, "xref": "x", "x0": x, "x1": x,
             "line": {"color": color, "width": 1.5, "dash": dash}}
    ann = None
    if label:
        ann = {"yref": "paper", "y": 1, "xref": "x", "x": x, "text": label, "showarrow": False,
               "xanchor": "left", "yanchor": "top", "font": {"size": 11, "color": color}}
    return shape, ann


def with_lines(lay: dict[str, Any], *pairs: tuple[dict, dict | None]) -> dict[str, Any]:
    lay.setdefault("shapes", [])
    lay.setdefault("annotations", [])
    for shape, ann in pairs:
        lay["shapes"].append(shape)
        if ann:
            lay["annotations"].append(ann)
    return lay


def figure(data: list[dict[str, Any]], lay: dict[str, Any]) -> dict[str, Any]:
    return {"data": data, "layout": lay}


def heatmap(z: list[list[float]], x: list[str], y: list[str], name: str, *, text: list[list[str]] | None = None,
            colorscale=None, zmin: float | None = None, zmax: float | None = None) -> dict[str, Any]:
    t: dict[str, Any] = {"type": "heatmap", "z": z, "x": x, "y": y, "name": name,
                         "colorscale": colorscale or HEAT, "showscale": False, "xgap": 2, "ygap": 2}
    if text is not None:
        t["text"] = text
        t["texttemplate"] = "%{text}"
    if zmin is not None:
        t["zmin"] = zmin
    if zmax is not None:
        t["zmax"] = zmax
    return t


def blank_layout(height: int = 460, x_range=None, y_range=None) -> dict[str, Any]:
    hidden = {"visible": False, "showgrid": False, "zeroline": False}
    lay = layout(height=height, legend=False)
    lay["xaxis"] = {**hidden, **({"range": x_range} if x_range else {})}
    lay["yaxis"] = {**hidden, **({"range": y_range} if y_range else {})}
    lay["margin"] = {"l": 10, "r": 10, "t": 10, "b": 10}
    lay["hovermode"] = False
    return lay


def node_annotation(x: float, y: float, text: str, *, color: str = INK, border: str = ACCENT, bg: str = "#FFFFFF",
                    size: int = 11) -> dict[str, Any]:
    return {"x": x, "y": y, "xref": "x", "yref": "y", "text": text, "showarrow": False, "font": {"size": size, "color": color},
            "bgcolor": bg, "bordercolor": border, "borderwidth": 1, "borderpad": 4}


def arrow_annotation(x0: float, y0: float, x1: float, y1: float, color: str = MUTED) -> dict[str, Any]:
    return {"x": x1, "y": y1, "ax": x0, "ay": y0, "xref": "x", "yref": "y", "axref": "x", "ayref": "y",
            "text": "", "showarrow": True, "arrowhead": 3, "arrowsize": 1, "arrowwidth": 1.4, "arrowcolor": color}


def short(text: str, n: int = 26) -> str:
    text = str(text)
    return text if len(text) <= n else text[: n - 1] + "…"


def tree_figure(nodes: list[tuple[str, str, str | None]], *, highlight: set[str] | None = None,
                sublabels: dict[str, str] | None = None) -> dict[str, Any]:
    """Layered top-down tree. nodes: (id, label, parent_id)."""
    children: dict[str | None, list[str]] = defaultdict(list)
    labels = {}
    for nid, label, parent in nodes:
        children[parent].append(nid)
        labels[nid] = label
    roots = children[None]
    pos: dict[str, tuple[float, float]] = {}
    counter = [0.0]

    def place(nid: str, depth: int) -> float:
        kids = children.get(nid, [])
        if not kids:
            x = counter[0]
            counter[0] += 1
        else:
            xs = [place(k, depth + 1) for k in kids]
            x = sum(xs) / len(xs)
        pos[nid] = (x, -depth)
        return x

    for r in roots:
        place(r, 0)
    edge_x: list[Any] = []
    edge_y: list[Any] = []
    for nid, _label, parent in nodes:
        if parent and parent in pos and nid in pos:
            (x0, y0), (x1, y1) = pos[parent], pos[nid]
            ym = (y0 + y1) / 2
            edge_x += [x0, x0, x1, x1, None]
            edge_y += [y0, ym, ym, y1, None]
    highlight = highlight or set()
    anns = []
    for nid, (x, y) in pos.items():
        text = short(labels[nid], 22)
        if sublabels and nid in sublabels:
            text += f"<br>{sublabels[nid]}"
        hot = nid in highlight
        anns.append(node_annotation(x, y, text, border=DANGER if hot else ACCENT, bg="#FDF1EF" if hot else "#FFFFFF"))
    width = max(counter[0], 1)
    depth = max((-y for _, y in pos.values()), default=0)
    lay = blank_layout(height=max(320, int(140 * (depth + 1))), x_range=[-0.8, width - 0.2], y_range=[-depth - 0.6, 0.6])
    lay["annotations"] = anns
    edges = {"type": "scatter", "mode": "lines", "x": edge_x, "y": edge_y, "line": {"color": "#9AA8A0", "width": 1.4},
             "hoverinfo": "skip", "name": "edges"}
    return figure([edges], lay)
