---
name: lode-writeup
description: Use when writing or improving the body of a Lode finding (a study, experiment, backtest, training run or analysis write-up), or when adding charts to one. Covers how to structure the page, which chart fits which evidence, and ready-made Python functions that turn results into interactive Lode charts. Also use when the user says a write-up looks plain, is hard to read, or needs plots.
---

# Writing up a study in Lode

Lode's MCP instructions and the `lode` skill cover the workflow (search, claim, metrics, provenance). This
one covers the page people read. Before writing, read two files next to this one:

- [references/writeup-guide.md](references/writeup-guide.md): structure, choosing a chart, and the chart format.
- [references/example.md](references/example.md): a finished write-up to match for tone, length and charts.

## 1. Decide what the evidence is

Write down the one claim the page makes and the two or three questions a skeptic would ask of it (does it
hold out of sample, is it one lucky parameter, does it survive costs, is it more than seed noise). Each gets
one chart, table or sentence. Go back to the results for the numbers you are missing, including intervals or
per-seed values, before you write around the gap.

## 2. Make the charts from the real results

`scripts/lode_charts.py` needs only the Python standard library. Each function takes lists, dicts, NumPy
arrays or pandas objects and returns a markdown block to paste into the page. Run it where the results are, so
that numbers are never retyped by hand.

If this skill came from Lode's MCP server, its files are not on disk: read `scripts/lode_charts.py` from the
server, save it unchanged next to your analysis script, and import it from there. For one or two small charts
it is quicker to write the JSON yourself from the format in the guide.

```python
import sys
sys.path.insert(0, "<folder that holds lode_charts.py>")
import lode_charts as charts        # with the Lode Python SDK installed: from lode import charts

print(charts.line({"Gross": gross, "Net": net}, x=lookbacks,
                  title="Net Sharpe peaks at 48h", caption="In-sample, 2023 to 2025. Band: 95% bootstrap interval.",
                  x_label="Lookback (hours)", y_label="Sharpe",
                  error={"Net": (net_low, net_high)}, highlight="Net",
                  lines=[{"y": 1, "label": "Bar to ship"}]))
```

| Function | Data | For |
| --- | --- | --- |
| `line(data, x)` | `{"Net": values}` or a DataFrame | curves, one-parameter sweeps; long series are thinned, keeping peaks |
| `bar(data, x)` | `{"2025": 1.2}`, or `{"Net": values}` with `x` | amounts by name; `horizontal=True`, `sort=True` for rankings |
| `intervals(data)` | `{"Variant": (estimate, low, high)}` | ablations, seeds, robustness |
| `heatmap(values, x, y)` | rows of numbers or a DataFrame | two-parameter sweeps, correlations; `center=0`, `highlight=(48, "14d")` |
| `histogram(data)` | raw values, or up to 3 sets | distributions; `share=True` to compare sets of different sizes |
| `scatter(data)` | `{"BTC": (xs, ys)}` | how two measurements relate |

All take `title` (required) and `caption`. All but `heatmap` take `lines`; all but `histogram` take
`highlight`. `y_format="percent"` or `"usd"` sets the units. A mistake raises an error that says what to fix.

No Python at hand? Write the JSON yourself.

## 3. Write around the charts

Follow the shape in the guide. Put each chart directly under the heading or sentence it supports, and say
right after it what the reader should have seen. Don't describe the axes in prose.

## 4. Save and check

Send the page with `update_page` (or `create_page`). If the result has a hint that a chart can't be drawn, fix
it and send the page again. Then reread it once as someone who wasn't there:

- Does every chart title state a finding, and does every caption say what the sample and the range are?
- Does the text agree with the numbers in the charts and in `metrics`?
- Is there anything a chart already shows that can be cut?
