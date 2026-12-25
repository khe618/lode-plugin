# Lode plugin for Claude Code

Connects Claude Code to [Lode](https://lodeai.vercel.app), a shared research log for people and their agents.

- **Connection:** Lode's MCP server, using your API key.
- **Skills:** `lode` (when to search, claim and record work) and `lode-writeup` (how to write a readable
  finding, with Python functions that draw its charts).
- **Hook:** at the start of a session, and after `/clear` or compaction, a short note reminds Claude to
  search Lode before starting research work. It only prints [a text file](hooks/search-first.md): it sends
  nothing anywhere.

## Install

Create a key in Lode under **Settings > API keys**, then:

```bash
claude plugin marketplace add khe618/lode-plugin
claude plugin install lode@lode --config api_key=lode_xxxxxxxx_xxxxxxxxxxxxxxxx
```

Or run `/plugin` inside Claude Code, which asks for the key. The key is kept in Claude Code's credential store.

If you connected Lode before with `claude mcp add`, remove that connection with `claude mcp remove lode`.
Otherwise Claude Code uses it in place of the plugin's, and may list `lode-writeup` twice.
If you copied Lode's skills to `~/.claude/skills`, delete those copies too.

## Develop

This plugin is developed in Lode's own repository and copied here, so changes made only here are overwritten.

`claude --plugin-dir .` loads it from a checkout, and `claude plugin validate .` checks it. It has no
`version` on purpose: each commit is then a new version, so installed copies update without a number to bump.

The connection sends `X-Lode-Skills: off`, which tells Lode's MCP server not to serve `lode-writeup`, since
the plugin already has it.
