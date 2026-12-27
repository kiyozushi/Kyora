# Kyora Alpha 1 release checks

Run from the repository root on Linux. Keep the old archive and checksum.
Use Python 3.12 or newer, Bash and OpenSSH with ssh-keygen -Y.

## Prepare a separate candidate

```fish
python3 release/stage.py ~/Kyora-Release
```

Copy the printed candidate directory into the variable below. Only use a
completed run. A failed run can leave a partial directory.

```fish
set candidate ~/Kyora-Release/candidate-REPLACE
set check (mktemp -d ~/kyora-check-XXXXXX)
tar -xJf "$candidate/kyora-0.1.0-alpha.1-linux-x86_64.tar.xz" -C "$check"
and mkdir "$check/profile"
and env MOZ_ENABLE_WAYLAND=1 "$check/kyora/kyora" -no-remote -profile "$check/profile"
```

- Check **about:policies → Active** for DisableAppUpdate set to true and
  check **Errors**. Check About and General settings for disabled application
  updates. Verify no update is offered or downloaded after relaunch.
  Check the browser network log during a manual About check for application
  update requests. Do not share raw logs. If the policy is ignored or the
  browser still checks, hold the release. A system policy may override it.
- Check **about:support** for the extracted binary, dedicated profile,
  vendor and update channel. Manually selecting a profile proves only that
  test path. In a disposable OS account, launch normally and ensure neither
  browser adopts the other's profile, installation or default associations.
- The per-install policy applies to application updates. It does not block
  Mozilla traffic, add-on updates or remote services. Never apply a global
  policy to the user's Firefox. This is not compile-time updater removal.
- Confirm **about:license** opens and inspect the packaged KYORA notices.
  Check the app icon, About, menus, taskbar, file associations and installers
  for inherited Nightly or Firefox branding. Keep third-party attributions.
  In particular review Windows executable icons, since the branding script
  starts from Nightly and only explicitly replaces PNG and SVG icons.
- Repeat first launch, theme persistence, site and video tests on the final
  archive. Confirm no personal data, custom images, credentials or local paths.
  Check for links to the build tree. Test on a clean machine before promising
  compatibility. Do not use an unmaintained alpha for sensitive browsing.

## Source and licences

The source overlay contains the known modified browser paths from the six
patch scripts, local branding and selected Git-tracked inputs. It uses
the local checkout and does not prove the build provenance. Inspect it with
`tar -tJf` and compare your actual edits with a clean upstream extraction.
Check for any other changed or deleted files, generated inputs, third-party
licence obligations, artwork rights and unexpected private files. Include
missing sources before signing. Keep an exact copy of upstream source.
Check that the upstream link, release source link and contact route work for
recipients, including those without repository access. Supply the matching
source alongside binaries and keep it available. Do not release if unavailable.

MPL-covered files retain their terms. The notice leaves independent Kyora
files without a new licence. Decide which you own and want to license before
adding a blanket grant. Sharing source does not automatically grant reuse
rights. Avoid bundling personal imported art. Check upstream service and
search provider terms separately. This checklist is not legal clearance.

## Windows

The Windows workflow now applies the same six Kyora source patches as the
Linux build, including the distributor link in `about:license`, then runs
`mach package` and uploads the native package. A previous Windows
development artifact was smoke-tested, but that does not validate this
native package.

Download and extract the GitHub Actions artifact wrapper. Extract the
contained `Kyora-Windows-x64.zip` into a clean directory whose top level
contains `kyora.exe` and the runtime files. Pass that directory as the
Windows input to `release/stage.py`. The staging script adds Kyora notices
and the per-install update policy to a copy of the package.

Inspect and test the staged ZIP on Windows with a fresh profile. Confirm
`about:license`, `about:policies`, `about:support`, first launch, theme
persistence, browsing and video playback. Check the source revision and
compare Windows-specific changes to the source overlay. Include missing
changes and notices before signing. If using Authenticode, sign the intended
PE files with a trusted code-signing certificate and timestamp, then verify
with `signtool verify /pa /v kyora.exe`. Keep third-party signatures intact.
Without a certificate label it **not Authenticode signed**. An OpenSSH
signature does not establish a Windows publisher.

## Sign locally after testing

Run once and choose a strong passphrase when prompted.

```fish
bash release/sign.sh init
```

Keep an encrypted offline backup of the key pair in
`~/.local/share/kyora-release/`. Never upload the key directory, private keys or passphrase.
Keep using this key for future releases.
Verify the displayed fingerprint and post it through an independent trusted
channel. Only after reviewing and testing the final files run

```fish
bash release/sign.sh sign "$candidate"
```

Publish the archives, matching source, SHA256SUMS, SHA256SUMS.sig and
Kyora.pub together. The individual .sha256 files are convenience
copies. The signed manifest is authoritative. Do not change any archives
after signing. Verify from a clean download directory containing all assets.

```fish
ssh-keygen -lf Kyora.pub
```

Compare the full fingerprint against the independent record. Stop on any
difference. Then run

```fish
set allowed (mktemp)
and printf 'kyora %s\\n' (cat Kyora.pub) > "$allowed"
and ssh-keygen -Y verify -f "$allowed" -I kyora -n kyora-release -s SHA256SUMS.sig < SHA256SUMS
and sha256sum -c SHA256SUMS
```

## References

- [MPL distribution FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)
- [Mozilla distribution policy](https://www.mozilla.org/en-US/foundation/trademarks/distribution-policy/)
- [Application update policy](https://mozilla.github.io/policy-templates/#disableappupdate)
- [Windows signing](https://learn.microsoft.com/en-us/windows/win32/seccrypto/using-signtool-to-sign-a-file)
