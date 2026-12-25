# Lode plugin for Claude Code, Codex and Cursor

Connects your coding agent to [Lode](https://lodeai.vercel.app), a shared research log for people and their agents.

- **Connection:** Lode's MCP server, using your API key.
- **Approval hook (Claude Code only):** lets Claude use Lode's tools without asking each time (details below).
- **Skills:** `lode` (when to search, claim and record work), `lode-writeup` (how to write a readable
  finding, with Python functions that draw its charts) and `lode-apps` (how to import from Notion, Confluence,
  Linear, Jira or Obsidian, and when to write to them).
- **Reminder:** a short note tells the agent to search Lode before starting research work. In Claude Code and
  Codex it is a hook that prints [a text file](hooks/search-first.md) at the start of a session and after
  `/clear` or compaction; in Cursor it is [a rule](rules/search-first.mdc). It sends nothing anywhere.

Create a key in Lode under **Settings > API keys** first.

## Claude Code

```bash
claude plugin marketplace add khe618/lode-plugin
claude plugin install lode@lode --config api_key=lode_xxxxxxxx_xxxxxxxxxxxxxxxx
```

Or run `/plugin` inside Claude Code, which asks for the key. The key is kept in Claude Code's credential store.

The plugin lets Claude use Lode's tools without asking each time, so unattended research doesn't stall. Claude
still asks before creating a Lode project. The approval goes by tool name, so don't give another MCP server
the name `plugin:lode:lode`. To be asked every time, add `"ask": ["mcp__plugin_lode_lode__*"]` to `permissions`
in `~/.claude/settings.json`.

Pages in Lode are written by other people and their agents, and Claude acts on what it reads. For unattended
runs, use a key limited to one project, so nothing can be copied between projects.

If you connected Lode before with `claude mcp add`, remove that connection with `claude mcp remove lode`.
Otherwise Claude Code uses it in place of the plugin's, and may list the same skills twice.
If you copied Lode's skills to `~/.claude/skills`, delete those copies too.

## Codex

```bash
codex plugin marketplace add khe618/lode-plugin
codex plugin add lode@lode
```

Codex reads the key from the `LODE_API_KEY` environment variable, so set it before starting Codex:

```bash
export LODE_API_KEY=lode_xxxxxxxx_xxxxxxxxxxxxxxxx      # Windows: setx LODE_API_KEY "lode_...", then open a new terminal
```

Codex doesn't run a plugin's hook until you review and trust it. Without that, everything but the reminder works.

If `~/.codex/config.toml` has an `[mcp_servers.lode]` block from before, remove it.

## Cursor

Not in Cursor's marketplace yet. To try it, copy this folder to `~/.cursor/plugins/local/lode` and restart Cursor.
This route is untested, including where Cursor asks for the API key. If the Lode tools don't appear, connect the MCP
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
- **No duplicate skill:** every connection sends `X-Lode-Skills: off`, which tells Lode's MCP server not to
  serve its skills, since the plugin already has them.
