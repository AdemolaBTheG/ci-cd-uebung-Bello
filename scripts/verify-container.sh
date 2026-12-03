#!/usr/bin/env bash
set -euo pipefail

image="${1:?Usage: bash scripts/verify-container.sh IMAGE [PLATFORM]}"
platform="${2:-}"
options=(--rm)
if [[ -n "$platform" ]]; then
  options+=(--platform "$platform")
fi

# A successful process exit alone would not detect a wrong entry point/output.
actual="$(docker run "${options[@]}" "$image")"
expected="$(cat <<'EOF'
Sum(2,3) = 5
sumUp=10, addAll=10
isPalindrome('Anna')? true
safeParseInt('42'): 42
safeParseInt('x'): 0
EOF
)"
printf '%s\n' "$actual"
if [[ "$actual" != "$expected" ]]; then
  printf '\nContainer output differs from the expected five lines.\n' >&2
  diff -u <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") || true
  exit 1
fi
printf '\nVerified: expected output, exit code 0.\n'
