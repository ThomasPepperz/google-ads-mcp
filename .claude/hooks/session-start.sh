#!/bin/bash
# SessionStart hook for google-ads-mcp
# Mirrored from ThomasPepperz/utilities pattern (PR #48).
#
# Behaviors:
#   0. Trust tier reminder + active claude/* branches
#   1. Install Python deps from requirements.txt
#   2. Read CLAUDE.md + recent decision docs
#   3. Show open PRs and stale branches
#
# Only runs in remote (Claude Code on the web) sessions.

set -euo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  echo '{}'
  exit 0
fi

REPO_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$REPO_DIR"
CONTEXT_FILE="$(mktemp)"

{
  echo "## Trust tier reminder (per utilities/CLAUDE.md)"
  echo ""
  echo "Default tier this session: **GREEN**. Keywords override: yolo / draft / dry-run / ask first."
  echo "Always-pause: force-push, branch delete on unmerged work, prod env changes, external sends, public<->private flips, CI secrets."
  echo "Always-do: read audits, draft PRs, tests/lint/typecheck, typos, patch-bumps."
  echo ""

  echo "## CLAUDE.md"
  echo ""
  if [ -f "CLAUDE.md" ]; then
    head -50 CLAUDE.md
  fi
  echo ""

  echo "## Dependency install"
  echo ""
  if [ -f "requirements.txt" ]; then
    echo "- Installing requirements.txt"
    pip install --quiet -r requirements.txt 2>&1 | tail -3 || echo "  (pip install failed; see logs)"
  fi
  echo ""

  echo "## Open PRs + claude/* branches"
  echo ""
  if command -v gh >/dev/null 2>&1 && [ -n "${GH_TOKEN:-}${GITHUB_TOKEN:-}" ]; then
    gh pr list --state open --limit 10 --json number,title,isDraft,headRefName \
      --jq '.[] | "- #\(.number) [\(if .isDraft then "draft" else "ready" end)] \(.title)"' \
      2>/dev/null || echo "_gh pr list failed._"
  fi
  echo ""
} >> "$CONTEXT_FILE"

python3 -c "
import json
with open('$CONTEXT_FILE') as f:
    ctx = f.read()
print(json.dumps({
    'hookSpecificOutput': {
        'hookEventName': 'SessionStart',
        'additionalContext': ctx,
    }
}))
"

rm -f "$CONTEXT_FILE"
