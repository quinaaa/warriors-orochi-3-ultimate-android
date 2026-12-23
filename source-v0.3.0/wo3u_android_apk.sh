#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds WARRIORS OROCHI 3 Ultimate (CUSA00661) for Android, as dw8_android_apk.sh builds DW8 (same studio and engine):
#   1. the ports' runtime patches (dw8_android_patch.py carries the wo3u-* fixes and run-bionic's CUSA00661 settings)
#   2. the Android runtime (dmc_android_apk.sh)
#   3. the launcher (wo3u_launcher.py: DW8's launcher, app id com.lxnis.wo3u, folder CUSA00661)
#   4. the APK. With PS4/wo3u_recomp/recomp.so (wo3u_make_recomp.sh, from your own eboot) it is the personal
#      Warriors-Orochi-3-Ultimate-quina.apk (com.lxnis.wo3u.quina): for your own phones only, never shared.
#   bash wo3u_android_apk.sh            build
#   bash wo3u_android_apk.sh install    build and install over adb
# Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android); runtime work after DW8XL PC Port by
# worrycloud23 (GPL-2.0). The APK holds no game code (except the personal recomp module) and no game artwork.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
install=0
for arg in "$@"; do
    case $arg in
        install) install=1 ;;
        *) echo "Argumen tidak dikenal: $arg (pakai: install)" >&2; exit 1 ;;
    esac
done
assets=$here/dw8_assets_violet apk_name=Warriors-Orochi-3-Ultimate-debug.apk
[[ -z ${DW8_VERSION:-} ]] || apk_name=Warriors-Orochi-3-Ultimate-v$DW8_VERSION.apk
# dw8-android-recomp (as bsr-android-quina): the debug build puts the recomp module made from your own eboot (wo3u_recomp/recomp.so) into the
# APK; the launcher installs it into files/quina_b4s (QuinaRecomp.java) and the game runs without FEX for its own
# code. The module is made from the game's code: a release build (DW8_VERSION) never holds it.
# Looked for at Project/wo3u_recomp/recomp.so, then ../PS4/wo3u_recomp/recomp.so; a file under 1 MB is no module.
personal=0 recomp_so=
for f in "$here/wo3u_recomp/recomp.so" "$here/../PS4/wo3u_recomp/recomp.so"; do
    if [[ -f $f && $(stat -c %s "$f") -gt 1048576 ]]; then recomp_so=$(cd "$(dirname "$f")" && pwd)/recomp.so; break; fi
done
if [[ -z ${DW8_VERSION:-} && ${DW8_PERSONAL:-1} != 0 && -n $recomp_so ]]; then personal=1; fi
# dw8-android-quina: the APK with the module is the personal one (Warriors-Orochi-3-Ultimate-quina.apk, app id
# com.lxnis.wo3u.quina); without it Warriors-Orochi-3-Ultimate-debug.apk (.debug), a release none.
if [[ $personal == 1 ]]; then
    export DW8_ID_SUFFIX=.quina; apk_name=Warriors-Orochi-3-Ultimate-quina.apk
elif [[ -n ${DW8_VERSION:-} ]]; then
    export DW8_ID_SUFFIX=
else
    export DW8_ID_SUFFIX=.debug
fi
repo=${DW8_REPO:-$here/dmc_android}
deps=$here/dmc_deps
for f in re4_android_patch.py tr_android_patch.py tde_android_patch.py sds_android_patch.py bsr_android_patch.py kr_android_patch.py \
         dw8_android_patch.py wo3u_wide_patch.py wo3u_cheats_patch.py wo3u_60fps.xml bsr_launcher.py dw8_launcher.py wo3u_launcher.py make_dw8_assets.py dmc_android_apk.sh; do
    [[ -f $here/$f ]] || { echo "Tidak ada: $here/$f" >&2; exit 1; }
done

[[ -d $assets ]] || python3 "$here/make_dw8_assets.py" "$assets"
echo "== 1. Patch runtime (RE4, Tomb Raider, The Seven Deadly Sins, Sengoku Basara 4, KR, Dynasty Warriors 8 XL)"
(cd "$repo" && python3 "$here/re4_android_patch.py" && python3 "$here/tr_android_patch.py" &&
    python3 "$here/tde_android_patch.py" && python3 "$here/sds_android_patch.py" &&
    python3 "$here/bsr_android_patch.py" && python3 "$here/kr_android_patch.py" &&
    python3 "$here/dw8_android_patch.py" && python3 "$here/wo3u_wide_patch.py" && # wo3u-android-widevp
    python3 "$here/wo3u_cheats_patch.py" && # wo3u-cheats: One Hit Kill
    # bsr-android-recomp: B4S-Android's recompiler bridge, when B4S-Android is cloned next to dmc_android
    # (on only with BSR_RECOMP in bsr.env and a module made from the player's own eboot).
    { [[ ! -d $here/B4S-Android ]] || python3 "$here/bsr_recomp_patch.py" . "$here/B4S-Android"; })

if [[ ${DW8_SKIP_RUNTIME:-0} != 1 ]]; then
    echo "== 2. Runtime Android (lewat dmc_android_apk.sh; bagian yang sudah ada dilewati)"
    bash "$here/dmc_android_apk.sh" "$repo"
fi
[[ -x $repo/out/bionic/bin/gow3-probe ]] || { echo "Runtime belum di-build (out/bionic)." >&2; exit 1; }

echo "== 3. Launcher Warriors Orochi 3 Ultimate"
python3 "$here/wo3u_launcher.py" "$repo" "$assets"
quina=$repo/android-launcher-wo3u/app/src/main/assets/quina # dw8-android-recomp
rm -rf "$quina"
if [[ $personal == 1 ]]; then
    mkdir -p "$quina"
    cp -f "$recomp_so" "$quina/bsr_recomp.so"
    echo "APK pribadi (quina): modul recomp ikut dari $recomp_so ($(du -h "$quina/bsr_recomp.so" | cut -f1)), hanya untuk HP sendiri"
fi

echo "== 4. APK"
export ANDROID_HOME=${ANDROID_HOME:-$HOME/Android/Sdk} ANDROID_SDK_ROOT=${ANDROID_HOME:-$HOME/Android/Sdk}
for jdk in /usr/lib/jvm/java-21-openjdk /usr/lib/jvm/java-21 "$deps/jdk-21"; do
    [[ -x $jdk/bin/javac ]] && { export JAVA_HOME=$jdk; break; }
done
[[ -n ${JAVA_HOME:-} ]] || { echo "JDK 21 belum ada: jalankan dmc_android_apk.sh dulu." >&2; exit 1; }
[[ -x $deps/bin/shasum ]] && export PATH=$deps/bin:$PATH
export PATH=$JAVA_HOME/bin:$PATH
cd "$repo/android-launcher-wo3u"
printf 'sdk.dir=%s\n' "$ANDROID_HOME" > local.properties
./gradlew --no-daemon :app:assembleDebug
apk=$(ls -t app/build/outputs/apk/debug/*.apk | head -1)
# dw8-android-recomp: only a personal build may hold the module; any other APK with it is refused.
has_mod=$(python3 -c 'import sys,zipfile; print(int(any(n.startswith("assets/quina/") for n in zipfile.ZipFile(sys.argv[1]).namelist())))' "$apk")
if [[ $personal != 1 && $has_mod == 1 ]]; then
    rm -f "$apk"; echo "STOP: APK rilis berisi modul recomp; APK dihapus." >&2; exit 1
fi
if [[ $personal == 1 && $has_mod != 1 ]]; then
    echo "STOP: modul recomp tidak masuk ke APK pribadi." >&2; exit 1
fi
cp -f "$apk" "$here/$apk_name"
echo "Selesai: $here/$apk_name ($(du -h "$here/$apk_name" | cut -f1))"
if [[ $install == 1 ]]; then
    adb=$(command -v adb || echo "$ANDROID_HOME/platform-tools/adb")
    # gameturbo-install (2026-12-17): installed as the system installer would (installerPackageName set), so
    # Xiaomi Game Turbo lists the port as a game at once; installs from adb (installer null) were not seen.
    "$adb" install -r -i com.google.android.packageinstaller "$here/$apk_name"
fi
