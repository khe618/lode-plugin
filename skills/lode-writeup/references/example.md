## Hypothesis
There is a band of lookbacks where momentum pays for its own trading. Very short lookbacks should be mostly
noise and turnover.

## Method
- **Data:** hourly bars for the top 40 perps, January 2023 to December 2025. 2026 is held out and wasn't looked at.
- **Signal:** `sign(return over the lookback)`, sized to a 15% volatility target, at most 3x leverage.
- **Costs:** 4 bp taker fee plus 1 bp slippage on every trade.
- **Uncertainty:** 95% intervals from a block bootstrap (1,000 draws, two-week blocks).

## Result

```lode-chart
{"type": "line",
 "title": "After costs, Sharpe peaks at 48h",
 "caption": "In-sample, 2023 to 2025. The band is a 95% bootstrap interval.",
 "x": {"label": "Lookback (hours)", "scale": "log"},
 "y": {"label": "Sharpe"},
 "lines": [{"y": 0}],
 "highlight": ["After costs"],
 "series": [
  {"name": "Before costs", "data": [[6, 0.82], [12, 1.41], [24, 1.97], [48, 2.08], [72, 1.88], [120, 1.52], [168, 1.21]]},
  {"name": "After costs", "data": [[6, -0.61, -1.03, -0.19], [12, 0.48, 0.1, 0.86], [24, 1.55, 1.2, 1.9], [48, 1.79, 1.45, 2.13], [72, 1.66, 1.31, 2.01], [120, 1.37, 1, 1.74], [168, 1.09, 0.69, 1.49]]}]}
```

After costs, Sharpe reaches **1.79** at 48h. The 6h and 12h signals have an edge before costs and lose most or
all of it to turnover. The intervals from 24h to 120h overlap, so the data picks a band rather than a point.

### Is 48h one lucky setting?

```lode-chart
{"type": "heatmap",
 "title": "Good settings sit next to good settings",
 "caption": "Sharpe after costs, in-sample. The outlined cell is the setting carried forward.",
 "x": {"label": "Lookback (hours)", "values": [24, 48, 72, 120]},
 "y": {"label": "Vol window", "values": ["7d", "14d", "21d", "30d"]},
 "values": [[1.31, 1.62, 1.49, 1.22], [1.55, 1.79, 1.66, 1.37], [1.49, 1.74, 1.61, 1.35], [1.28, 1.51, 1.43, 1.18]],
 "highlight": [48, "14d"]}
```

No. Every neighbor of the chosen setting stays above 1.3.

### Does it survive worse assumptions?

```lode-chart
{"type": "interval",
 "title": "The best month matters more than costs",
 "caption": "Sharpe at 48h after costs, with 95% bootstrap intervals.",
 "y": {"label": "Sharpe"},
 "lines": [{"y": 0}],
 "series": [
  {"name": "Sharpe", "data": [["Base case", 1.79, 1.45, 2.13], ["Slippage doubled", 1.64, 1.3, 1.98], ["Without BTC and ETH", 1.58, 1.21, 1.95], ["Trades one hour later", 1.71, 1.37, 2.05], ["Without the best month", 1.32, 0.95, 1.69]]}]}
```

It does, but removing November 2024 alone costs 0.47 of Sharpe.

## Interpretation
Momentum pays between one and five days on these markets. The peak is broad, which argues against
overfitting. The dependence on one month argues for caution: three years hold few independent trends, and the
bootstrap can't add any. All of this is in-sample.

## Next
- Run 48h with a 14-day vol window on 2026, once, without retuning.
- If it holds, test an overlay that cuts exposure in range-bound markets.
