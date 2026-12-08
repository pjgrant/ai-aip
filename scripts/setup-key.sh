#!/bin/bash

# Setup script for the Anthropic (Claude) API key used by the labs.

if [ -n "$1" ]; then
  KEY="$1"
else
  read -rp "Enter your Anthropic API key: " KEY
fi

if [ -z "$KEY" ]; then
  echo "Error: No key provided. Exiting."
  exit 1
fi

# Remember whether the key already arrived from the environment (for example a
# Codespace secret) before this script sets it for the current terminal.
PREEXISTING_KEY="${ANTHROPIC_API_KEY:-}"

# Set for current terminal
export ANTHROPIC_API_KEY="$KEY"

if grep -q "^export ANTHROPIC_API_KEY=" ~/.bashrc 2>/dev/null; then
  # A previous run of this script wrote the key here - replace it (key rotation).
  sed -i "s|^export ANTHROPIC_API_KEY=.*|export ANTHROPIC_API_KEY=$KEY|" ~/.bashrc
elif [ -n "$PREEXISTING_KEY" ]; then
  # The key already comes from the environment itself (for example a Codespace
  # secret). Don't copy it into ~/.bashrc, where a stale copy would silently
  # shadow a rotated secret in every future terminal.
  echo "Note: ANTHROPIC_API_KEY already comes from your environment, so it was not"
  echo "written to ~/.bashrc. It is set for this terminal."
else
  echo "export ANTHROPIC_API_KEY=$KEY" >> ~/.bashrc
fi

echo "Done! ANTHROPIC_API_KEY is set."
