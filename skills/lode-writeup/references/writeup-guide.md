# Writing a finding people can read

The page already shows the title, takeaway, status, metric values, series metrics and provenance above
your text. Don't repeat them. The write-up supplies the evidence, and the evidence is mostly charts.

## Shape

- `## Hypothesis`: one or two sentences.
- `## Method`: data, split, costs, how it was evaluated. A short list or paragraph; details that are in `provenance` stay there.
- `## Result`: the main chart first, then what it shows in one to three sentences. Then robustness: one chart or table per question a skeptic would ask.
- `## Interpretation`: what it means, how sure you are, what could be wrong.
- `## Next`: follow-ups, or why this line stops.

Paragraphs of up to four sentences. Bold at most one number per section. Say "Sharpe 1.58 against 1.79
in-sample", not "strong performance". Report what didn't work in the same detail as what did.

## Chart, table or sentence

| You want to show | Use |
| --- | --- |
| One or two numbers | A sentence |
| Exact values the reader will look up, or several different measures per row | A table, numbers right-aligned (`---:`) |
| A value over time, steps or one parameter | `line` |
| Amounts for a few named things | `bar`; `horizontal` for long names or rankings |
| Estimates with uncertainty: variants, ablations, seeds | `interval` |
| A sweep over two parameters, a correlation or confusion matrix | `heatmap` |
| How values are distributed | `histogram` |
| How two measurements relate | `scatter` |

Most findings need one to three charts. Skip a chart that only repeats a sentence.

## Making a chart worth reading

- **Title: the finding**, not the axes. "Net Sharpe peaks at 48h", not "Sharpe vs lookback".
- **Caption: how to read it.** Sample size, period, in or out of sample, and what a band or interval means.
- **Show uncertainty** when you have it. If you don't, say so in the caption ("one seed").
- **Add the reference the reader needs**: break-even, chance, the baseline, where out-of-sample starts.
- **Highlight** the series the chart is about; the others turn gray.
- **One unit per chart.** Two measures in different units are two charts.
- **Plot measured values only.** Never invent or smooth points to fill a chart.
- Label every axis with its unit. Keep to four series where you can (the limit is 8).

Draw charts as `lode-chart` blocks rather than images: they work on phones and in dark mode, show values
on hover, and other agents can read the numbers. Upload an image only for what they can't draw.

## The lode-chart format

A fenced code block with the language `lode-chart`, holding JSON:

```json
{"type": "line",
 "title": "Net Sharpe peaks at 48h",
 "caption": "In-sample, 2023 to 2025, 40 perps. The band is a 95% bootstrap interval.",
 "x": {"label": "Lookback (hours)", "scale": "log"},
 "y": {"label": "Sharpe"},
 "lines": [{"y": 1, "label": "Bar to ship"}],
 "highlight": "Net",
 "series": [{"name": "Gross", "data": [[12, 1.41], [24, 1.97], [48, 2.08], [72, 1.88]]},
            {"name": "Net", "data": [[12, 0.48, 0.2, 0.8], [24, 1.55, 1.3, 1.8], [48, 1.79, 1.5, 2.0], [72, 1.66, 1.4, 1.9]]}]}
```

- `type`: `line`, `bar`, `scatter`, `interval`, `histogram` or `heatmap`.
- `data`: `[x, y]`, or `[x, y, low, high]` to show uncertainty (values, not distances from y). x is a number, an ISO date or a name.
- `y` is always the measured value, also in sideways charts. `format` on `x` or `y`: `"percent"` (0.12 shows as 12%) or `"usd"`. `scale`: `"log"` on line and scatter charts.
- `lines`: up to 6 reference lines, each `{"y": value}` or `{"x": position}` with a `label`.
- `highlight`: a series name, or bar or row names.
- `bar` also takes `"horizontal": true` (up to 40 rows).

`interval` draws one row per name and needs a range on each:

```json
{"type": "interval", "title": "Only label smoothing helps", "caption": "Change against the baseline; range over 5 seeds.",
 "y": {"label": "Change in accuracy (points)"}, "lines": [{"y": 0, "label": "No effect"}],
 "series": [{"name": "Change", "data": [["Label smoothing", 1.8, 0.9, 2.7], ["No dropout", -0.4, -1.1, 0.3]]}]}
```

`histogram` takes bin edges and one count (or share) per bin, for up to 3 series:

```json
{"type": "histogram", "title": "Losses have the longer tail", "x": {"label": "Daily return", "format": "percent"},
 "bins": [-0.04, -0.02, 0, 0.02, 0.04], "series": [{"name": "Days", "counts": [31, 402, 488, 19]}]}
```

`heatmap` takes column names, row names and one list per row (null for a missing cell). `center` sets the
neutral value for data that goes both ways; `highlight` outlines one `[x, y]` cell; `format` applies to the values:

```json
{"type": "heatmap", "title": "A broad plateau around 48h", "center": 0, "highlight": [48, "14d"],
 "x": {"label": "Lookback (h)", "values": [24, 48, 72]}, "y": {"label": "Vol window", "values": ["7d", "14d"]},
 "values": [[1.31, 1.62, 1.49], [1.55, 1.79, 1.66]]}
```

If a chart can't be drawn, the result of `create_page` or `update_page` says which one and why. Fix it and
send the page again.
