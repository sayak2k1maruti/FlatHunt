#!/bin/zsh
# Build dist/flathunt-skill.zip for uploading to the Claude app (Settings → Capabilities → Skills).
# Shared files (scoring rubric, portal guide, report page) are copied from their single source.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
mkdir -p "$BUILD/flathunt" "$ROOT/dist"
cp "$ROOT/claude-app-skill/flathunt/SKILL.md"           "$BUILD/flathunt/SKILL.md"
cp "$ROOT/.claude/skills/flathunt/scoring.md"           "$BUILD/flathunt/scoring.md"
cp "$ROOT/.claude/skills/flathunt/portal-guide.md"      "$BUILD/flathunt/portal-guide.md"
cp "$ROOT/report/index.html"                            "$BUILD/flathunt/report.html"
rm -f "$ROOT/dist/flathunt-skill.zip"
(cd "$BUILD" && zip -qr -X "$ROOT/dist/flathunt-skill.zip" flathunt)
echo "Built dist/flathunt-skill.zip:"
unzip -l "$ROOT/dist/flathunt-skill.zip" | tail -n +2
