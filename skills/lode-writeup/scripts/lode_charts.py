"""Charts for Lode write-ups.

Each function takes plain Python data (lists, dicts, NumPy arrays, pandas Series or DataFrames) and
returns markdown: a ``lode-chart`` block that Lode draws as an interactive chart. Put the string in
the page body where the chart belongs::

    from lode import charts        # or, from the lode-writeup skill's scripts folder: import lode_charts

    body = f'''## Result
    Net Sharpe peaks at 48h.

    {charts.line({"Gross": gross, "Net": net}, x=lookbacks, title="Net Sharpe peaks at 48h",
                 x_label="Lookback (hours)", y_label="Sharpe", highlight="Net")}
    '''

This file needs only the standard library, so it also works copied next to a script. The copy in
integrations/claude-code/skills/lode-writeup/scripts/lode_charts.py is kept identical by a test.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
from typing import Any, Iterable, Mapping, Optional, Sequence, Union

__all__ = ["line", "bar", "scatter", "intervals", "histogram", "heatmap"]

MAX_SERIES = 8
MAX_ROWS = 40
MAX_HEATMAP_SIDE = 40
MAX_SCATTER_POINTS = 2000

Line = Mapping[str, Any]
Names = Union[str, Sequence[str], None]


# -- Reading data -------------------------------------------------------------------------------


def _plain(value: Any) -> Any:
    """A NumPy or pandas scalar as a plain Python value."""
    if hasattr(value, "isoformat"):
        return value
    item = getattr(value, "item", None)
    return item() if callable(item) else value


def _list(values: Any) -> list[Any]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise ValueError(f"Expected a list of values, got {values!r}.")
    return list(values)


def _missing(value: Any) -> bool:
    """None, NaN, or pandas' NA and NaT. Those two go by name: comparing NA with itself has no truth value."""
    return value is None or type(value).__name__ in ("NAType", "NaTType") or bool(value != value)


def _number(value: Any, digits: int = 6) -> Optional[float]:
    """A finite number rounded to ``digits`` significant digits, or None for a missing value."""
    value = _plain(value)
    if _missing(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Expected a number, got {value!r}.") from None
    if math.isinf(number):
        raise ValueError("The data contains an infinite value; drop or cap it before charting.")
    if isinstance(value, int) or number.is_integer():
        return int(number)
    return float(f"{number:.{digits}g}")


def _position(value: Any) -> Union[int, float, str]:
    """An x value: a number, an ISO date, or a name."""
    value = _plain(value)
    if _missing(value):
        raise ValueError("An x value is missing; drop that row before charting.")
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (_dt.datetime, _dt.date)):
        text = value.isoformat()
        return text[:10] if text[10:] in ("", "T00:00:00", "T00:00:00+00:00") else text
    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise ValueError("An x value is infinite; drop that row before charting.")
        return value if isinstance(value, int) else float(f"{value:.10g}")
    return str(value)


def _columns(data: Any) -> dict[str, Any]:
    """``{series name: values}`` from a dict, a DataFrame, or one unnamed list or Series."""
    if isinstance(data, Mapping):
        columns = {str(k): v for k, v in data.items()}
    elif hasattr(data, "columns") and hasattr(data, "index"):
        columns = {str(c): data[c] for c in data.columns}
    else:
        name = getattr(data, "name", None)
        columns = {str(name) if name is not None else "Value": data}
    if not columns:
        raise ValueError("There is nothing to chart: no series given.")
    if len(columns) > MAX_SERIES:
        raise ValueError(f"At most {MAX_SERIES} series per chart (got {len(columns)}). Keep the ones that matter, or split the chart.")
    return columns


def _positions(name: str, values: Any, x: Any, count: int) -> list[Any]:
    if x is None:
        index = getattr(values, "index", None)
        # A list's .index is a method; a pandas index is data.
        x = range(count) if index is None or callable(index) else index
    found = [_position(v) for v in _list(x)]
    if len(found) != count:
        raise ValueError(f"{name!r} has {count} values but x has {len(found)}.")
    return found


def _ranges(name: str, ys: list[Any], bands: Optional[Mapping[str, Any]]) -> Optional[list[Any]]:
    """[low, high] for each point, from ``(lows, highs)`` or from one half-width per point."""
    if not bands or name not in bands:
        return None
    given = bands[name]
    if isinstance(given, tuple) and len(given) == 2:
        lows, highs = (_list(v) for v in given)
    else:
        widths = [_number(v) for v in _list(given)]
        if any(w is not None and w < 0 for w in widths):
            raise ValueError(f"The error of {name!r} must not be negative.")
        if len(widths) != len(ys):
            raise ValueError(f"{name!r} has {len(ys)} values but its error has {len(widths)}.")
        lows = [None if y is None or w is None else y - w for y, w in zip(ys, widths)]
        highs = [None if y is None or w is None else y + w for y, w in zip(ys, widths)]
    if len(lows) != len(ys) or len(highs) != len(ys):
        raise ValueError(f"{name!r} has {len(ys)} values but its range has {len(lows)} lows and {len(highs)} highs.")
    return [(_number(low), _number(high)) for low, high in zip(lows, highs)]


def _series(data: Any, x: Any, error: Optional[Mapping[str, Any]]) -> list[dict[str, Any]]:
    columns = _columns(data)
    for name in error or {}:
        if name not in columns:
            raise ValueError(f"error names {name!r}, which is not a series ({', '.join(columns)}).")
    out = []
    for name, values in columns.items():
        ys = [_number(v) for v in _list(values)]
        xs = _positions(name, values, x, len(ys))
        ranges = _ranges(name, ys, error)
        points: list[list[Any]] = []
        for i, (px, py) in enumerate(zip(xs, ys)):
            if py is None:
                continue
            low, high = ranges[i] if ranges else (None, None)
            points.append([px, py] if low is None or high is None else [px, py, low, high])
        if not points:
            raise ValueError(f"{name!r} has no values to draw.")
        out.append({"name": name, "data": points})
    return out


def _thin(points: list[list[Any]], limit: int) -> list[list[Any]]:
    """At most about ``limit`` points: the first, the last, and each bucket's lowest and highest, so
    that peaks and drawdowns survive."""
    if len(points) <= limit or limit < 4:
        return points
    inner = points[1:-1]
    buckets = (limit - 2) // 2
    keep = [points[0]]
    for b in range(buckets):
        part = range(b * len(inner) // buckets, (b + 1) * len(inner) // buckets)
        for i in sorted({min(part, key=lambda i: inner[i][1]), max(part, key=lambda i: inner[i][1])}):
            keep.append(inner[i])
    return [*keep, points[-1]]


# -- Writing the block --------------------------------------------------------------------------


def _axis(label: Optional[str], format: Optional[str] = None, log: bool = False, **extra: Any) -> dict[str, Any]:
    if format not in (None, "number", "percent", "usd"):
        raise ValueError(f'format must be "number", "percent" (0.12 shows as 12%) or "usd", not {format!r}.')
    return {
        **({"label": label} if label else {}),
        **({"format": format} if format else {}),
        **({"scale": "log"} if log else {}),
        **extra,
    }


def _lines(lines: Optional[Iterable[Line]]) -> list[dict[str, Any]]:
    out = []
    for given in lines or []:
        if ("x" in given) == ("y" in given):
            raise ValueError('Each reference line needs either "x" or "y", like {"y": 0.5, "label": "Chance"}.')
        at = {"y": _number(given["y"])} if "y" in given else {"x": _position(given["x"])}
        out.append({**at, **({"label": str(given["label"])} if given.get("label") else {})})
    return out


def _names(highlight: Names, known: Iterable[str]) -> list[Any]:
    if highlight is None:
        return []
    names = [highlight] if isinstance(highlight, str) or not isinstance(highlight, Iterable) else list(highlight)
    names = [_position(n) for n in names]
    known = list(known)
    for name in names:
        if str(name) not in known:
            raise ValueError(f"highlight names {name!r}, which is not in the chart ({', '.join(known)}).")
    return names


def _block(type: str, title: str, caption: Optional[str], **fields: Any) -> str:
    if not title or not title.strip():
        raise ValueError("Give the chart a title that says what it shows.")
    spec = {"type": type, "title": title.strip(), **({"caption": caption.strip()} if caption else {})}
    spec.update({k: v for k, v in fields.items() if v is not None and v is not False and v != [] and v != {}})
    # One line per field and per series keeps page diffs readable. A fence can't close early: JSON
    # strings hold no raw newlines.
    parts = []
    for key, value in spec.items():
        if key == "series":
            body = ",\n  ".join(json.dumps(s, ensure_ascii=False, allow_nan=False) for s in value)
            parts.append(f'"series": [\n  {body}]')
        else:
            parts.append(f"{json.dumps(key)}: {json.dumps(value, ensure_ascii=False, allow_nan=False)}")
    return "```lode-chart\n{" + ",\n ".join(parts) + "}\n```"


# -- Charts -------------------------------------------------------------------------------------


def line(
    data: Any,
    x: Any = None,
    *,
    title: str,
    caption: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    y_format: Optional[str] = None,
    error: Optional[Mapping[str, Any]] = None,
    lines: Optional[Iterable[Line]] = None,
    highlight: Names = None,
    log_x: bool = False,
    log_y: bool = False,
    max_points: int = 400,
) -> str:
    """How a value changes: training curves, equity curves, a sweep over one parameter.

    Args:
        data: ``{"Net": values, "Gross": values}``, a DataFrame (one line per column), or one list.
        x: positions shared by all series: numbers, dates or names. Default: the pandas index, or 0, 1, 2...
        title: what the chart shows, best as the finding ("Net Sharpe peaks at 48h").
        caption: one or two sentences under the chart: how to read it, sample size, what a band means.
        y_format: ``"percent"`` (0.12 shows as 12%) or ``"usd"``.
        error: uncertainty per series, drawn as a band: ``{"Net": half_widths}`` or ``{"Net": (lows, highs)}``.
        lines: reference lines: ``[{"y": 0, "label": "Break-even"}, {"x": "2026-01-01", "label": "Out of sample"}]``.
        highlight: the series the chart is about; the others turn gray.
        max_points: longer series are thinned, keeping peaks and troughs.
    """
    series = _series(data, x, error)
    for s in series:
        s["data"] = _thin(s["data"], max_points)
    return _block(
        "line", title, caption,
        x=_axis(x_label, log=log_x), y=_axis(y_label, y_format, log_y),
        lines=_lines(lines), highlight=_names(highlight, [s["name"] for s in series]), series=series,
    )


def bar(
    data: Any,
    x: Any = None,
    *,
    title: str,
    caption: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    y_format: Optional[str] = None,
    error: Optional[Mapping[str, Any]] = None,
    lines: Optional[Iterable[Line]] = None,
    highlight: Names = None,
    horizontal: bool = False,
    sort: bool = False,
) -> str:
    """Compare amounts across a few named things: a metric by year, by model, by segment.

    ``data`` and ``x`` are as in :func:`line`; for one set of bars, ``{"BTC": 1.2, "ETH": 0.8}`` works
    too. ``horizontal`` suits long names and rankings; ``sort`` puts the largest first. ``highlight``
    takes series names or bar names. ``error`` draws error bars.
    """
    if isinstance(data, Mapping) and data and all(_is_scalar(v) for v in data.values()):
        if x is not None:
            raise ValueError("With one number per name, the names are the bars: leave out x.")
        data, x = {y_label or "Value": list(data.values())}, list(data.keys())
    series = _series(data, x, error)
    if sort:
        if len(series) > 1:
            raise ValueError("sort works with one series; order x yourself for several.")
        series[0]["data"].sort(key=lambda p: -p[1])
    bars = list(dict.fromkeys(str(p[0]) for s in series for p in s["data"]))
    if horizontal and len(bars) > MAX_ROWS:
        raise ValueError(f"At most {MAX_ROWS} horizontal bars (got {len(bars)}). Keep the ones that matter.")
    return _block(
        "bar", title, caption,
        x=_axis(x_label), y=_axis(y_label, y_format), horizontal=horizontal,
        lines=_lines(lines), highlight=_names(highlight, [*(s["name"] for s in series), *bars]), series=series,
    )


def _is_scalar(value: Any) -> bool:
    return not isinstance(value, (str, bytes)) and not hasattr(value, "__len__") and not hasattr(value, "__iter__")


def scatter(
    data: Mapping[str, tuple[Any, Any]],
    *,
    title: str,
    caption: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    x_format: Optional[str] = None,
    y_format: Optional[str] = None,
    lines: Optional[Iterable[Line]] = None,
    highlight: Names = None,
    log_x: bool = False,
    log_y: bool = False,
) -> str:
    """How two measurements relate, one dot per observation: ``{"BTC": (xs, ys), "ETH": (xs, ys)}``.

    Above 2,000 dots, an evenly spaced sample is drawn and the caption says so.
    """
    series = []
    for name, pair in _columns(data).items():
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"{name!r} must be a pair (xs, ys).")
        xs, ys = ([_number(v) for v in _list(side)] for side in pair)
        if len(xs) != len(ys):
            raise ValueError(f"{name!r} has {len(xs)} x values but {len(ys)} y values.")
        series.append({"name": name, "data": [[a, b] for a, b in zip(xs, ys) if a is not None and b is not None]})
    total = sum(len(s["data"]) for s in series)
    if total > MAX_SCATTER_POINTS:
        for s in series:
            share = max(1, round(len(s["data"]) * MAX_SCATTER_POINTS / total))
            s["data"] = [s["data"][i * len(s["data"]) // share] for i in range(min(share, len(s["data"])))]
        drawn = sum(len(s["data"]) for s in series)
        caption = f"{caption.strip() + ' ' if caption else ''}Shows {drawn:,} of {total:,} points."
    return _block(
        "scatter", title, caption,
        x=_axis(x_label, x_format, log_x), y=_axis(y_label, y_format, log_y),
        lines=_lines(lines), highlight=_names(highlight, [s["name"] for s in series]), series=series,
    )


def intervals(
    data: Mapping[str, Any],
    *,
    title: str,
    caption: Optional[str] = None,
    y_label: Optional[str] = None,
    y_format: Optional[str] = None,
    lines: Optional[Iterable[Line]] = None,
    highlight: Names = None,
) -> str:
    """Estimates with their uncertainty, one row each: variants, ablations, seeds, robustness checks.

    ``data`` is ``{"No dropout": (estimate, low, high), ...}``, or the same inside each series:
    ``{"Train": {...}, "Test": {...}}``. ``low`` and ``high`` are values, not distances; say in the
    caption what they are (95% interval, range over 5 seeds). Mark "no effect" with
    ``lines=[{"y": 0, "label": "No effect"}]``.
    """
    groups = data if data and all(isinstance(v, Mapping) for v in data.values()) else {y_label or "Estimate": data}
    series = []
    for group, rows in _columns(groups).items():
        points = []
        for name, triple in rows.items():
            values = [_number(v) for v in _list(triple)]
            if len(values) != 3 or None in values:
                raise ValueError(f"{name!r} must be (estimate, low, high).")
            if values[1] > values[2]:
                raise ValueError(f"{name!r} has low above high: give (estimate, low, high).")
            points.append([str(_position(name)), *values])
        series.append({"name": group, "data": points})
    rows_shown = list(dict.fromkeys(p[0] for s in series for p in s["data"]))
    if not rows_shown:
        raise ValueError("There is nothing to chart: no estimates given.")
    if len(rows_shown) > MAX_ROWS:
        raise ValueError(f"At most {MAX_ROWS} rows (got {len(rows_shown)}). Keep the ones that matter.")
    return _block(
        "interval", title, caption, y=_axis(y_label, y_format), lines=_lines(lines),
        highlight=_names(highlight, [*(s["name"] for s in series), *rows_shown]), series=series,
    )


def histogram(
    data: Any,
    bins: Union[int, Sequence[float]] = 30,
    *,
    title: str,
    caption: Optional[str] = None,
    x_label: Optional[str] = None,
    x_format: Optional[str] = None,
    share: bool = False,
    lines: Optional[Iterable[Line]] = None,
) -> str:
    """How values are distributed: returns, errors, scores.

    ``data`` is the raw values, or up to three sets as ``{"Train": values, "Test": values}``; they share
    the same bins. ``share=True`` shows each set as a share of its own total, which compares sets of
    different sizes fairly. Values outside explicit bin edges are left out and the caption says so.
    """
    # Full precision: rounding first could move a value into the next bin.
    columns = {k: [v for v in (_number(v, 17) for v in _list(values)) if v is not None] for k, values in _columns(data).items()}
    if len(columns) > 3:
        raise ValueError("At most three overlapping histograms; more can't be read. Try intervals() instead.")
    for name, values in columns.items():
        if not values:
            raise ValueError(f"{name!r} has no values to draw.")
    if isinstance(bins, int):
        if bins < 1:
            raise ValueError("bins must be at least 1.")
        low, high = min(min(v) for v in columns.values()), max(max(v) for v in columns.values())
        if low == high:
            low, high = low - 0.5, high + 0.5
        edges = [low + (high - low) * i / bins for i in range(bins)] + [high]
    else:
        edges = [float(_plain(e)) for e in bins]
        if len(edges) < 2 or any(b <= a for a, b in zip(edges, edges[1:])):
            raise ValueError("bins must be increasing edges.")
    # Decimals that suit the narrowest bin, so that edges stay apart however large the values are.
    narrowest = min(b - a for a, b in zip(edges, edges[1:]))
    if narrowest <= 0:
        raise ValueError("The values are too close together for that many bins; use fewer.")
    decimals = 4 - math.floor(math.log10(narrowest))
    edges = [round(e, decimals) for e in edges]
    # Rounding must not push the smallest or largest value out of automatic bins.
    if isinstance(bins, int):
        edges[0], edges[-1] = low, high
    series, outside = [], 0
    for name, values in columns.items():
        counts = [0] * (len(edges) - 1)
        for v in values:
            i = _bin(v, edges)
            if i is None:
                outside += 1
            else:
                counts[i] += 1
        inside = sum(counts)
        shown = [_number(c / inside) for c in counts] if share and inside else counts
        series.append({"name": name, "counts": shown})
    if outside:
        caption = f"{caption.strip() + ' ' if caption else ''}Leaves out {outside:,} values outside the bins."
    y = _axis("Share", "percent") if share else _axis("Count")
    return _block(
        "histogram", title, caption, x=_axis(x_label, x_format), y=y,
        bins=edges, lines=_lines(lines), series=series,
    )


def _bin(value: float, edges: list[float]) -> Optional[int]:
    """The bin holding ``value``; the last bin includes its right edge."""
    if value < edges[0] or value > edges[-1]:
        return None
    low, high = 0, len(edges) - 2
    while low < high:
        mid = (low + high + 1) // 2
        if value >= edges[mid]:
            low = mid
        else:
            high = mid - 1
    return low


def heatmap(
    values: Any,
    x: Any = None,
    y: Any = None,
    *,
    title: str,
    caption: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    format: Optional[str] = None,
    center: Optional[float] = None,
    decimals: Optional[int] = None,
    highlight: Optional[tuple[Any, Any]] = None,
) -> str:
    """A value over two parameters: a sweep grid, a correlation or confusion matrix.

    ``values`` is a list of rows (or a DataFrame, whose columns and index become ``x`` and ``y``);
    None or NaN leaves a cell empty. ``center`` picks the neutral value for data that goes both ways
    (0 for correlations and Sharpe); without it, darker means larger. ``highlight=(x, y)`` outlines the
    chosen cell. ``decimals`` rounds what is printed.
    """
    if hasattr(values, "columns") and hasattr(values, "index"):
        x = values.columns if x is None else x
        y = values.index if y is None else y
        values = values.values
    if x is None or y is None:
        raise ValueError("Name the columns with x and the rows with y.")
    columns, rows = [_position(v) for v in _list(x)], [_position(v) for v in _list(y)]
    if len(columns) > MAX_HEATMAP_SIDE or len(rows) > MAX_HEATMAP_SIDE:
        raise ValueError(f"At most {MAX_HEATMAP_SIDE} rows and columns (got {len(rows)} by {len(columns)}).")
    grid = [[_number(v) for v in _list(row)] for row in _list(values)]
    if len(grid) != len(rows) or any(len(row) != len(columns) for row in grid):
        raise ValueError(f"values must have {len(rows)} rows of {len(columns)} numbers, to match y and x.")
    if decimals is not None:
        grid = [[None if v is None else round(v, decimals) for v in row] for row in grid]
    cell = None
    if highlight is not None:
        cell = [_position(highlight[0]), _position(highlight[1])]
        if cell[0] not in columns or cell[1] not in rows:
            raise ValueError(f"highlight {tuple(cell)!r} is not an (x, y) cell of this heatmap.")
    spec: dict[str, Any] = {"x": _axis(x_label, values=columns), "y": _axis(y_label, values=rows), "values": grid, "highlight": cell}
    if format is not None:
        spec["format"] = _axis(None, format)["format"]
    if center is not None:
        spec["center"] = _number(center)
    return _block("heatmap", title, caption, **spec)
