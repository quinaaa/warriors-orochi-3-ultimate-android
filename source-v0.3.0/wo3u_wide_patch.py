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
W60_SRC_V2 = r"""/* wo3u-60fps-auto wo3u-60fps-auto2 (wo3u_wide_patch.py): the launcher's FPS limit 60 (WO3U_60FPS=1, run-bionic) runs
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
W60_SRC_V3 = r"""/* wo3u-60fps-auto wo3u-60fps-auto2 (wo3u_wide_patch.py): the launcher's FPS limit 60 (WO3U_60FPS=1, run-bionic) runs
 * the game at up to 60 FPS at its own speed: every flip sets the game's logic and frame intervals to the vblanks the
 * frame took (1 or 2). No eboot patch: the intervals the game sets are overwritten at each flip.
 * wo3u-60fps-fixed: by default the step is fixed at 1 vblank, as the PC patch (WO3U_60FPS_AUTO=1: adaptive). */
#include <time.h>
unsigned char *runtime_probe_image(void);

static int w60_state = -1; /* 0 off, 1 adaptive, 2 fixed at 1 vblank (WO3U_60FPS_AUTO=0) */
static int w60_on(void) {
    if (w60_state >= 0) return w60_state;
    const char *e = getenv("WO3U_60FPS"), *a = getenv("WO3U_60FPS_AUTO");
    w60_state = !(e && e[0] == '1') ? 0 : (a && a[0] == '1') ? 1 : 2;
    if (w60_state)
        fprintf(stderr, "wo3u: 60 FPS %s\n", w60_state == 1 ? "adaptive: the game's step follows the frame time (1-2 vblanks, WO3U_60FPS_AUTO=1)"
                                                           : "fixed at 1 vblank, as the PC patch (WO3U_60FPS_AUTO=1: adaptive)");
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
W60_SRC = r"""/* wo3u-60fps-auto wo3u-60fps-auto2 (wo3u_wide_patch.py): the launcher's FPS limit 60 (WO3U_60FPS=1, run-bionic) runs
 * the game at up to 60 FPS at its own speed: every flip sets the game's logic and frame intervals to the vblanks the
 * frame took (1 or 2). No eboot patch: the intervals the game sets are overwritten at each flip.
 * wo3u-60fps-fixed: by default the step is fixed at 1 vblank, as the PC patch (WO3U_60FPS_AUTO=1: adaptive).
 * wo3u-60fps-code: the game also copies its interval when an area loads (characters ran twice as fast after moving
 * on): with WO3U_60FPS=1 the two setters (0x99df00 SetLogicInterval, 0x99df30 SetFrameInterval) are made to store 1,
 * the bytes of the PC "60 FPS" patch, written before the game runs (both stay out of the recomp module). */
#include <sys/mman.h>
#include <unistd.h>
#include <time.h>
unsigned char *runtime_probe_image(void);

static void wo3u60_early(void) {
    static int done;
    if (done) return;
    done = 1;
    const char *e = getenv("WO3U_60FPS");
    unsigned char *img = runtime_probe_image();
    if (!(e && e[0] == '1') || !img) return;
    static const unsigned char o1[18] = {0x48, 0x8d, 0x05, 0x3d, 0xa2, 0x5d, 0x00, 0x89, 0x38, 0xb8, 0x3c, 0x00, 0x00, 0x00, 0x31, 0xd2, 0xf7, 0xf7};
    static const unsigned char n1[18] = {0x6a, 0x01, 0x5f, 0x48, 0x8d, 0x05, 0x3a, 0xa2, 0x5d, 0x00, 0x89, 0x38, 0xb8, 0x3c, 0x00, 0x00, 0x00, 0x90};
    static const unsigned char o2[20] = {0x89, 0xf9, 0x48, 0x8d, 0x05, 0x13, 0xa2, 0x5d, 0x00, 0x89, 0x08, 0xb8, 0x3c, 0x00, 0x00, 0x00, 0x31, 0xd2, 0xf7, 0xf1};
    static const unsigned char n2[20] = {0x6a, 0x01, 0x59, 0x48, 0x8d, 0x05, 0x12, 0xa2, 0x5d, 0x00, 0x89, 0x08, 0xb8, 0x3c, 0x00, 0x00, 0x00, 0x90, 0x90, 0x90};
    const struct { size_t at, len; const unsigned char *o, *n; } site[2] = {{0x99df00, 18, o1, n1}, {0x99df34, 20, o2, n2}};
    int fixed = 0;
    for (int i = 0; i < 2; ++i) {
        unsigned char *p = img + site[i].at;
        if (!memcmp(p, site[i].n, site[i].len)) { ++fixed; continue; } /* already (the desktop's patches.bin) */
        if (memcmp(p, site[i].o, site[i].len)) continue;                 /* another build: left alone */
        const uintptr_t page = (uintptr_t)sysconf(_SC_PAGESIZE), start = (uintptr_t)p & ~(page - 1);
        if (mprotect((void *)start, (uintptr_t)p + site[i].len - start, PROT_READ | PROT_WRITE | PROT_EXEC)) continue;
        memcpy(p, site[i].n, site[i].len);
        ++fixed;
    }
    fprintf(stderr, "wo3u: 60 FPS: the game's interval setters store 1 (%d of 2 sites)\n", fixed);
}
static int w60_state = -1; /* 0 off, 1 adaptive, 2 fixed at 1 vblank (WO3U_60FPS_AUTO=0) */
static int w60_on(void) {
    if (w60_state >= 0) return w60_state;
    const char *e = getenv("WO3U_60FPS"), *a = getenv("WO3U_60FPS_AUTO");
    w60_state = !(e && e[0] == '1') ? 0 : (a && a[0] == '1') ? 1 : 2;
    if (w60_state)
        fprintf(stderr, "wo3u: 60 FPS %s\n", w60_state == 1 ? "adaptive: the game's step follows the frame time (1-2 vblanks, WO3U_60FPS_AUTO=1)"
                                                           : "fixed at 1 vblank, as the PC patch (WO3U_60FPS_AUTO=1: adaptive)");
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
RES_OLD = 'uintptr_t runtime_wo3u_resolve(const char *name) {\n    if (!wo3u_this_game()) return 0;\n'
RES_NEW = RES_OLD + '    wo3u60_early(); /* wo3u-60fps-code: before the game runs */\n'
DECL_V1 = W60_SRC_V1 + DECL_OLD
DECL_V2 = W60_SRC_V2 + DECL_OLD
DECL_V3 = W60_SRC_V3 + DECL_OLD


def patch_60auto():
    if not (ROOT / 'src').is_dir():
        return
    if not DW8_C.exists():
        sys.exit('STOP: src/runtime_dw8.c not found (run dw8_android_patch.py first)')
    dw8 = DW8_C.read_text()
    if 'wo3u-60fps-code' in dw8:
        print('runtime_dw8.c (wo3u SubmitFlip): already patched')
        return
    if DECL_V3 in dw8 and dw8.count(RES_OLD) == 1:  # the fixed step without the setters: fast after moving on
        DW8_C.write_text(dw8.replace(DECL_V3, DECL_NEW).replace(RES_OLD, RES_NEW))
        print('runtime_dw8.c: 60 FPS also fixes the game\'s interval setters (wo3u-60fps-code)')
        return
    if DECL_V2 in dw8:  # the adaptive default: characters ran too fast on the phone
        DW8_C.write_text(dw8.replace(DECL_V2, DECL_NEW))
        print('runtime_dw8.c: 60 FPS fixed at 1 vblank by default (WO3U_60FPS_AUTO=1: adaptive)')
        return
    if DECL_V1 in dw8:  # the first version (on with the launcher's 60 FPS patch entry)
        DW8_C.write_text(dw8.replace(DECL_V1, DECL_NEW))
        print('runtime_dw8.c: 60 FPS adaptive now follows WO3U_60FPS (the FPS limit)')
        return
    if dw8.count(EXP_OLD) != 1 or dw8.count(DECL_OLD) != 1 or dw8.count(RES_OLD) != 1:
        sys.exit(f'STOP: runtime_dw8.c: wo3u_exports found {dw8.count(DECL_OLD)}x, flip rate entry {dw8.count(EXP_OLD)}x, resolver {dw8.count(RES_OLD)}x')
    DW8_C.write_text(dw8.replace(EXP_OLD, EXP_NEW).replace(DECL_OLD, DECL_NEW).replace(RES_OLD, RES_NEW))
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


# wo3u-widecam (2026-12-23): the light widescreen, the launcher's WIDESCREEN switch on Home (gow3.ini wo3u_widescreen,
# the app passes WO3U_WIDE_SCREEN=<w>x<h>, the surface's size, only on a screen wider than 16:9). The game keeps its
# 1920x1080 frame and the scene proxies (360p-720p), so the GPU draws no more pixels: only the cameras' aspect gets the
# screen's shape, and the app stretches the frame over the whole screen (display_stretch 1). The HUD is stretched too.
#   - the two game cameras (split screen has two) sit in the camera manager (*0x1168528, +0x80, 0x2b0 apart): aspect at
#     +0x14c (width / height of the camera record, 1920/1080 or 1920/540), "projection changed" at +0x161. The same
#     record sets the viewport (+0x230), so the record itself must stay. Written at every flip: a new scene sets 16:9.
#   - the constants 1.7778 (3.5556: split screen) of the other cameras, once, before the game runs.
# Data only: the code of these functions runs from the recomp module, a code patch would do nothing there.
CAM_SRC = r"""
/* wo3u-widecam (wo3u_wide_patch.py): the cameras' aspect follows a screen wider than 16:9 (WO3U_WIDE_SCREEN=WxH) */
static float wo3u_wide_k(void) {
    static float k = -1.0f;
    if (k >= 0.0f) return k;
    k = 0.0f;
    const char *e = getenv("WO3U_WIDE_SCREEN");
    unsigned w = 0, h = 0;
    if (e && sscanf(e, "%ux%u", &w, &h) == 2 && w && h) {
        const float r = ((float)w / (float)h) / (16.0f / 9.0f);
        if (r > 1.01f) k = r > 2.0f ? 2.0f : r;
        fprintf(stderr, "wo3u: widescreen: screen %ux%u, %s (x%.3f)\n", w, h,
                k > 0.0f ? "the cameras are widened, the frame is stretched over the screen" : "not wider than 16:9: off", r);
    }
    return k;
}
#define WO3U_ASPECT_1P 0x3fe38e39u /* 1920 / 1080 */
#define WO3U_ASPECT_2P 0x40638e39u /* 1920 / 540 */
/* wo3u-camzoom: WO3U_CAM_FOV=<percent of the game's viewing angle> (the launcher's CAMERA row): the camera's update
 * (0x8fba20, every frame) turns degrees into radians with its own constant, used nowhere else; a larger one shows more
 * around the player, as a camera further away. Read from memory by the recomp module too (chunk_063.c). */
static void wo3u_cam_early(unsigned char *img) {
    const char *e = getenv("WO3U_CAM_FOV");
    const int pct = e ? atoi(e) : 100;
    if (pct <= 100 || pct > 160) return;
    unsigned char *p = img + 0xdd45c4;
    uint32_t bits;
    float f;
    memcpy(&bits, p, 4);
    const uintptr_t page = (uintptr_t)sysconf(_SC_PAGESIZE), start = (uintptr_t)p & ~(page - 1);
    if (bits != 0x3c8efa35u /* pi / 180 */ ||
        mprotect((void *)start, (uintptr_t)p + 4 - start, PROT_READ | PROT_WRITE | PROT_EXEC)) {
        fprintf(stderr, "wo3u: camera: not changed (another build of the game)\n");
        return;
    }
    memcpy(&f, &bits, 4);
    f *= (float)pct / 100.0f;
    memcpy(p, &f, 4);
    fprintf(stderr, "wo3u: camera: viewing angle %d%% of the game's (WO3U_CAM_FOV)\n", pct);
}
static void wo3u_wide_early(unsigned char *img) {
    static int done;
    if (done || !img) return;
    done = 1;
    wo3u_cam_early(img);
    const float k = wo3u_wide_k();
    if (k <= 0.0f) return;
    static const uint32_t at[] = {0xdcd43c, 0xdcd44c, 0xdcd514, 0xdcd508};
    int fixed = 0;
    for (size_t i = 0; i < sizeof(at) / sizeof(*at); ++i) {
        unsigned char *p = img + at[i];
        uint32_t bits;
        float f;
        memcpy(&bits, p, 4);
        if (bits != WO3U_ASPECT_1P && bits != WO3U_ASPECT_2P) continue; /* another build: left alone */
        const uintptr_t page = (uintptr_t)sysconf(_SC_PAGESIZE), start = (uintptr_t)p & ~(page - 1);
        if (mprotect((void *)start, (uintptr_t)p + 4 - start, PROT_READ | PROT_WRITE | PROT_EXEC)) continue;
        memcpy(&f, &bits, 4);
        f *= k;
        memcpy(p, &f, 4);
        ++fixed;
    }
    fprintf(stderr, "wo3u: widescreen: %d of 4 camera constants\n", fixed);
}
static void wo3u_wide_flip(unsigned char *img) {
    const float k = wo3u_wide_k();
    if (k <= 0.0f || !img) return;
    uintptr_t mgr;
    memcpy(&mgr, img + 0x1168528, sizeof(mgr));
    if (mgr < 0x10000 || (mgr & 7)) return; /* not made yet */
    static unsigned writes, frames;
    for (int i = 0; i < 2; ++i) {
        unsigned char *cam = (unsigned char *)mgr + 0x80 + i * 0x2b0;
        uint32_t bits;
        float v[4], f; /* near, far, field of view, aspect */
        memcpy(&bits, cam + 0x14c, 4);
        if (bits != WO3U_ASPECT_1P && bits != WO3U_ASPECT_2P) continue; /* ours already, or not a screen camera */
        memcpy(v, cam + 0x140, sizeof(v));
        if (!(v[0] > 0.0f && v[1] > v[0] && v[2] > 0.0f && v[2] < 3.2f)) continue;
        f = v[3] * k;
        memcpy(cam + 0x14c, &f, 4);
        cam[0x161] = 1; /* the projection is built again */
        if (++writes <= 4) fprintf(stderr, "wo3u: widescreen: camera %d: aspect %.4f -> %.4f (near %g, far %g)\n", i, (double)v[3], (double)f, (double)v[0], (double)v[1]);
    }
    if (++frames % 1800 == 0 && writes > 4) { fprintf(stderr, "wo3u: widescreen: aspect set %u times in %u frames\n", writes, frames); }
}
"""
CAM_DECL_OLD = 'static ABI int32_t wo3u60_submit_flip(int32_t handle, int32_t index, uint32_t mode, int64_t arg) {\n'
CAM_FLIP_OLD = '    const int w60 = w60_on();\n    if (w60 == 2) w60_set(runtime_probe_image(), 1u);\n'
CAM_FLIP_NEW = '    wo3u_wide_flip(runtime_probe_image()); /* wo3u-widecam */\n' + CAM_FLIP_OLD
CAM_EARLY_OLD = '    wo3u60_early(); /* wo3u-60fps-code: before the game runs */\n'
CAM_EARLY_NEW = CAM_EARLY_OLD + '    wo3u_wide_early(runtime_probe_image()); /* wo3u-widecam */\n'


def patch_camera():
    if not DW8_C.exists():
        return
    text = DW8_C.read_text()
    if 'wo3u-widecam' in text:
        print('runtime_dw8.c (WO3U widescreen cameras): already patched')
        return
    for old, new, what in ((CAM_DECL_OLD, CAM_SRC + CAM_DECL_OLD, 'SubmitFlip'), (CAM_FLIP_OLD, CAM_FLIP_NEW, 'flip step'),
                           (CAM_EARLY_OLD, CAM_EARLY_NEW, 'resolver')):
        if text.count(old) != 1:
            sys.exit(f'STOP: runtime_dw8.c (WO3U widescreen cameras) {what}: found {text.count(old)}x')
        text = text.replace(old, new)
    DW8_C.write_text(text)
    print('runtime_dw8.c: widescreen: the cameras follow the screen\'s shape (WO3U_WIDE_SCREEN)')


def main():
    if not RAS.exists():
        sys.exit(f'STOP: run from dmc_android ({RAS} not found)')
    text = RAS.read_text()
    patch_run()
    patch_cap()
    patch_60auto()
    patch_camera()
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
