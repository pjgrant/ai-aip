#!/usr/bin/env bash
# Health check for the Claude (Anthropic) setup used by the labs.
# Usage:  bash scripts/check-claude.sh
set -uo pipefail

MODEL="${LAB_MODEL:-claude-haiku-5-5}"

if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "ANTHROPIC_API_KEY = MISSING"
  echo
  echo "Run 'source scripts/setup-key.sh' first (README steps 4 and 5)."
  exit 1
fi
echo "ANTHROPIC_API_KEY = set (${#ANTHROPIC_API_KEY} chars)"
echo

code=$(curl -sS -o /tmp/claude_check.json -w '%{http_code}' \
  https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d "{\"model\":\"$MODEL\",\"max_tokens\":5,\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}]}") || code="000"

if [ "$code" = "200" ]; then
  echo "OK    $MODEL answers"
else
  echo "FAIL  $MODEL returned HTTP $code"
  cat /tmp/claude_check.json 2>/dev/null; echo
  exit 1
fi
