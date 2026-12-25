The `lode` plugin is installed. Lode is the shared research log: it holds what was already tried, including dead ends, and who is working on what now.

When a request is research work (an experiment, backtest, training run, ablation, study or data analysis), the plugin's `lode` skill describes the steps. The first one comes before any code is written or run: `list_work`, then `search` for the idea in two or three phrasings, then tell the person what was found. The last one is recording the result in Lode, including when it failed.

Other requests, such as ordinary coding or questions, don't need Lode.

If research work comes up and the Lode tools are missing, the API key is probably not set or was refused. In Claude Code, `/plugin configure lode@lode` sets it. Codex reads it from the `LODE_API_KEY` environment variable when it starts.
