#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# First try of WARRIORS OROCHI 3 Ultimate (CUSA00661, KOEI TECMO / Omega Force) on the desktop build of
# dmc_android, with Dynasty Warriors 8 XL's settings: same studio and engine (KTGL), so the DW8 runtime exports
# (event flags, dialogs, ulthreads, NGS2) are on (DW8_PORT=1).
# Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android); DW8 settings follow DW8XL PC Port by
# worrycloud23 (https://github.com/worrycloud23/dw8xl-pc-port, GPL-2.0), itself SanctuaryPort by Cadu Gimenes.
#   bash wo3u_android_run.sh            play
#   bash wo3u_android_run.sh --check    only list imports the runtime still lacks (--check-imports)
#   WO3U_TIMEOUT=60 bash wo3u_android_run.sh   stop after 60 s and log every thread (for hangs)
#   WO3U_60FPS=1 bash wo3u_android_run.sh      battles at 60 FPS (wo3u_60fps.xml)
#   WO3U_HUD=0 bash wo3u_android_run.sh        no performance overlay (FPS, frame time)
#   WO3U_WIDE=2560 bash wo3u_android_run.sh    EXPERIMENT: the game's screen 2560x1080 (ultrawide)
# Log: $out/run.log. Nothing of the game is copied or shared; only your own dump is read.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
repo=${WO3U_REPO:-$here/dmc_android}
game=${WO3U_GAME:-/run/media/anisa/e98f7099-1fcf-4b2d-bf22-10f79ec537d7/PS4/CUSA00661}
out=${WO3U_OUT:-/run/media/anisa/201b851b-6d87-4a19-9a80-f5643a1f35a8/PS4/wo3u_android_out}
user=${WO3U_USER:-/run/media/anisa/201b851b-6d87-4a19-9a80-f5643a1f35a8/PS4/wo3u_android_user}
probe=$repo/out/desktop/dmc-probe
scripts=$repo/scripts
[[ -x $probe ]] || { echo "Belum di-build: cd $repo; bash $here/dmc_android_build.sh ." >&2; exit 1; }
[[ -f $game/eboot.bin ]] || { echo "Folder game tidak berisi eboot.bin: $game" >&2; exit 1; }
mkdir -p "$out" "$user/gpu"

# Own GPU cache and settings file (not the other ports').
export GOW3_GPU_USER_DIR=$user/gpu
export DW8_PORT=1 # the runtime's DW8 exports (same engine)
export WO3U_PORT=1 # wo3u-dialogs: message dialog answers in the PS4 layout (dw8_android_patch.py)
# Frame limit 30: battles ask the game for a 2-vblank interval and step the world by it. wo3u-60fps: WO3U_60FPS=1
# adds wo3u_60fps.xml's "60 FPS" patch (the logic and frame interval forced to 1 vblank, as the menus already run)
# and a frame limit of 60.
export WO3U_60FPS=${WO3U_60FPS:-0}
if [[ $WO3U_60FPS == 1 ]]; then export GOW3_FPS_LIMIT=${GOW3_FPS_LIMIT:-60}; else export GOW3_FPS_LIMIT=${GOW3_FPS_LIMIT:-30}; fi
# Shadows off (WO3U_SHADOWS=1: on): depth-only draws into square shadow maps and the sizes listed are skipped;
# other depth-only targets are logged once ("kept (not square)"). 2048x4096: DW8's sun shadow map (same engine).
if [[ ${WO3U_SHADOWS:-0} != 1 ]]; then
    export GOW3_DMC_NO_SHADOWS=1
    export GOW3_SHADOW_SIZES=${GOW3_SHADOW_SIZES:-2048x4096}
fi
export GOW3_MAX_COMPUTE_SHADER_KB=${GOW3_MAX_COMPUTE_SHADER_KB:-256} # dw8-android-bigcs2
export GOW3_CONFIG=${GOW3_CONFIG:-$user/wo3u.ini}
# wo3u-hud: the performance overlay (FPS, frame time, GPU, CPU) in a corner; WO3U_HUD=0 hides it.
touch "$GOW3_CONFIG"
if grep -q '^show_fps=' "$GOW3_CONFIG"; then
    sed -i "s/^show_fps=.*/show_fps=$([[ ${WO3U_HUD:-1} == 1 ]] && echo 1 || echo 0)/" "$GOW3_CONFIG"
else
    echo "show_fps=$([[ ${WO3U_HUD:-1} == 1 ]] && echo 1 || echo 0)" >> "$GOW3_CONFIG"
fi
# The safe GPU settings the other ports start with.
export GOW3_VK_RECORD_THREAD=${GOW3_VK_RECORD_THREAD:-0}
export GOW3_DRAW_PIPE=${GOW3_DRAW_PIPE:-0}
export GOW3_UPSCALER=${GOW3_UPSCALER:-off}
export GOW3_OBJECT_MOTION=${GOW3_OBJECT_MOTION:-0}
export GOW3_NAN_GUARD=${GOW3_NAN_GUARD:-0}
export GOW3_TOGGLE_FILE=$out/toggles.txt
# Sound: the game mixes with libSceNgs2 (the host mixer, as DMC4, Basara, RE5).
export GOW3_NGS2=${GOW3_NGS2:-1}
export GOW3_NGS2_MATRIX_FIT=${GOW3_NGS2_MATRIX_FIT:-1}
# Stream voices keep playing while the game refills them (CONTINUE flag; dw8_android_patch.py).
export GOW3_NGS2_CONTINUE=${GOW3_NGS2_CONTINUE:-1}
# ATRAC9 decoder for the movies and speech (sceAudiodec; dw8_android_patch.py).
export DW8_AUDIODEC=${DW8_AUDIODEC:-1}
# Sound: DW8XL PC Port's full NGS2 (src/ngs2_dw8; custom submixers, reverb, streams).
export DW8_NGS2_FULL=${DW8_NGS2_FULL:-1}
# As DW8XL PC Port's profile for CUSA00159/CUSA00365: NGS2 custom module 0x12 (an effect) is skipped.
export SANCTUARY_NGS2_SKIP_UNKNOWN=${SANCTUARY_NGS2_SKIP_UNKNOWN:-1}
# FORCE_DEGAMMA on 8-bit formats only, as the hardware (DW8XL PC Port; the dark gameplay).
export GOW3_DEGAMMA_8BIT=${GOW3_DEGAMMA_8BIT:-1}
# AppContent for every service label (no DLC unless a package is there).
export GOW3_ADDCONT_DIR=${GOW3_ADDCONT_DIR:-$(dirname "$game")/addcont}
gpu_lib=$repo/out/desktop/gpu-clang/libgow3gpu.so
stamp="$(stat -c %Y "$gpu_lib" 2>/dev/null || echo 0)"
if [[ $(cat "$user/gpu/cache.stamp" 2>/dev/null) != "$stamp" ]]; then
    rm -rf "$user/gpu/cache/CUSA00661" "$user/gpu/cache/CUSA00661.zip"
    echo "$stamp" > "$user/gpu/cache.stamp"
fi
# wo3u-android-reso: WO3U_RES=<W>x<H> (640x360, 854x480, 960x540, 1280x720) draws the 3D scene into smaller proxies,
# as the Android build does at 360p-720p (GOW3_SCENE_LAYOUT=wo3u: its forward passes); with them DW8's Android
# toggles (scene proxies on, prepared resources off).
if [[ -n ${WO3U_RES:-} ]]; then
    export GOW3_SCENE_RES=$WO3U_RES GOW3_SCENE_LAYOUT=${GOW3_SCENE_LAYOUT:-wo3u} # wo3u-layout: forward rendering
    echo "${DW8_TOGGLES:-576034141791858688}" > "$GOW3_TOGGLE_FILE" # wo3u-toggles: DW8's, SceneHalfRes off
else
    echo "${DW8_TOGGLES:-576456354256920576}" > "$GOW3_TOGGLE_FILE"
fi

# Like DW8XL, the game bundles libc and Fios2 (sce_module; Face, Hand, Smart and S3DConversion are camera and 3D
# extras the PC port does not link either).
if [[ ! -f $out/boot-linked.bin || $game/eboot.bin -nt $out/boot-linked.bin || $scripts/link_modules.py -nt $out/boot-linked.bin || $probe -nt $out/boot-linked.bin ]]; then
    python3 "$scripts/prepare.py" "$game" --out "$out"
    python3 "$scripts/link_modules.py" "$game" --out "$out"
fi
python3 "$scripts/content_profile.py" "$game" --out "$out" --sku full
args=("$out/boot-linked.bin" --content-profile "$out/content.bin" --app0 "$game" --user "$user" --timeout "${WO3U_TIMEOUT:-0}")
# wo3u-wide (EXPERIMENT): WO3U_WIDE=<W> (e.g. 2560: 2560x1080) widens the game's screen size: the KTGL engine's
# configuration (0x76a741, both sizes), the three display buffers (0x67d75a...) and the 1- and 2-player viewports
# (0x4c51e8, 0x4c5222). Whether the cameras follow (more at the sides) or stretch is what this tries out.
# wo3u-android-widevp: the GPU side widens the passes' 16:9 viewports too (needs wo3u_wide_patch.py + rebuild).
if [[ -n ${WO3U_WIDE:-} ]]; then
    export WO3U_WIDE_VP=${WO3U_WIDE_VP:-$(( (WO3U_WIDE + 7) / 8 * 8 ))}
    grep -q wo3u-android-widevp "$repo/gpu/shadps4/video_core/renderer_vulkan/vk_rasterizer.cpp" ||
        echo "Catatan: viewport lebar belum ada (cd $repo; python3 $here/wo3u_wide_patch.py; bash $here/dmc_android_build.sh .)" >&2
fi
if [[ ( $WO3U_60FPS == 1 || -n ${WO3U_WIDE:-} ) && ${1:-} != --check ]]; then # wo3u-60fps
    if python3 - "$repo" "$out" "$here/wo3u_60fps.xml" "$WO3U_60FPS" "${WO3U_WIDE:-}" <<'PY'
import os, struct, sys
from pathlib import Path
repo, out, xml, fps60, wide = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4] == '1', sys.argv[5]
sys.path.insert(0, str(repo / 'scripts'))
import patches
elf = (out / 'eboot.elf').read_bytes()
image = patches.eboot_image(elf)
writes, names = [], []
if fps60:
    skipped = {}
    writes += patches.compile_patches(xml, ['60 FPS'], '01.02', patches.eboot_segments(elf), image=image, skipped=skipped)
    for name, why in skipped.items():
        print(f'Warriors Orochi 3 Ultimate patches: {name} skipped: {why}')
    names.append('60 FPS')
if wide:
    w = (int(wide) + 7) // 8 * 8
    sites = [0x76a747, 0x76a797, 0x67d75b, 0x67d803, 0x67d82e, 0x67d859, 0x4c51eb, 0x4c51f2, 0x4c5225, 0x4c522c,
             0x72897e]  # + the 2-player half-screen target (1920x540, 0x728995)
    ok = [a for a in sites if image[a:a + 4] == struct.pack('<I', 1920)]
    writes += [(a, struct.pack('<I', w)) for a in ok]
    # wo3u-wide2: float screen widths: the scene pass setup (0x739e46: 1920.0, 1080.0 into the pass) and the
    # constant viewport records (0, 0, 1920.0, 1080.0) of the cameras (0xc53e50, 0xc6d934...). WO3U_WIDE_F=0: not.
    # + the other passes' (1920.0, 1080.0) pairs (movabs, 15 sites) and the 2-player (1920.0, 540.0) halves (3)
    fsites = [0x739e4a, 0xc53e50, 0xc6d934, 0xc6d950, 0xc6d9a4, 0xc6daf4, 0xc6dbd0, 0xc6dbec, 0xc6dc08,
              0x5f309d, 0x5f6491, 0x647edb, 0x6480da, 0x66145b, 0x6f30dc, 0x798357, 0x798671, 0x7d6cbd,
              0x7d6dad, 0x842785, 0x8d92d1, 0x8d943d, 0x8d95fd, 0x8d9bcd, 0x8fb9ad, 0x90a941, 0x90ae92]
    # + the other run-time (1920.0, 1080.0) stores (render manager +0x135xx/+0x136xx, pass setups) and the
    # 2-player (1920.0, 540.0) records; rodata (1920.0, 1080.0) constants separately (WO3U_WIDE_RO=0: not).
    fsites += [0x5f47b0, 0x5f6419, 0x75ec20, 0x760058, 0x779052, 0x779179, 0x7982ea, 0x7985f5, 0x7c6652,
               0x7c66c7, 0x7d6769, 0x7d67ad, 0x7d6859, 0x7d689d, 0x7d6966, 0x7d69b6, 0x7d6f66, 0x823eac,
               0x82a991, 0x830938, 0x8388a3, 0x838c03, 0x839151, 0x83b353, 0x83d08e, 0x846111, 0x85db36,
               0x85f3eb, 0x8830b3, 0x8ab96e, 0x8abbb3, 0x8b9337, 0x8d7b88, 0x8d7cc9, 0x8d92b1, 0x8d9508,
               0x9ac4b3, 0xc6d8f4, 0xc6d910, 0xc6db10, 0xc6dc24]
    if os.environ.get('WO3U_WIDE_RO', '1') != '0':
        fsites += [0xdcd110, 0xdcf334, 0xdcf344, 0xdcf5a8]
    fok = [a for a in fsites if image[a:a + 4] == struct.pack('<f', 1920.0)] if os.environ.get('WO3U_WIDE_F', '1') != '0' else []
    writes += [(a, struct.pack('<f', float(w))) for a in fok]
    names.append(f'wide {w}x1080 ({len(ok)} of {len(sites)} sizes, {len(fok)} of {len(fsites)} float widths)')
patches.write_patches(out, writes)
print(f'Warriors Orochi 3 Ultimate patches: {", ".join(names)}; {len(writes)} writes -> {out / "patches.bin"}')
sys.exit(0 if writes else 1)
PY
    then
        args+=(--patches "$out/patches.bin")
    fi
fi
[[ ${1:-} == --check ]] && args+=(--check-imports)
cd "$out"
set +e
{
    echo "Warriors Orochi 3 Ultimate: scene ${GOW3_SCENE_RES:-1920x1080}, frame limit $GOW3_FPS_LIMIT, shadows off ${GOW3_DMC_NO_SHADOWS:-0} (${GOW3_SHADOW_SIZES:-}), record thread $GOW3_VK_RECORD_THREAD, draw pipe $GOW3_DRAW_PIPE, Ngs2 $GOW3_NGS2, toggles $(cat "$GOW3_TOGGLE_FILE")"
    "$probe" "${args[@]}"
} 2>&1 | tee "$out/run.log"
status=${PIPESTATUS[0]}
echo "Exit: $status (log: $out/run.log)"
exit "$status"
