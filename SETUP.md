# Setup Guide

## Prerequisites

- [Claude Code](https://docs.anthropic.com/en/docs/build-with-claude/claude-code) installed and working
- A project where you want to use Quantum Lens

## Tier 1: Core (No MCPs Required)

Copy the scenario and its commands into your project.

```bash
git clone https://github.com/primeline-ai/quantum-lens
mkdir -p your-project/.claude/scenarios your-project/.claude/commands
cp -R quantum-lens/.claude/scenarios/quantum-lens your-project/.claude/scenarios/quantum-lens
cp your-project/.claude/scenarios/quantum-lens/commands/*.md your-project/.claude/commands/
cp -R quantum-lens/system-context your-project/ # Optional for the Solution Engine.
```

Or run these commands from your project folder to link a clone.
```bash
mkdir -p vendor .claude/scenarios .claude/commands
git clone https://github.com/primeline-ai/quantum-lens vendor/quantum-lens
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens .claude/scenarios/quantum-lens
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/lens-calibrate.md .claude/commands/lens-calibrate.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-full.md .claude/commands/quantum-full.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-lens.md .claude/commands/quantum-lens.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-review.md .claude/commands/quantum-review.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-solve.md .claude/commands/quantum-solve.md
cp -R vendor/quantum-lens/system-context . # Optional for the Solution Engine.
```

Or run these commands from the root of your Git project to add a version-pinned submodule.
```bash
mkdir -p vendor .claude/scenarios .claude/commands
git submodule add https://github.com/primeline-ai/quantum-lens.git vendor/quantum-lens
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens .claude/scenarios/quantum-lens
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/lens-calibrate.md .claude/commands/lens-calibrate.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-full.md .claude/commands/quantum-full.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-lens.md .claude/commands/quantum-lens.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-review.md .claude/commands/quantum-review.md
ln -s ../../vendor/quantum-lens/.claude/scenarios/quantum-lens/commands/quantum-solve.md .claude/commands/quantum-solve.md
cp -R vendor/quantum-lens/system-context . # Optional for the Solution Engine.
```

That's it. Run `claude` in your project and use `/quantum-lens`, `/quantum-solve`, or `/quantum-full`.

## Tier 2: Web-Enhanced (+ Firecrawl)

Firecrawl enables URL scraping, repo structure mapping, and web search for counter-examples in contra-mode.

Install the Firecrawl MCP server following their docs. Without Firecrawl, URL inputs fall back to `WebFetch` (built into Claude Code) or manual paste.

## Tier 3: Full (+ Kairn)

Kairn provides persistent insight storage, cross-analysis pattern detection, and effectiveness tracking via `/quantum-review`.

### Install Kairn

```bash
pip install kairn-ai
kairn init ~/brain
kairn serve ~/brain
```

### Configure MCP

Add the server to `.mcp.json` in your project root.

```json
{
  "mcpServers": {
    "kairn": {
      "command": "kairn",
      "args": ["serve", "~/brain"]
    }
  }
}
```

For Claude Desktop or Cursor, see the [Kairn setup guide](https://github.com/primeline-ai/kairn).

### Key Kairn Tools Used

| Tool | Purpose |
|------|---------|
| `kn_learn` | Save high-scoring insights, barrier classifications, solution candidates |
| `kn_query` | Search past analyses by tags, domain, or date |

Without Kairn, all persistence falls back to local files in `outputs/analyses/` and `outputs/solutions/`.

## System Context (Optional, Recommended for Solution Engine)

Fill in the template files in `system-context/` to help the Solution Engine understand your system:

1. **`system-context/SYSTEM-MAP.md`** - List your components, their locations, and purposes
2. **`system-context/architecture.md`** - Describe how components connect and interact
3. **`system-context/project-goals.md`** - Current goals, blockers, and priorities

Without these files, the Solution Engine operates in "general analysis mode" - reverse-engineering and barrier analysis still work, but system-specific adaptation roadmaps are skipped.

## Model Notes

- **Opus recommended** - The Interference Reader, Reverse Engineer, and Solution Synthesizer use opus. They work with sonnet but with reduced synthesis quality.
- **Sonnet works**: All other agents (6 perception lenses, intake processor, system comparator, adaptation architect) run on sonnet by default.
- The orchestrating commands (`/quantum-lens`, `/quantum-solve`, `/quantum-full`) use opus.

## Output Directories

Quantum Lens creates output files in:
- `outputs/analyses/` - Saved perception analyses (score >= 7, or >= 9 for extended)
- `outputs/solutions/` - Saved solution reports and barrier logs

These directories are gitignored by default (only `.gitkeep` files are tracked).

## Verification

After setup, verify by running:
```bash
claude
# Then type:
/quantum-lens "concept: the attention economy" --depth quick
```

You should see a 2-lens quick analysis with all 8 template sections.
