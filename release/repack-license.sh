#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
obj=.firefox/obj-162.0.2
archive="$obj/dist/kyora-162.0.2.en-US.linux-x86_64.tar.xz"
python3 build/apply-license.py
./build/mach build faster
if ! grep -Fq 'kiyozushi (Kyora)' "$obj/browser/base/license.html"; then
    echo "Generated licence did not refresh. Stopping before packaging."
    exit 1
fi
stamp=$(mktemp)
trap 'rm -f "$stamp"' EXIT
./build/mach package
[[ -s "$archive" && "$archive" -nt "$stamp" ]] || { echo "No fresh archive found"; exit 1; }
dir=$(mktemp -d "$HOME/Kyora-Release/licence-XXXXXX")
name=kyora-0.1.0-alpha.1-linux-x86_64.tar.xz
cp "$archive" "$dir/$name"
(cd "$dir" && sha256sum "$name" > "$name.sha256")
python3 release/stage.py "$dir"
