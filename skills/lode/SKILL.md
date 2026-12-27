---
name: lode
description: Use when starting, continuing or finishing a research investigation, experiment, backtest, training run, ablation, or data analysis in a project that uses Lode (a shared research log). Before starting, check Lode for current work and prior findings (especially rejected ones) and claim the work so nobody repeats it; check in along the way; when it concludes, including negative or inconclusive results, record the outcome with a takeaway, metrics and provenance. Also use when the user says "log this to Lode", "write up the result", "record this finding", "what should I work on next", or "has anyone tried X".
---

# Lode research log

Lode is the team's (or your own) research memory, and shows who is working on what now. Findings you
write are read later by people and by other agents, so they must stand alone. Use the `lode` MCP tools
when connected; otherwise the `lode` CLI or Python SDK if already installed. The SDK is not on PyPI yet,
so don't try to `pip install` it: if neither is available, ask the user to connect the Lode MCP server.

When running unattended, start only planned work or what your person asked for.

## 1. Look

1. `list_work`: what is in progress, stalled, planned and suggested.
2. `search` with the core idea in two or three phrasings. Useful filters: `status: ["rejected",
   "inconclusive"]`, metric ranges like `{ key: "sharpe", gt: 1 }`, `tags`, `lineOf` (a page and
   everything built on it), `link` (a ticket such as `QUANT-142`).
3. `read_page` the relevant hits. For each rejected finding, note *why* it failed.
4. Tell the user briefly what you found ("Two prior attempts: 24h lookback rejected (Sharpe 0.4 after
   fees); 6h inconclusive"). If your plan repeats a rejected approach, say what is different this time,
   or change the plan.

## 2. Start

Do this before running anything substantial.

- Planned, stalled or unclaimed page: `claim_work` with its `pageId`, or without one for the next planned page.
- New work: `create_page` with status `in_progress`, a title saying what you are trying, the plan as
  markdown, `buildsOn` if an earlier finding led here (`null` if none did), and `links` to the ticket if
  there is one. With `buildsOn`, send `buildsOnReason`: one short sentence, up to 120 characters, on what in
  that result led to this. People read it on the map. Good: "The gain vanished after fees, so trade less
  often". Bad: "Follow-up to run 14".
- Give every page a `shortName`: what is tried in two to four plain words, up to 40 characters. It is the only
  text beside its mark on the map. Good: "Trade weekly", "Larger network". Bad: "Run 14", "Sharpe 1.4 OOS".

If a `suggested` page describes the work your user asked for, start your own page and pass the suggestion's id
in `closesIdeas`: it is closed, so nobody is asked about work already under way.

Both return a `claimId`. Keep it and send it with every later write to the page. If you lose it, `read_page`
shows it under `claim`. `suggested` pages need a person to accept them first.

## 3. Overlap

If someone is actively doing similar work (its claim is `active`), stop and ask your person if one is
present. If you are running unattended, `release_work` yours and take other planned work; if there is
none, stop.

If nobody is on the similar work now (its claim is `stalled`, or it has none), read it. If it is the same
work, continue it with `claim_work` and release yours; if not, carry on.

## 4. Check in

At natural milestones, `check_in` with a one-line note. A claim lasts 2 hours from your last check-in or
edit; before a long job, pass a larger `claimMinutes` (up to 7 days). If someone has taken the page over
meanwhile, record your result as a separate finding.

## 5. Finish: record the outcome

Do this for every conclusion, including failures. A clear `rejected` finding saves the next person
a week.

1. `list_metrics`. Use only those keys. If nothing fits, `define_metric` once with a clear key
   (`^[a-z][a-z0-9_]*$`), label, kind (`scalar` | `series`), direction, unit. Never create
   near-duplicates (`sharpe_ratio` when `sharpe` exists).
2. `update_page` with your `claimId` (or one `create_page` for a finished result never started in Lode):
   - **title**: the result, not the task. Good: "12h momentum on BTC/ETH perps: Sharpe 1.4 OOS, dies
     after 8 bps fees". Bad: "Momentum experiment".
   - **status**: `confirmed` (replicated, holds up), `promising` (works, needs more checks),
     `inconclusive` (couldn't tell), `rejected` (doesn't work).
   - **takeaway**: one line, up to 200 characters: what was learned and why the work stopped or continued.
   - **metrics**: the numbers, using defined keys. Series (equity curve, loss curve) as `[[x, y], ...]`.
   - **provenance**: `codeRef` {repo, commit, path} (run `git rev-parse HEAD`; append `-dirty` if
     the tree has uncommitted changes), `dataRef` (dataset name + version/window), `params`
     (the config that produced the numbers), `tags`.
   - **markdown**: the sections below, with the evidence in charts. If the `lode-writeup` skill is
     installed, use it; otherwise call `writeup_guide` for the structure and the `lode-chart` format.
3. If the result has a hint that a chart can't be drawn, fix it and send the page again. Use
   `upload_attachment` only for images a chart can't replace.
4. Give the user the page title and id.

If you stop without learning anything, `release_work` with a note instead.

## 6. Sum up the folder

People read each folder's summary before any single result, often the morning after a night of work. After
every result, call `update_folder_summary` with the page's `parentId` as `folderId` (the result's `hints`
quote the current summary):

- **summary**: two or three plain sentences, up to 400 characters, on where the whole line of work stands.
  Say what got better or didn't, and whether it is in use. Keep what still holds from the last summary.
  Explain numbers ("wins 56% against the live version, 50% is even") and leave out names only you know.
- **headline**: the same in one sentence, up to 140 characters: all that people see in the list of folders.
  Send it every time.
- **needsYou**: only a question a person must settle, such as whether to put a result into use. Send
  `null` once it is answered.

Good: "Weekly rebalancing keeps the funding premium after fees (Sharpe 0.9, up from 0.3). It isn't trading yet.
Shorter holding periods all failed." Bad: "Finished run 14, see page."

File related results in one folder, and unrelated ones in another: the summary covers one line of work. Link each
result to the one that led to it with `buildsOn`, because people see them in that order.

## 7. Suggest

Add follow-ups worth trying with `create_page`: status `suggested`, a `shortName`, `buildsOn` this finding with a
`buildsOnReason`, and a `takeaway` saying why. One or two good ones beat a long list. A person accepts or dismisses them.

To bring in earlier research from another app, or to send a finding to one, use the `lode-apps` skill if it is
installed, otherwise `connected_apps_guide`. Write to other apps only when your person wants it.

If a Lode error or hint tells you what to do (unknown metric lists the defined keys; conflict says who holds
the page or gives the current revision id), follow it and retry.

## Finding template

```markdown
## Hypothesis
One or two sentences: what you expected and why.

## Method
Data (source, universe, window, train/test split), model or strategy, key parameters, costs
assumed, how you evaluated. Enough to reproduce with the provenance.

## Result
The main chart, then what it shows, in-sample vs out-of-sample. Note anything surprising.

## Interpretation
What this means, how confident you are, threats to validity (overfitting, leakage, regime,
small sample, survivorship).

## Next
Concrete follow-ups, or why this line should stop.
```

## Example: a rejected finding

- title: `Funding-rate carry on top-20 perps: rejected, Sharpe 0.31 after fees`
- status: `rejected`
- takeaway: `The premium is real (gross Sharpe 1.12), but turnover eats it; stopping this variant`
- metrics: `{ "sharpe": 0.31, "max_drawdown": 0.42, "turnover": 3.1 }`
- provenance: `{ "codeRef": { "repo": "git@github.com:acme/research.git", "commit": "9f2c1e7", "path": "strategies/carry.py" }, "dataRef": "hl_funding_8h 2023-01..2026-06", "params": { "top_n": 20, "rebalance": "8h" }, "tags": ["carry", "funding"] }`
- folderPath: `Research/Carry`

```markdown
## Hypothesis
Shorting perps with persistently positive funding earns the funding premium with modest drawdowns.

## Method
Top-20 Hyperliquid perps by volume, 8h funding, Jan 2023 to Jun 2026, walk-forward with 6-month
refits. Short the top quintile by trailing 3-day funding, long the bottom; 4 bps fees + 2 bps slippage.

## Result
| | Sharpe | Max DD | Turnover |
|---|---|---|---|
| Gross | 1.12 | 0.21 | 3.1 |
| Net | 0.31 | 0.42 | 3.1 |
Almost all net PnL came from two squeezes in Q1 2024.

## Interpretation
The premium exists but turnover eats it; the net result is concentrated in two events, so it is
not a reliable edge. Robust to lookback 1–7 days (net Sharpe 0.1–0.4).

## Next
Stop this variant. A slower (weekly) rebalance might keep the premium; tracked as a separate idea.
```

## Example: a promising ML finding

- title: `Label smoothing 0.1 cuts val loss 4% on the 50M model; needs a second seed`
- status: `promising`
- takeaway: `Better val loss from one seed; a second seed decides whether to adopt it`
- metrics: `{ "val_loss": 2.871, "train_loss": 2.790, "loss_curve": [[0, 4.1], [1000, 3.2], [2000, 2.9]] }`

## CLI / Python fallback (only if already installed)

```bash
lode search "label smoothing" --status rejected,inconclusive
lode metrics
lode write finding.md          # YAML front matter: title, status, metrics, provenance, folder
```

```python
import lode
lode.log_finding(title, body, status="promising", metrics={"val_loss": 2.871}, folder="Training/Regularization")
```
