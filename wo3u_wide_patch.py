#!/usr/bin/env python3
# wo3u-android-widevp: Warriors Orochi 3 Ultimate ultrawide, GPU side (run from dmc_android).
#
# With WO3U_WIDE=W the game's screen buffers and render targets are W x 1080 (wo3u_android_run.sh patches the
# sizes), but many passes still get a 16:9 viewport of 1920 x 1080 (or 1920 x 540 in 2-player) from data the game
# computes at run time. With WO3U_WIDE_VP=W such a viewport starting at x 0 (and its scissor, 0..1920) is widened to
# W, so the scene fills the screen. WO3U_VP_LOG=1 lists the first 64 different viewports (size, offset, scissor).
import sys
from pathlib import Path

ROOT = Path.cwd()
RAS = ROOT / 'gpu/shadps4/video_core/renderer_vulkan/vk_rasterizer.cpp'
RUN = ROOT / 'tools/android/device/run-bionic.sh'
# Android: the launcher's "Widescreen 21:9 (2560x1080)" entry (wo3u_wide.xml) turns WO3U_WIDE_VP on, without the
# scene proxies of the lower resolutions (they assume the 1920x1080 frame).
RB_OLD = '    if [ "$render_res" != 1920x1080 ] && { [ "${GOW3_GAME_TITLE:-}" = CUSA00365 ] || [ "${WO3U_PROXY:-1}" != 0 ]; }; then'
RB_V1 = ('    if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ]; then # wo3u-android-widevp: the launcher\'s Widescreen entry\n'
         '        case ";$(sed -n "s/^patches_${GOW3_GAME_TITLE}_[0-9_]*=//p" "$GOW3_CONFIG" 2>/dev/null | tail -n 1);" in\n'
         '            *";Widescreen 21:9 (2560x1080);"*) export WO3U_WIDE_VP=${WO3U_WIDE_VP:-2560} WO3U_PROXY=0\n'
         '                echo "Warriors Orochi 3 Ultimate: widescreen 2560x1080 (viewports $WO3U_WIDE_VP, no scene proxies)" ;;\n'
         '        esac\n'
         '    fi\n')
# wo3u-android-widevp2: the surface is the game's 2560x1080 frame too (as Basara's widesize), so the app scales it to
# the phone's screen instead of showing it 1:1 in a 1920x1080 surface.
RB_NEW = ('    if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ]; then # wo3u-android-widevp wo3u-android-widevp2: the launcher\'s Widescreen entry\n'
          '        case ";$(sed -n "s/^patches_${GOW3_GAME_TITLE}_[0-9_]*=//p" "$GOW3_CONFIG" 2>/dev/null | tail -n 1);" in\n'
          '            *";Widescreen 21:9 (2560x1080);"*) export WO3U_WIDE_VP=${WO3U_WIDE_VP:-2560} WO3U_PROXY=0\n'
          '                export GOW3_SCREEN_W=2560 GOW3_SCREEN_H=1080 GOW3_WINDOW_SIZE=2560x1080 GOW3_OUTPUT_RES=2560x1080\n'
          '                unset DMC4_FIT_SIZE GOW3_SCENE_RES\n'
          '                echo "Warriors Orochi 3 Ultimate: widescreen 2560x1080 (viewports $WO3U_WIDE_VP, surface $GOW3_WINDOW_SIZE, no scene proxies)" ;;\n'
          '        esac\n'
          '    fi\n' + RB_OLD)
MARK = 'wo3u-android-widevp'

VP_OLD = '''        viewports.push_back(viewport);

        auto vp_scsr = scsr;
'''
VP_NEW = '''        // wo3u-android-widevp (wo3u_wide_patch.py): 16:9 screen viewports widened to WO3U_WIDE_VP.
        static const float wo3u_wide = [] {
            const char* v = std::getenv("WO3U_WIDE_VP");
            const float w = v ? float(std::atof(v)) : 0.0f;
            if (w > 1920.0f) std::printf("WO3U: viewports of 1920 widened to %.0f (WO3U_WIDE_VP)\\n", double(w));
            return w > 1920.0f ? w : 0.0f;
        }();
        static const bool wo3u_vp_log = [] { const char* v = std::getenv("WO3U_VP_LOG"); return v && v[0] == '1'; }();
        bool wo3u_widened = false;
        if (!regs.IsClipDisabled()) {
            const float vw = (vp_ctl.xscale_enable ? vp.xscale : 1.f) * 2.0f;
            const float vh = std::abs((vp_ctl.yscale_enable ? vp.yscale : 1.f) * 2.0f);
            const float vx = (vp_ctl.xoffset_enable ? vp.xoffset : 0.f) - vw * 0.5f;
            if (wo3u_vp_log) {
                static std::mutex m;
                static std::vector<std::array<float, 4>> seen;
                std::scoped_lock lk{m};
                const std::array<float, 4> key{vw, vh, vx, float(scsr.bottom_right_x)};
                if (seen.size() < 64 && std::find(seen.begin(), seen.end(), key) == seen.end()) {
                    seen.push_back(key);
                    std::printf("WO3U: viewport %gx%g at x %g, scissor x %d..%d (vport scissor %d..%d)\\n",
                                double(vw), double(vh), double(vx), int(scsr.top_left_x), int(scsr.bottom_right_x),
                                int(regs.viewport_scissors[i].top_left_x), int(regs.viewport_scissors[i].bottom_right_x));
                }
            }
            if (wo3u_wide > 0.0f && vw == 1920.0f && (vh == 1080.0f || vh == 540.0f) && std::abs(vx) < 0.5f) {
                const float k = wo3u_wide / 1920.0f;
                viewport.x = (viewport.x - draw_jitter[0]) * k + draw_jitter[0];
                viewport.width *= k;
                wo3u_widened = true;
            }
        }
        viewports.push_back(viewport);

        auto vp_scsr = scsr;
'''
SC_OLD = '''        if (target_scale[0] != 1.0f || target_scale[1] != 1.0f) {
            const auto scale = [](s32 v, float f) { return s32(std::lround(float(v) * f)); };
            const s32 x0 = scale(vp_scsr.top_left_x, target_scale[0]);'''
SC_NEW = '''        if (wo3u_widened) { // wo3u-android-widevp: its 0..1920 scissor too (whichever registers limit it)
            if (vp_scsr.top_left_x == 0 && vp_scsr.bottom_right_x == 1920) vp_scsr.bottom_right_x = s16(wo3u_wide);
        }
        if (target_scale[0] != 1.0f || target_scale[1] != 1.0f) {
            const auto scale = [](s32 v, float f) { return s32(std::lround(float(v) * f)); };
            const s32 x0 = scale(vp_scsr.top_left_x, target_scale[0]);'''


# wo3u-60fps-cap: the "60 FPS" entry runs the game's logic once per frame, so with the launcher's frame cap left at
# 30 the game ran at half speed (slow motion). With the entry on, the cap is 60 (DW8_FPS in dw8.env still wins).
CAP_OLD = '    export GOW3_FPS_LIMIT=${DW8_FPS:-$dw8_fps}\n'
CAP_V1 = (CAP_OLD +
           '    if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ] && [ -z "${DW8_FPS:-}" ]; then # wo3u-60fps-cap: the 60 FPS entry needs cap 60\n'
           '        case ";$(sed -n "s/^patches_${GOW3_GAME_TITLE}_[0-9_]*=//p" "$GOW3_CONFIG" 2>/dev/null | tail -n 1);" in\n'
           '            *";60 FPS;"*) export GOW3_FPS_LIMIT=60 ;;\n'
           '        esac\n'
           '    fi\n')
# wo3u-fps2 (2026-12-19): no "60 FPS" patch entry any more: the launcher's FPS limit decides (60: WO3U_60FPS=1, the
# runtime's adaptive 60; anything else: the game's own 30). And the 240x135 pass with pixel shader c17176bec8dd44b6
# is left out (15.8 ms of a 26 ms GPU frame on an Adreno phone at 360p; already off on the Mali phone).
CAP_NEW = (CAP_OLD +
           '    if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ]; then # wo3u-fps2: FPS limit 60 = the adaptive 60 (WO3U_60FPS)\n'
           '        if [ "$GOW3_FPS_LIMIT" = 60 ]; then export WO3U_60FPS=${WO3U_60FPS:-1}; else export WO3U_60FPS=${WO3U_60FPS:-0} GOW3_FPS_LIMIT=30; fi\n'
           '        export GOW3_SKIP_SHADERS=${GOW3_SKIP_SHADERS:-c17176bec8dd44b6}\n'
           '        echo "Warriors Orochi 3 Ultimate: FPS $GOW3_FPS_LIMIT (60 FPS adaptive: $WO3U_60FPS), skipped shaders $GOW3_SKIP_SHADERS"\n'
           '    fi\n')


def patch_cap():
    if not RUN.exists():
        return
    run = RUN.read_text()
    if 'wo3u-fps2' in run:
        print('run-bionic.sh (WO3U FPS limit): already patched')
        return
    if CAP_V1 in run:  # the first version: the cap followed the patch entry
        run = run.replace(CAP_V1, CAP_OLD)
    if run.count(CAP_OLD) != 1:
        sys.exit(f'STOP: run-bionic.sh: the DW8 frame cap line found {run.count(CAP_OLD)}x')
    RUN.write_text(run.replace(CAP_OLD, CAP_NEW))
    print('run-bionic.sh: WO3U FPS limit 60 = adaptive 60 FPS (WO3U_60FPS), shader c17176bec8dd44b6 skipped')


# wo3u-60fps-auto: the "60 FPS" entry makes KTGL step its logic one vblank per frame, so a phone that cannot hold 60
# ran the game slowed down (at 40 FPS: 2/3 speed). With the entry on, each flip (sceVideoOutSubmitFlip) sets the
# game's logic and frame intervals (eboot 01.02 0xf78144.., 0xf78150.., written by 0x99df00 / 0x99df30) to the
# vblanks the last frame really took (1 or 2, from an accumulator of the real time), so the game keeps its speed at
# any frame rate between 30 and 60. WO3U_60FPS_AUTO=0: the fixed interval of 1, as before.
# (in runtime_dw8.c itself, next to wo3u_exports: a new src/ file would need CMake to configure again)
W60_SRC_V1 = r"""/* wo3u-60fps-auto (wo3u_wide_patch.py): with the launcher's "60 FPS" entry the game keeps its speed below 60 FPS:
 * every flip sets the game's logic and frame intervals to the vblanks the frame took. */
#include <time.h>
unsigned char *runtime_probe_image(void);

static int w60_state = -1;
static int w60_on(void) {
    if (w60_state >= 0) return w60_state;
    /* the 60 FPS entry's bytes at SetLogicInterval (push 1; pop rdi; lea rax, ...) */
    static const unsigned char sig[] = {0x6a, 0x01, 0x5f, 0x48, 0x8d, 0x05};
    const char *e = getenv("WO3U_60FPS_AUTO");
    unsigned char *img = runtime_probe_image();
    w60_state = img && !(e && e[0] == '0') && !memcmp(img + 0x99df00, sig, sizeof sig);
    if (img && !memcmp(img + 0x99df00, sig, sizeof sig))
        fprintf(stderr, "wo3u: 60 FPS %s\n", w60_state ? "adaptive: the game's step follows the frame time (1-2 vblanks; WO3U_60FPS_AUTO=0: fixed)"
                                                       : "fixed at 1 vblank (WO3U_60FPS_AUTO=0)");
    return w60_state;
}
static void w60_set(unsigned char *img, uint32_t n) {
    const uint32_t r = 60u / n;
    const float f = (float)r;
    memcpy(img + 0xf78144, &n, 4); memcpy(img + 0xf78148, &r, 4); memcpy(img + 0xf7814c, &f, 4); /* logic */
    memcpy(img + 0xf78150, &n, 4); memcpy(img + 0xf78154, &r, 4); memcpy(img + 0xf78158, &f, 4); /* frame */
}
static ABI int32_t wo3u60_submit_flip(int32_t handle, int32_t index, uint32_t mode, int64_t arg) {
    typedef int32_t (ABI *Fn)(int32_t, int32_t, uint32_t, int64_t);
    static Fn base;
    if (!base) base = (Fn)gow3gpu_resolve("U46NwOiJpys#libSceVideoOut");
    if (w60_on()) {
        static double last, acc;
        static unsigned frames, twos;
        static double since;
        struct timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        const double now = ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
        if (last > 0.0) {
            double dt = now - last;
            if (dt > 100.0) dt = 100.0; /* loading, a hitch: not caught up */
            acc += dt / (1000.0 / 60.0);
            uint32_t n = acc >= 1.5 ? 2u : 1u;
            acc -= n;
            if (acc < -1.0) acc = -1.0;
            if (acc > 2.0) acc = 2.0;
            w60_set(runtime_probe_image(), n);
            ++frames; twos += n == 2;
            if (since == 0.0) since = now;
            if (now - since >= 10000.0) {
                fprintf(stderr, "wo3u: 60 FPS adaptive: %.1f FPS, %u%% of frames stepped 2 vblanks\n",
                        frames * 1000.0 / (now - since), frames ? twos * 100u / frames : 0u);
                frames = twos = 0; since = now;
            }
        }
        last = now;
    }
    return base ? base(handle, index, mode, arg) : 0;
}
"""
W60_SRC = r"""/* wo3u-60fps-auto wo3u-60fps-auto2 (wo3u_wide_patch.py): the launcher's FPS limit 60 (WO3U_60FPS=1, run-bionic) runs
 * the game at up to 60 FPS at its own speed: every flip sets the game's logic and frame intervals to the vblanks the
 * frame took (1 or 2). No eboot patch: the intervals the game sets are overwritten at each flip. */
#include <time.h>
unsigned char *runtime_probe_image(void);

static int w60_state = -1; /* 0 off, 1 adaptive, 2 fixed at 1 vblank (WO3U_60FPS_AUTO=0) */
static int w60_on(void) {
    if (w60_state >= 0) return w60_state;
    const char *e = getenv("WO3U_60FPS"), *a = getenv("WO3U_60FPS_AUTO");
    w60_state = !(e && e[0] == '1') ? 0 : (a && a[0] == '0') ? 2 : 1;
    if (w60_state)
        fprintf(stderr, "wo3u: 60 FPS %s\n", w60_state == 1 ? "adaptive: the game's step follows the frame time (1-2 vblanks; WO3U_60FPS_AUTO=0: fixed)"
                                                           : "fixed at 1 vblank (WO3U_60FPS_AUTO=0)");
    return w60_state;
}
static void w60_set(unsigned char *img, uint32_t n) {
    const uint32_t r = 60u / n;
    const float f = (float)r;
    memcpy(img + 0xf78144, &n, 4); memcpy(img + 0xf78148, &r, 4); memcpy(img + 0xf7814c, &f, 4); /* logic */
    memcpy(img + 0xf78150, &n, 4); memcpy(img + 0xf78154, &r, 4); memcpy(img + 0xf78158, &f, 4); /* frame */
}
static ABI int32_t wo3u60_submit_flip(int32_t handle, int32_t index, uint32_t mode, int64_t arg) {
    typedef int32_t (ABI *Fn)(int32_t, int32_t, uint32_t, int64_t);
    static Fn base;
    if (!base) base = (Fn)gow3gpu_resolve("U46NwOiJpys#libSceVideoOut");
    const int w60 = w60_on();
    if (w60 == 2) w60_set(runtime_probe_image(), 1u);
    if (w60 == 1) {
        static double last, acc;
        static unsigned frames, twos;
        static double since;
        struct timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        const double now = ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
        if (last > 0.0) {
            double dt = now - last;
            if (dt > 100.0) dt = 100.0; /* loading, a hitch: not caught up */
            acc += dt / (1000.0 / 60.0);
            uint32_t n = acc >= 1.5 ? 2u : 1u;
            acc -= n;
            if (acc < -1.0) acc = -1.0;
            if (acc > 2.0) acc = 2.0;
            w60_set(runtime_probe_image(), n);
            ++frames; twos += n == 2;
            if (since == 0.0) since = now;
            if (now - since >= 10000.0) {
                fprintf(stderr, "wo3u: 60 FPS adaptive: %.1f FPS, %u%% of frames stepped 2 vblanks\n",
                        frames * 1000.0 / (now - since), frames ? twos * 100u / frames : 0u);
                frames = twos = 0; since = now;
            }
        }
        last = now;
    }
    return base ? base(handle, index, mode, arg) : 0;
}
"""
DW8_C = ROOT / 'src/runtime_dw8.c'
EXP_OLD = '    {"CBiu4mCE1DA#libSceVideoOut", (void *)wo3u_set_flip_rate}, /* sceVideoOutSetFlipRate (wo3u-60fps) */\n'
EXP_NEW = (EXP_OLD + '    {"U46NwOiJpys#libSceVideoOut", (void *)wo3u60_submit_flip}, /* sceVideoOutSubmitFlip (wo3u-60fps-auto) */\n')
DECL_OLD = 'static const struct { const char *nid; void *fn; } wo3u_exports[] = {\n'
DECL_NEW = W60_SRC + DECL_OLD
DECL_V1 = W60_SRC_V1 + DECL_OLD


def patch_60auto():
    if not (ROOT / 'src').is_dir():
        return
    if not DW8_C.exists():
        sys.exit('STOP: src/runtime_dw8.c not found (run dw8_android_patch.py first)')
    dw8 = DW8_C.read_text()
    if 'wo3u-60fps-auto2' in dw8:
        print('runtime_dw8.c (wo3u SubmitFlip): already patched')
        return
    if DECL_V1 in dw8:  # the first version (on with the launcher's 60 FPS patch entry)
        DW8_C.write_text(dw8.replace(DECL_V1, DECL_NEW))
        print('runtime_dw8.c: 60 FPS adaptive now follows WO3U_60FPS (the FPS limit)')
        return
    if dw8.count(EXP_OLD) != 1 or dw8.count(DECL_OLD) != 1:
        sys.exit(f'STOP: runtime_dw8.c: wo3u_exports found {dw8.count(DECL_OLD)}x, flip rate entry {dw8.count(EXP_OLD)}x')
    DW8_C.write_text(dw8.replace(EXP_OLD, EXP_NEW).replace(DECL_OLD, DECL_NEW))
    print('runtime_dw8.c: sceVideoOutSubmitFlip -> wo3u60_submit_flip (60 FPS adaptive, WO3U_60FPS_AUTO)')


def patch_run():
    if not RUN.exists():
        return
    run = RUN.read_text()
    if 'wo3u-android-widevp2' in run:
        print('run-bionic.sh (WO3U widescreen): already patched')
        return
    if RB_V1 + RB_OLD in run:  # the first version: the surface stayed 1920x1080
        run = run.replace(RB_V1 + RB_OLD, RB_OLD)
    if run.count(RB_OLD) != 1:
        sys.exit(f'STOP: run-bionic.sh: the resolution block found {run.count(RB_OLD)}x')
    RUN.write_text(run.replace(RB_OLD, RB_NEW))
    print('run-bionic.sh: the launcher\'s Widescreen 21:9 entry sets WO3U_WIDE_VP=2560')


def main():
    if not RAS.exists():
        sys.exit(f'STOP: run from dmc_android ({RAS} not found)')
    text = RAS.read_text()
    patch_run()
    patch_cap()
    patch_60auto()
    if MARK in text:
        print('vk_rasterizer.cpp (WO3U_WIDE_VP): already patched')
        return
    for old, what in ((VP_OLD, 'viewport'), (SC_OLD, 'scissor')):
        if text.count(old) != 1:
            sys.exit(f'STOP: vk_rasterizer.cpp {what}: found {text.count(old)}x')
    text = text.replace(VP_OLD, VP_NEW).replace(SC_OLD, SC_NEW)
    if '#include <array>' not in text:
        text = text.replace('#include <mutex> // wo3u-android-skipcs', '#include <mutex> // wo3u-android-skipcs\n#include <array> // wo3u-android-widevp', 1)
    RAS.write_text(text)
    print('vk_rasterizer.cpp: WO3U_WIDE_VP (16:9 viewports widened), WO3U_VP_LOG')


if __name__ == '__main__':
    main()
