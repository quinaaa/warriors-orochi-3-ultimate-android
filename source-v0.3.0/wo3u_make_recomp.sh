#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Makes the personal recomp module of WARRIORS OROCHI 3 Ultimate (CUSA00661) from YOUR OWN dump, with B4S-Android's
# static recompiler (PotatoRecomp / DeZer04, GPL-2.0-or-later), as dw8_make_recomp.sh does for DW8:
#   1. boot image: PS4/wo3u_android_out/boot-linked.bin (wo3u_android_run.sh) copied as PS4/wo3u_recomp/boot-bb.bin
#   2. lift: B4S-Android/tools/recomp/lifter/lift.py -> PS4/wo3u_recomp_src (generated C)
#   3. compile: B4S-Android/tools/recomp/build_module.sh (Android NDK, arm64) -> PS4/wo3u_recomp/recomp.so
# wo3u_android_apk.sh then puts recomp.so into the personal APK (com.lxnis.wo3u.quina), for your own phones only.
#   bash wo3u_make_recomp.sh              everything (a lift already made is reused)
#   WO3U_RELIFT=1 bash wo3u_make_recomp.sh   lift again
# NEVER share or publish wo3u_recomp/, wo3u_recomp_src/, boot-linked.bin or eboot.elf: they are made from the game.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
ps4=$(cd -- "$here/../PS4" && pwd)
b4s=$here/B4S-Android
gameout=$ps4/wo3u_android_out
mod=$ps4/wo3u_recomp
src=$ps4/wo3u_recomp_src
[[ -f $b4s/tools/recomp/lifter/lift.py ]] || { echo "Tidak ada: $b4s/tools/recomp/lifter/lift.py" >&2; exit 1; }
for f in eboot.elf boot-linked.bin; do
    [[ -f $gameout/$f ]] || { echo "Tidak ada: $gameout/$f (jalankan dulu: bash wo3u_android_run.sh)" >&2; exit 1; }
done
if [[ -z ${NDK:-} ]]; then
    NDK=$(ls -d "$HOME"/Android/Sdk/ndk/* 2>/dev/null | tail -n 1)
    export NDK
fi
[[ -n $NDK && -d $NDK ]] || { echo "NDK tidak ditemukan (Android/Sdk/ndk)" >&2; exit 1; }
mkdir -p "$mod"

echo "== 1. Boot image (BBPROBE5)"
label=$(head -c 8 "$gameout/boot-linked.bin")
case $label in
    G3PROBE5|BBPROBE5) ;;
    *) echo "STOP: boot-linked.bin berlabel '$label', bukan G3PROBE5" >&2; exit 1 ;;
esac
if [[ ! -f $mod/boot-bb.bin || $gameout/boot-linked.bin -nt $mod/boot-bb.bin ]]; then
    { printf BBPROBE5; tail -c +9 "$gameout/boot-linked.bin"; } > "$mod/boot-bb.bin.tmp"
    mv -f "$mod/boot-bb.bin.tmp" "$mod/boot-bb.bin"
    WO3U_RELIFT=1
fi
echo "boot-bb.bin: $(du -h "$mod/boot-bb.bin" | cut -f1)"

echo "== 2. Lift eboot -> C ($src)"
# dw8-android-rcp: B4S's lifter escaped vrsqrtps/vrcpps (and the ss forms) to FEX: 1030 sites in DW8XL, about
# 90,000 escapes a second in battle. They are computed here as FEX computes them (exact 1/sqrt(x), 1/x).
# Added to B4S-Android's lifter (emit_vec.py) once; a lift made before is redone.
emitvec=$b4s/tools/recomp/lifter/emit_vec.py
if ! grep -q 'dw8-android-rcp' "$emitvec"; then
    cat >> "$emitvec" <<'PY'


# dw8-android-rcp (Quina, for Dynasty Warriors 8 XL): vrsqrt*/vrcp* are approximations on the Jaguar (12 bits);
# computed exactly here, as FEX does, instead of escaping to FEX at every one.
@handler('vrsqrtps', 'vrcpps')
def h_dw8_vrcpps(L, i):
    d, s = i.ops
    idx, n = vreg(d)
    e = 'b4s_fdiv32(1.0f, b4s_fsqrt32(t.f32[q]))' if 'rsqrt' in i.m else 'b4s_fdiv32(1.0f, t.f32[q])'
    L.emit(f'{{ B4SVec t = {vsrc(L, s, n * 4)}; B4SVec r = b4s_v_zero(); '
           f'for (int q = 0; q < {n}; q++) r.f32[q] = {e}; {L.xw(idx)} = r; }}')


@handler('vrsqrtss', 'vrcpss')
def h_dw8_vrcpss(L, i):
    d, a, b = i.ops
    xa = L.xr(vreg(a)[0])
    e = 'b4s_fdiv32(1.0f, b4s_fsqrt32(y))' if 'rsqrt' in i.m else 'b4s_fdiv32(1.0f, y)'
    L.emit(f'{{ float y = {fsrc(L, b, False)}; {L.xw(vreg(d)[0])} = b4s_ss({xa}, {e}); }}')
PY
    echo "Lifter: vrsqrtps/vrcpps native (dw8-android-rcp)"
    WO3U_RELIFT=1
fi
if [[ ${WO3U_RELIFT:-0} != 0 || ! -f $src/manifest.jsonl ]]; then
    rm -rf "${src:?}.new"
    python3 "$b4s/tools/recomp/lifter/lift.py" --eboot "$gameout/eboot.elf" --image "$mod/boot-bb.bin" \
        --funcs all --out "$src.new" --jobs "${JOBS:-8}" 2>&1 | tee "$mod/lift.log" | tail -n 5
    [[ -f $src.new/manifest.jsonl ]] || { echo "STOP: lift gagal (lihat $mod/lift.log)" >&2; exit 1; }
    rm -rf "${src:?}"
    mv "$src.new" "$src"
else
    echo "Lift lama dipakai ($(wc -l < "$src/manifest.jsonl") fungsi; WO3U_RELIFT=1 untuk lift ulang)"
fi

# wo3u-60fps: the functions holding a site of the launcher's patches (wo3u_60fps.xml: 0x99df00, 0x99df30) stay out
# of the module and run under FEX, so a patch the launcher turns on also takes effect when recompiled code calls them
# (as RE Origins' reo-android-patchfuncs).
# wo3u-wide: the Widescreen entry's functions only when the launcher carries it (WO3U_WIDE_ENTRY=1)
wide_xml=; [[ ${WO3U_WIDE_ENTRY:-0} != 1 ]] || wide_xml=$here/wo3u_wide.xml
patch_funcs=$(python3 -I - "$src/manifest.jsonl" "$here/wo3u_60fps.xml" $wide_xml <<'PY'
import bisect, json, re, sys
funcs = sorted((int(j['off'], 16), int(j['off'], 16) + int(j['size'])) for j in map(json.loads, open(sys.argv[1])))
starts = [f[0] for f in funcs]
sites = []
for m in re.finditer(r'<Line Type="(\w+)" Address="0x([0-9a-fA-F]+)" Value="(?:0x)?([0-9a-fA-F]+)"',
                     ''.join(open(f).read() for f in sys.argv[2:])):  # wo3u-wide: + wo3u_wide.xml
    addr, size = int(m.group(2), 16), max(1, len(m.group(3)) // 2)
    sites.extend(range(addr, addr + size))  # the manifest's offsets are the eboot's addresses (0x4000a0, ...)
sites.extend(range(0x41adde, 0x41adde + 8))  # wo3u-cheats: One Hit Kill hook (wo3u_cheats_patch.py, HP setter 0x41ac30)
hit = set()
for a in sites:
    i = bisect.bisect_right(starts, a) - 1
    if i >= 0 and a < funcs[i][1]:
        hit.add(funcs[i][0])
print(' '.join(hex(h) for h in sorted(hit)))
PY
)
echo "Fungsi yang diubah patch launcher (tetap FEX): ${patch_funcs:-tidak ada}"
[[ -n $patch_funcs ]] || { echo "STOP: fungsi patch 60 FPS tidak ditemukan di manifest" >&2; exit 1; }

echo "== 3. Compile modul (NDK $(basename "$NDK"), ${JOBS:-8} job; lama)"
[[ ! -f $mod/recomp.so ]] || cp -f "$mod/recomp.so" "$mod/recomp.so.lama"
env EXCLUDE="${EXCLUDE:-} $patch_funcs" JOBS="${JOBS:-8}" bash "$b4s/tools/recomp/build_module.sh" "$src" "$mod/recomp.so" \
    2>&1 | tee "$mod/build.log" | tail -n 5
[[ -f $mod/recomp.so && $(stat -c %s "$mod/recomp.so") -gt 1048576 ]] || { echo "STOP: recomp.so tidak jadi (lihat $mod/build.log)" >&2; exit 1; }
echo "Selesai: $mod/recomp.so ($(du -h "$mod/recomp.so" | cut -f1)), $(wc -l < "$src/manifest.jsonl") fungsi"
echo "Jangan dibagikan. Build APK: bash wo3u_android_apk.sh install"
