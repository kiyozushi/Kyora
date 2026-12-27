# Kyora v0.1.0-alpha.1 · Release candidate

Kyora brings Canvas Studio to the home page and new tabs. Choose one of six landscapes or import your own image, adjust its framing and let the colours carry through to the tabs and toolbar.

## Linux x86_64

The extracted package launched with a fresh profile on EndeavourOS under Wayland. It opened with Midnight, then restored Aurora and its toolbar colours after a restart. GitHub loaded and YouTube played video. Other Linux distributions remain untested.

- Archive — `kyora-0.1.0-alpha.1-linux-x86_64.tar.xz` (approximately 86 MiB)
- Checksum — `kyora-0.1.0-alpha.1-linux-x86_64.tar.xz.sha256`

Follow the Linux instructions in the README to verify the archive and start with an isolated profile.

## Windows x64

Nico tested an earlier Windows development build on Windows 11 and reported successful startup, browsing, video playback, theme switching and persistence after restart. A second tester confirmed the native package launched on Windows 10 (build 19045) with a dedicated profile and reported that playback and theme persistence worked.

Extract `kyora-0.1.0-alpha.1-windows-x64.zip` completely. Open PowerShell in the extracted folder containing `kyora.exe` and run

```powershell
New-Item -ItemType Directory -Force -Path .\test-profile | Out-Null
.\kyora.exe -no-remote -profile "$PWD\test-profile"
```

## Verify the download

The Ed25519 signature covers the SHA-256 manifest for both browser archives and the source bundle. The Windows executable has no Kyora Authenticode signature.

Download `Kyora.pub`, `SHA256SUMS`, `SHA256SUMS.sig` and your archive into one directory. Run `ssh-keygen -lf Kyora.pub` and compare the fingerprint with the developer's independent announcement before trusting the key. In Bash on Linux, run

```bash
allowed=$(mktemp) || exit 1
printf 'kyora %s\n' "$(cat Kyora.pub)" > "$allowed"
ssh-keygen -Y verify -f "$allowed" -I kyora -n kyora-release -s SHA256SUMS.sig < SHA256SUMS &&
  sha256sum --ignore-missing -c SHA256SUMS
rm -f "$allowed"
```

Confirm a good signature and an OK result for your specific archive.

## Source

Extract `kyora-0.1.0-alpha.1-source-overlay.tar.xz`, then extract the inner archive for your platform. Follow its `SOURCE.txt` to verify the Firefox 162.0.2 source and apply the matching overlay.

## Credits

- **Developer:** kiyozushi
- **First external Windows tester:** Nico
- **Browser foundation:** Firefox contributors

## Testing scope

This early build uses Firefox 162.0.2 as its base. The packages include a policy to disable browser updates. Check for new releases manually. Normal launch profile isolation remains unverified. Keep your regular browser as the default. When reporting an issue, include your operating system, the steps to reproduce it and what happened after restarting Kyora.
