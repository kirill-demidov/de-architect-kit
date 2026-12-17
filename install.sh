#!/usr/bin/env bash
# Copy the skills, agents and the /de-gate command into a repository.
#   ./install.sh /path/to/repo             never overwrites: stops if a file differs
#   ./install.sh /path/to/repo --force     replaces the kit's own files; the filled profile is kept
set -euo pipefail

source_dir="$(cd "$(dirname "$0")" && pwd)/.claude"
target="${1:-}"
force="${2:-}"
if [[ ! -d "$target" || ( -n "$force" && "$force" != "--force" ) ]]; then
  echo "usage: ./install.sh /path/to/repo [--force]" >&2
  exit 1
fi
target="$(cd "$target" && pwd)/.claude"

conflicts=0
while IFS= read -r file; do
  if [[ -e "$target/$file" ]] && ! cmp -s "$source_dir/$file" "$target/$file"; then
    echo "differs: $target/$file" >&2
    conflicts=1
  fi
done < <(cd "$source_dir" && find . -type f ! -name '.DS_Store' | sed 's|^\./||')
if [[ $conflicts == 1 && "$force" != "--force" ]]; then
  echo "Nothing was copied. Compare the files, then run again with --force to replace them." >&2
  exit 2
fi

while IFS= read -r file; do
  mkdir -p "$target/$(dirname "$file")"
  cp "$source_dir/$file" "$target/$file"
done < <(cd "$source_dir" && find . -type f ! -name '.DS_Store' | sed 's|^\./||')

if [[ -e "$target/de-profile.md" ]]; then
  echo "kept: $target/de-profile.md"
else
  cp "$source_dir/de-profile.template.md" "$target/de-profile.md"
  echo "created: $target/de-profile.md — fill it in"
fi
echo "Done. Restart Claude Code in the repository and type /de-architect"
