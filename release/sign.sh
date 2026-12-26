#!/usr/bin/env bash
set -euo pipefail
umask 077
key="$HOME/.local/share/kyora-release/signing_ed25519"
if [[ "${1:-}" == init ]]; then
    mkdir -p -m700 "$(dirname "$key")"
    if [[ -e "$key" || -e "$key.pub" ]]; then
        echo 'Refusing to replace an existing key.'
        ssh-keygen -lf "$key.pub"
        exit 1
    fi
    ssh-keygen -t ed25519 -a 100 -C Kyora-Alpha -f "$key"
    ssh-keygen -lf "$key.pub"
    exit
fi
[[ "${1:-}" == sign && $# == 2 && -f "$key" && -f "$key.pub" ]] || { echo 'Use init or sign CANDIDATE_DIRECTORY'; exit 1; }
cd "$2"
base=kyora-0.1.0-alpha.1
files=("$base-linux-x86_64.tar.xz" "$base-source-overlay.tar.xz")
if [[ -f "$base-windows-x64.zip" ]]; then files+=("$base-windows-x64.zip"); fi
for f in "${files[@]}"; do
    [[ -f "$f" && ! -L "$f" && "$(sha256sum "$f")" == "$(cat "$f.sha256")" ]] || { echo "Check failed: $f"; exit 1; }
done
set -C
cat "$key.pub" > Kyora.pub
sha256sum "${files[@]}" > SHA256SUMS
[[ ! -e SHA256SUMS.sig ]]
ssh-keygen -Y sign -f "$key" -n kyora-release SHA256SUMS
allowed=$(mktemp)
trap 'rm -f "$allowed"' EXIT
printf 'kyora %s\n' "$(cat Kyora.pub)" >| "$allowed"
ssh-keygen -Y verify -f "$allowed" -I kyora -n kyora-release -s SHA256SUMS.sig < SHA256SUMS
sha256sum -c SHA256SUMS
ssh-keygen -lf Kyora.pub
