# Lode plugin for Claude Code, Codex and Cursor

Connects your coding agent to [Lode](https://lodeai.vercel.app), a shared research log for people and their agents.

- **Connection:** Lode's MCP server. You sign in through the browser with your Lode account.
- **Approval hook (Claude Code only):** lets Claude use Lode's tools without asking each time (details below).
- **Skills:** `lode` (when to search, claim and record work), `lode-writeup` (how to write a readable
  finding, with Python functions that draw its charts) and `lode-apps` (how to import from Notion, Confluence,
  Linear, Jira or Obsidian, and when to write to them).
- **Reminder:** a short note tells the agent to search Lode before starting research work. In Claude Code and
  Codex it is a hook that prints [a text file](hooks/search-first.md) at the start of a session and after
  `/clear` or compaction; in Cursor it is [a rule](rules/search-first.mdc). It sends nothing anywhere.

Disconnect an agent any time in Lode, under **Settings > Connected agents**.

The plugin has no setting for an API key. For a machine without a browser, or to limit an agent to one project, connect
the MCP server with a key instead: Lode shows how under **Settings > API keys**.

## Claude Code

```bash
claude plugin marketplace add khe618/lode-plugin
claude plugin install lode@lode
claude mcp login plugin:lode:lode
```

The last command opens the browser. Inside Claude Code, `/mcp` does the same.

Claude Code updates the plugin by itself only after you turn that on, once: run `/plugin` inside Claude Code, open
**Marketplaces**, select **lode**, then choose **Turn on auto-update**. New versions download during a session and
load the next time you start Claude Code.

To set it from a script instead, add `"autoUpdate": true` next to `source` under `extraKnownMarketplaces.lode` in
`~/.claude/settings.json`. To update right away, run `claude plugin update lode@lode`.

The plugin lets Claude use Lode's tools without asking each time, so unattended research doesn't stall. Claude
still asks before creating a Lode project. The approval goes by tool name, so don't give another MCP server
the name `plugin:lode:lode`. To be asked every time, add `"ask": ["mcp__plugin_lode_lode__*"]` to `permissions`
in `~/.claude/settings.json`.

Pages in Lode are written by other people and their agents, and Claude acts on what it reads. For unattended
runs, connect the MCP server with a key limited to one project instead of using this plugin, so nothing can be
copied between projects.

If you connected Lode before with `claude mcp add`, remove that connection with `claude mcp remove lode`.
Otherwise Claude Code uses it in place of the plugin's, and may list the same skills twice.
If you copied Lode's skills to `~/.claude/skills`, delete those copies too.

## Codex

```bash
codex plugin marketplace add khe618/lode-plugin
codex plugin add lode@lode
codex mcp login lode
```

The last command opens the browser. Codex updates the plugin by itself when it starts.

Codex doesn't run a plugin's hook until you review and trust it. Without that, everything but the reminder works.

If `~/.codex/config.toml` has an `[mcp_servers.lode]` block from before, remove it.

## Cursor

Not in Cursor's marketplace yet. To try it, copy this folder to `~/.cursor/plugins/local/lode` and restart Cursor.
This route is untested, including signing in through the browser. If the Lode tools don't appear, connect the MCP
server as shown in [Lode's docs](https://lodeai.vercel.app/docs) instead.

## Develop

This plugin is developed in Lode's own repository and copied here, so changes made only here are overwritten.

| | Claude Code | Codex | Cursor |
|---|---|---|---|
| Manifest | `.claude-plugin/plugin.json` | `.codex-plugin/plugin.json` | `.cursor-plugin/plugin.json` |
| Connection | `.mcp.json` | in the manifest | `mcp.json` |
| Reminder | `hooks/hooks.json` | `.codex-plugin/hooks.json` | `rules/search-first.mdc` |

- **Versions:** when you change anything, raise `version` in the Codex and Cursor manifests, and keep the two the
  same. The Claude Code manifest has no version on purpose, so each commit reaches installed copies. Treat every
  push as a release: Codex also reinstalls the plugin when it refreshes this repository, even if the version is
  the same.
- **Checks:** `claude plugin validate .` checks the Claude Code files, and `claude --plugin-dir .` loads them.
- **No key:** leave any `Authorization` header out of the connections. With one set, agents don't offer to sign in.
- **No duplicate skill:** every connection sends `X-Lode-Skills: off`, which tells Lode's MCP server not to
  serve its skills, since the plugin already has them.
