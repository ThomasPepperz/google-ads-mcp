# CLAUDE.md — google-ads-mcp

User-global rules live in **`ThomasPepperz/utilities/CLAUDE.md`** (mirrored
from `~/.claude/CLAUDE.md` on the workstation). That file is the single
source of truth for cross-repo conventions:

- Pushing files via the GitHub MCP — size discipline
- Workflow-cascade pattern + anti-recursion gotcha
- Decision-tracking convention
- Trust tier system
- GitHub ↔ Teamwork linking
- Task lifecycle & successor-task discipline
- Recommendation-tracking discipline + capture-first refinement
- PM discipline & critical-path analysis
- Workflow & tooling gotchas
- Async work & polling discipline — ScheduleWakeup vs auto-notifications

## google-ads-mcp-specific notes

- This repo is a **FastMCP server** for Google Ads campaign reporting + GAQL queries.
- **Deployment**: Railway via `railway up` CLI. No `railway.toml`; service configured in Railway dashboard.
- **Auth**: Google OAuth2 + developer token. Env vars: `GOOGLE_ADS_DEVELOPER_TOKEN`, `GOOGLE_ADS_CLIENT_ID`, `GOOGLE_ADS_CLIENT_SECRET`, `GOOGLE_ADS_REFRESH_TOKEN`, `GOOGLE_ADS_LOGIN_CUSTOMER_ID`, `GOOGLE_ADS_CUSTOMER_ID`.
- Read-only by default. No `*_ALLOW_DESTRUCTIVE` gate yet — add one when write tools are introduced.
- **Refactor candidate**: single-commit scaffold from 2026-05-07; untouched since. Confirm production status before significant changes. Tracked as tw#39854906.
- Transferred from `DataDisciples/google-ads-mcp` on 2026-05-13 (see `utilities/docs/decisions/2026-05-13-datadisciples-migration-COMPLETED.md`).

> **CI mirror:** this file is read by `claude-code-action` running in GitHub Actions on this repo. The agent's session also loads `utilities/CLAUDE.md` for the canonical global rules.
