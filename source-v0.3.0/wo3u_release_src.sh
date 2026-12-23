#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Copies the source of the WARRIORS OROCHI 3 Ultimate Android port into the public repository
# (warriors-orochi-3-ultimate-android) for a release: GPL-2.0-or-later, the source that goes with the released APK.
#   bash wo3u_release_src.sh [version]        (default 0.3.0; clones the repository next to this script if missing)
# What goes in: the port's build scripts and launcher sources (wo3u_*, dw8_* and the shared runtime patches and
# Sengoku Basara launcher code the build uses), patches/dmc_android.diff (every change of the dmc_android tree against
# its upstream gow3_android commit), SOURCES.md, NOTICE.md, BUILD.md, README.md and RELEASE_NOTES.md.
# The launcher art is made by make_dw8_assets.py at build time (no picture files in the repository).
# Never: a recomp module, a game dump, boot-linked.bin, eboot, out/, pass or shader dumps, saves, logs, game artwork,
# or the experimental widescreen patch list (wo3u_wide.xml). The script stops if anything like that got in.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
version=${1:-0.3.0}
repo=$here/warriors-orochi-3-ultimate-android
tree=$here/dmc_android
b4s=$here/B4S-Android
if [[ ! -d $repo/.git ]]; then
    git clone https://github.com/quinaaa/warriors-orochi-3-ultimate-android.git "$repo"
fi
[[ -d $tree/.git ]] || { echo "Tidak ada git di $tree" >&2; exit 1; }

files=(
    wo3u_android_apk.sh wo3u_android_run.sh wo3u_launcher.py wo3u_make_recomp.sh wo3u_wide_patch.py wo3u_60fps.xml
    wo3u_release_src.sh wo3u_publish.sh wo3u_cheats_patch.py wo3u_cheats_tab.kt wo3u_cheats_pane.java wo3u_cheats_badge.java
    wo3u_game_check.java wo3u_game_check_ui.kt wo3u_make_manifest.py wo3u_files.txt wo3u_defaults.java
    dw8_android_patch.py dw8_launcher.py make_dw8_assets.py
    re4_android_patch.py tr_android_patch.py tde_android_patch.py sds_android_patch.py bsr_android_patch.py
    kr_android_patch.py bsr_recomp_patch.py dmc_android_apk.sh
    bsr_launcher.py bsr_hud3.java bsr_hudpick.kt bsr_quina_recomp.java bsr_pkg_import.kt bsr_home_ui2.kt
    bsr_cheats_tab.kt bsr_cheats_pane.java bsr_cheats_badge.java bsr_bebas_neue.ttf bsr_bebas_neue_OFL.txt
)
for f in "${files[@]}" wo3u_repo_readme.md "wo3u_release_v$version.md"; do
    [[ -f $here/$f ]] || { echo "Tidak ada: $here/$f" >&2; exit 1; }
done

echo "== 1. Skrip dan sumber launcher -> $repo"
# Everything but .git and LICENSE is replaced.
find "$repo" -mindepth 1 -maxdepth 1 ! -name .git ! -name LICENSE -exec rm -rf {} +
for f in "${files[@]}"; do
    cp -f "$here/$f" "$repo/$f"
done
cp -f "$here/wo3u_repo_readme.md" "$repo/README.md"
cp -f "$here/wo3u_release_v$version.md" "$repo/RELEASE_NOTES.md"
# Only the launcher code and the driver list of Basara's custom launcher (no Basara art).
mkdir -p "$repo/bsr_launcher_custom/app/src/main/assets"
cp -r "$here/bsr_launcher_custom/app/src/main/java" "$repo/bsr_launcher_custom/app/src/main/java"
cp -f "$here/bsr_launcher_custom/app/src/main/assets/driver_sources.json" "$repo/bsr_launcher_custom/app/src/main/assets/"
[[ -f $repo/LICENSE ]] || cp -f "$tree/LICENSE" "$repo/LICENSE"

echo "== 2. Perubahan dmc_android terhadap upstream"
mkdir -p "$repo/patches"
base=$(git -C "$tree" merge-base HEAD '@{upstream}' 2>/dev/null || git -C "$tree" rev-parse HEAD)
url=$(git -C "$tree" remote get-url origin 2>/dev/null || echo "?")
exclude=(':!out' ':!.local-deps' ':!android-launcher-*' ':!**/*.bin' ':!**/*.elf' ':!**/*.prx' ':!**/*.sprx'
         ':!**/chunk_*.c' ':!**/*recomp*.so' ':!**/boot-linked*' ':!**/*.pkg' ':!**/link.json')
index=$(mktemp)
cp "$tree/.git/index" "$index"
GIT_INDEX_FILE=$index git -C "$tree" add -A -- . "${exclude[@]:2}"
GIT_INDEX_FILE=$index git -C "$tree" diff --cached "$base" --no-color --stat=200 -- . "${exclude[@]}" > "$repo/patches/dmc_android.stat"
GIT_INDEX_FILE=$index git -C "$tree" diff --cached "$base" --no-color -- . "${exclude[@]}" > "$repo/patches/dmc_android.diff"
rm -f "$index"

echo "== 3. SOURCES.md, NOTICE.md, BUILD.md, .gitignore"
b4s_url=$(git -C "$b4s" remote get-url origin 2>/dev/null || echo "?")
b4s_rev=$(git -C "$b4s" rev-parse HEAD 2>/dev/null || echo "?")
cat > "$repo/SOURCES.md" <<EOF
# Sources

The Android runtime and launcher are built from these upstream trees plus the changes in \`patches/\` and the
scripts in this repository. Generated $(date -u +%Y-%m-%d) for v$version.

| Tree | Upstream | Commit | Changes |
|---|---|---|---|
| \`dmc_android\` (zFitness/gow3_android with the ports' patches) | $url | \`$base\` | patches/dmc_android.diff |
| \`B4S-Android\` (PotatoRecomp / DeZer04): .pkg reader, recompiler bridge | $b4s_url | \`$b4s_rev\` | none |

Rebuilding: see BUILD.md.
EOF
cat > "$repo/NOTICE.md" <<'EOF'
# Credits and licences

This port is free software under the GNU General Public License, version 2 or (at your option) any later
version (LICENSE). It contains no game files: you play your own dump of the game.

- **gow3_android** by zFitness: the runtime (FEXCore x86-64 on ARM64, shadPS4's GPU) and the launcher this one is
  built from. GPL-2.0-or-later. https://github.com/zFitness/gow3_android
- **DW8XL PC Port / SanctuaryPort** by worrycloud23 (GPL-2.0): runtime work for the KTGL engine (same studio and
  engine as this game) that the Dynasty Warriors 8 port and this one build on.
- **B4S-Android** by PotatoRecomp / DeZer04: the .pkg reader and the recompiler bridge. GPL-2.0-or-later.
- The Dynasty Warriors 8 XL, Sengoku Basara 4 and Devil May Cry 4 SE ports (same author): launcher and runtime fixes.
- **shadPS4** (GPL-2.0-or-later), **FEX-Emu** (MIT), **Mesa** Turnip and PanVK drivers (MIT), SDL3 (zlib), FFmpeg (LGPL).
- **Bebas Neue** font by Dharma Type, SIL Open Font License 1.1 (bsr_bebas_neue_OFL.txt).
- Launcher artwork: drawn by make_dw8_assets.py for this project (no game images).

Port by Quina.

WARRIORS OROCHI © KOEI TECMO GAMES CO., LTD. Not affiliated with or endorsed by KOEI TECMO or Sony Interactive
Entertainment.
EOF
cat > "$repo/BUILD.md" <<EOF
# Building the APK

Linux (tested on Nobara / Fedora), about 30 GB free, internet for the first run.

1. Clone zFitness/gow3_android at the commit in SOURCES.md (with submodules) as \`dmc_android/\` next to these
   scripts and apply the changes (the launcher's pictures are left out, this port draws its own):
   \`git -C dmc_android apply --exclude='*.webp' --exclude='*.jpeg' ../patches/dmc_android.diff\`.
2. Clone B4S-Android at the commit in SOURCES.md as \`B4S-Android/\` next to these scripts.
3. Build: \`DW8_VERSION=$version bash wo3u_android_apk.sh\` (first run: Android SDK/NDK, FFmpeg and FEX take a while).
   Output: \`Warriors-Orochi-3-Ultimate-v$version.apk\`.

The APK holds no game code and no game artwork. On the phone, pick your own dump of CUSA00661 (folder or .pkg).
EOF
cat > "$repo/.gitignore" <<'EOF'
# never in this repository: game files and anything made from them
*.pkg
*.bin
*.elf
*.prx
*.sprx
*.apk
eboot*
boot-linked*
*recomp*.so
chunk_*.c
wo3u_wide.xml
dw8_assets_violet/
dmc_android/
B4S-Android/
dmc_deps/
out/
EOF

echo "== 4. Pemeriksaan: tidak ada file game"
bad=$(find "$repo" -path "$repo/.git" -prune -o -type f \( -iname '*.so' -o -iname 'chunk_*' -o -iname '*.bin' \
    -o -iname '*.elf' -o -iname 'eboot*' -o -iname '*.pkg' -o -iname '*.prx' -o -iname '*.sprx' -o -iname '*.apk' \
    -o -iname '*.zip' -o -iname '*.log' -o -iname '*.at9' -o -iname 'icon0*' -o -iname 'pic0*' -o -iname 'pic1*' \
    -o -iname 'param.sfo' -o -iname 'boot-linked*' -o -iname 'wo3u_wide.xml' \) -print)
big=$(find "$repo" -path "$repo/.git" -prune -o -path "$repo/patches" -prune -o -type f -size +2M -print)
if [[ -n $bad || -n $big ]]; then
    echo "STOP: file yang tidak boleh ikut:" >&2
    printf '%s\n' $bad $big >&2
    exit 1
fi
if grep -rIlE 'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}' "$repo" --exclude-dir=.git; then
    echo "STOP: ada token GitHub di file di atas" >&2
    exit 1
fi
if grep -qE '^(\+\+\+|---) .*(bsr_assets|dmc_assets|sds_assets|reo_assets|tde_assets|sek_assets|re5_assets|dw8_assets)/' "$repo/patches/"*.diff 2>/dev/null; then
    echo "STOP: diff menyentuh folder aset game" >&2
    exit 1
fi
echo "Source v$version disalin ke $repo ($(du -sh --exclude=.git "$repo" | cut -f1))"
git -C "$repo" status --short | head -40
