#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Publishes a release of the WARRIORS OROCHI 3 Ultimate Android port on GitHub, source and APK together:
#   1. checks the APK (no recomp module, no game files)   2. wo3u_release_src.sh   3. commit and push   4. the release
#   bash wo3u_publish.sh cek [version]     everything up to the commit; nothing leaves this PC
#   bash wo3u_publish.sh rilis [version]   publishes
# Needs git and GitHub's own CLI (gh), signed in by you.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
mode=${1:-} version=${2:-0.3.0}
case $mode in cek|rilis) ;; *) echo "Pakai: bash wo3u_publish.sh cek   lalu   bash wo3u_publish.sh rilis" >&2; exit 1 ;; esac
slug=quinaaa/warriors-orochi-3-ultimate-android
repo=$here/warriors-orochi-3-ultimate-android
apk=$here/Warriors-Orochi-3-Ultimate-v$version.apk
notes=$here/wo3u_release_v$version.md
stop() { echo "STOP: $*" >&2; exit 1; }
for f in "$apk" "$notes" "$here/wo3u_release_src.sh"; do [[ -f $f ]] || stop "tidak ada $f"; done
for f in wo3u_launcher.py wo3u_defaults.java wo3u_game_check.java wo3u_game_check_ui.kt wo3u_cheats_patch.py wo3u_cheats_tab.kt \
         wo3u_cheats_pane.java wo3u_cheats_badge.java wo3u_wide_patch.py dw8_android_patch.py wo3u_files.txt; do
    [[ $apk -nt $here/$f ]] || stop "$f lebih baru dari APK: build ulang v$version dulu"
done

echo "== 1. Periksa APK v$version"
python3 - "$apk" <<'PY'
import re, sys, zipfile
names = zipfile.ZipFile(sys.argv[1]).namelist()
bad = [n for n in names if n.startswith('assets/quina/') or
       re.search(r'recomp\.so$|eboot|boot-linked|\.(pkg|prx|sprx|elf|at9)$|param\.sfo$|linkdata', n, re.I)]
if bad:
    sys.exit('STOP: APK berisi file yang tidak boleh dibagikan:\n  ' + '\n  '.join(bad[:20]))
print(f'   aman: {len(names)} file, tanpa modul recomp dan tanpa file game')
PY

echo "== 2. Source"
if [[ -d $repo/.git ]]; then
    git -C "$repo" fetch -q origin
    branch=$(git -C "$repo" symbolic-ref --short HEAD)
    [[ $(git -C "$repo" rev-list --count "HEAD..origin/$branch") == 0 ]] || {
        git -C "$repo" checkout -q -- . && git -C "$repo" merge -q --ff-only "origin/$branch" || stop "repo lokal dan GitHub berbeda; kirim pesan ini"; }
fi
bash "$here/wo3u_release_src.sh" "$version"
branch=$(git -C "$repo" symbolic-ref --short HEAD)
git -C "$repo" add -A
git -C "$repo" ls-files | grep -iE '\.(pkg|bin|elf|prx|sprx|apk|so)$' && stop "file di atas tidak boleh masuk repo"
if [[ $mode == cek ]]; then
    git -C "$repo" diff --cached --stat | tail -45
    echo "Cek selesai: belum ada yang dikirim. Kalau sudah cocok: bash wo3u_publish.sh rilis"
    exit 0
fi

echo "== 3. Kirim source ke GitHub"
command -v gh >/dev/null || stop "gh belum ada: sudo dnf install gh"
gh auth status >/dev/null 2>&1 || stop "gh belum login: jalankan  gh auth login  (pilih GitHub.com, HTTPS, Login with a web browser)"
if gh release view "v$version" -R "$slug" >/dev/null 2>&1; then stop "rilis v$version sudah ada di GitHub"; fi
if ! git -C "$repo" diff --cached --quiet; then
    git -C "$repo" -c user.name=Quina -c user.email=78316456+quinaaa@users.noreply.github.com commit -q \
        -m "WARRIORS OROCHI 3 Ultimate for Android v$version (source)"
fi
git -C "$repo" -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin "HEAD:$branch"

echo "== 4. Rilis v$version"
full=$(mktemp)
trap 'rm -f "$full"' EXIT
cat "$notes" > "$full"
printf '\nSHA-256 of `%s`: `%s`\n' "$(basename "$apk")" "$(sha256sum "$apk" | cut -d' ' -f1)" >> "$full"
gh release create "v$version" "$apk" -R "$slug" --target "$(git -C "$repo" rev-parse HEAD)" \
    --title "Warriors Orochi 3 Ultimate for Android v$version" --notes-file "$full" --latest
gh release view "v$version" -R "$slug" --json url,assets --jq '.url, (.assets[] | "\(.name)  \(.size) byte")'
