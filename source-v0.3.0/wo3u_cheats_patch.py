#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""wo3u-cheats (2026-12-20): One Hit Kill for WARRIORS OROCHI 3 Ultimate (CUSA00661 v01.02), single player, offline.

Found on the desktop build with gdb (wo3u_ko.gdb, wo3u_hp.gdb) from the user's own dump; no outside cheat table:
  - eboot 0x41ac30 changes a unit's HP: unit+0x18c HP (float), +0x188 max HP, +0x60 unit id, +0x138 flags (bits 0-1:
    a player's unit); 0x41adde "vaddss xmm0, xmm2, xmm0" is HP + change (xmm2), clamped to 0..max right after;
  - the unit table (pointer at 0xfb1848, entries of 0x1c bytes from +0xa7160, rbx at the hook): +4 the army (0 the
    player's army, 1 the enemy in the tested battle);
  - the players (pointer at 0x1030328): +0x5b8 player 1's unit id.
The hook jumps to a cave in the zero tail of the code segment (0xf4d700) that reads its flag byte (0x1186f00, after the
data segment's end on its last page): with the flag on, a unit that loses HP, is not a player's unit and is not in
player 1's army gets HP 0 (the game's own "cannot die yet" rule after it still keeps story units at 1 HP); otherwise the
game's own instruction runs. Allies and the player are never touched; enemies hit by allies also fall at once.
WO3U_CHEATS (run-bionic.sh: on unless dmc.ini wo3u_cheats=0) installs it at every start; the bytes are checked first.
The flag comes from WO3U_CHEATS ("onehit=1") and WO3U_CHEATS_FILE (gow3data/cheats.state, read again every 300 ms, so
the launcher's Cheat tab and the in-game menu change it live; cheats.state.on tells them the cheats are in). The function
0x41ac30 is left out of the recomp module (wo3u_make_recomp.sh), so it always runs the code written here.
Run in dmc_android after dw8_android_patch.py:  python3 wo3u_cheats_patch.py
Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android), GPL-2.0-or-later.

wo3u-cheats3 (2026-12-23), also read out of the user's own dump:
  - Infinite Health: a second cave (0xf4d780) in front of the first; a player's unit loses no HP. The flip below also
    fills it up.
  - Infinite Musou: unit+0x198 musou, +0x194 its maximum (0x41b070 and 0x41af20 change it the same way as HP).
  - Team Gauge: player+0x195c, 100 for each of the team's characters that can fight (0x6ec2a0 fills it over time).
The last two are plain data written at every flip (runtime_dw8.c), so the recomp module needs no change. The player's
unit is the game's own lookup (0x41a890): the unit manager *(0x101f7d0) or *(0x101f7d8), its +0x10, then +0x1050 for
player 1 and 0xf50 more for player 2; it is used only when its +0x60 is the unit id in the player's record.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
MARK = 'wo3u-cheats'
FN_OLD = 'static void apply_patches(const char *path, Segment *segments, uint64_t ns, const Reloc *relocs, uint64_t nr) {\n'
FN_NEW = r"""/* wo3u-cheats: One Hit Kill for WARRIORS OROCHI 3 Ultimate (CUSA00661 v01.02), wo3u_cheats_patch.py. */
static const unsigned char wo3u_ohk_cave[111] = {0x80,0x3d,0xf9,0x97,0x23,0x00,0x00,0x74,0x59,0x48,0x85,0xdb,0x74,0x54,0xc5,0xf9,0x7e,0xd0,0xa9,0xff,0xff,0xff,0x7f,0x74,0x49,0x85,0xc0,0x79,0x45,0x41,0xf6,0x87,0x38,0x01,0x00,0x00,0x03,0x75,0x3b,0x48,0x8b,0x0d,0xfa,0x2b,0x0e,0x00,0x48,0x85,0xc9,0x74,0x2f,0x8b,0x89,0xb8,0x05,0x00,0x00,0x81,0xf9,0xb3,0x00,0x00,0x00,0x77,0x21,0x6b,0xc9,0x1c,0x48,0x8b,0x05,0xfd,0x40,0x06,0x00,0x48,0x85,0xc0,0x74,0x12,0x8b,0x84,0x08,0x64,0x71,0x0a,0x00,0x3b,0x43,0x04,0x74,0x06,0xc5,0xf8,0x57,0xc0,0xeb,0x04,0xc5,0xea,0x58,0xc0,0xc5,0xe8,0x57,0xd2,0xe9,0x77,0xd6,0x4c,0xff};
/* wo3u-cheats3: before it, at 0xf4d780: with flag byte 1 on, a player's unit (+0x138 bits 0-1) that would lose HP loses 0. */
static const unsigned char wo3u_hp_cave[48] = {0x80,0x3d,0x7a,0x97,0x23,0x00,0x00,0x0f,0x84,0x73,0xff,0xff,0xff,0x41,0xf6,0x87,0x38,0x01,0x00,0x00,0x03,0x0f,0x84,0x65,0xff,0xff,0xff,0xc5,0xf9,0x7e,0xd0,0x85,0xc0,0x0f,0x89,0x59,0xff,0xff,0xff,0xc5,0xe8,0x57,0xd2,0xe9,0x50,0xff,0xff,0xff};
static const unsigned char wo3u_ohk_hook[8] = {0xe9,0x9d,0x29,0xb3,0x00,0x90,0x90,0x90};
static const unsigned char wo3u_ohk_was[8] = {0xc5,0xea,0x58,0xc0,0xc5,0xe8,0x57,0xd2};
static char wo3u_cheat_path[512];
static uint64_t wo3u_cheat_flags;
static void wo3u_cheat_apply(const char *spec) {
    /* flag bytes from 0x1186f00: One Hit Kill, Infinite Health, Infinite Musou, Team Gauge (the last three are also read
     * by runtime_dw8.c at every flip) */
    static const char *const names[4] = {"onehit", "health", "musou", "team"};
    static int last[4] = {-1, -1, -1, -1};
    for (int k = 0; k < 4; ++k) {
        const size_t len = strlen(names[k]);
        const char *p = spec;
        int v = 0;
        while ((p = strstr(p, names[k])) != NULL) {
            const char *q = p + len;
            if ((p == spec || strchr(",; \n\r\t", p[-1])) && *q == '=') { v = atoi(q + 1); break; }
            p = q;
        }
        v = v == 1;
        if (v == last[k]) continue;
        image[wo3u_cheat_flags + (uint64_t)k] = (unsigned char)v;
        printf("Warriors Orochi 3 Ultimate: cheat %s %s\n", names[k], v ? "on" : "off");
        last[k] = v;
    }
    fflush(stdout);
}
#ifndef _WIN32
static void *wo3u_cheat_watch(void *unused) {
    (void)unused;
    char buf[256], seen[256] = "";
    for (;;) {
        FILE *in = fopen(wo3u_cheat_path, "r");
        size_t n = 0;
        if (in) { n = fread(buf, 1, sizeof buf - 1, in); fclose(in); }
        buf[n] = 0;
        if (strcmp(buf, seen)) { wo3u_cheat_apply(buf); strcpy(seen, buf); }
        usleep(300 * 1000);
    }
    return NULL;
}
#endif
static void wo3u_cheats_install(Segment *segments, uint64_t ns) {
    const char *t = getenv("GOW3_GAME_TITLE"), *on = getenv("WO3U_CHEATS");
    if (!on || !on[0] || !strcmp(on, "0") || (t && *t && strcmp(t, "CUSA00661"))) return;
    const uint64_t hook = 0x41adde, cave = 0xf4d700, text_end = 0xf4d6c0, next_seg = 0xf50000;
    const uint64_t flags = 0x1186f00, data_last = 0x118624f;
    if (!mapped(segments, ns, text_end - 1, 1) || !mapped(segments, ns, next_seg, 1) ||
        !mapped(segments, ns, hook, sizeof wo3u_ohk_was) || memcmp(image + hook, wo3u_ohk_was, sizeof wo3u_ohk_was)) {
        printf("Warriors Orochi 3 Ultimate: cheats not installed: not the 01.02 eboot\n");
        return;
    }
    for (uint64_t i = 0; i < sizeof wo3u_ohk_cave; ++i)
        if (image[cave + i]) { printf("Warriors Orochi 3 Ultimate: cheats not installed: the cave is in use\n"); return; }
    for (uint64_t i = 0; i < sizeof wo3u_hp_cave; ++i)
        if (image[cave + 0x80 + i]) { printf("Warriors Orochi 3 Ultimate: cheats not installed: the second cave is in use\n"); return; }
    if (!mapped(segments, ns, data_last, 1) || ((flags + 8 - 1) & ~0xfffull) != (data_last & ~0xfffull)) {
        printf("Warriors Orochi 3 Ultimate: cheats not installed: the flags' page is not the data segment's last\n");
        return;
    }
    for (uint32_t i = 0; i < 8; ++i)
        if (image[flags + i]) { printf("Warriors Orochi 3 Ultimate: cheats not installed: the flags' place is in use\n"); return; }
    memcpy(image + cave, wo3u_ohk_cave, sizeof wo3u_ohk_cave);
    memcpy(image + cave + 0x80, wo3u_hp_cave, sizeof wo3u_hp_cave);
    memcpy(image + hook, wo3u_ohk_hook, sizeof wo3u_ohk_hook);
    wo3u_cheat_flags = flags;
    printf("Warriors Orochi 3 Ultimate: cheats installed (One Hit Kill, Infinite Health, Infinite Musou, Team Gauge)\n");
    wo3u_cheat_apply(on);
#ifndef _WIN32
    const char *file = getenv("WO3U_CHEATS_FILE");
    if (file && *file && strlen(file) + 4 < sizeof wo3u_cheat_path) {
        char marker[sizeof wo3u_cheat_path];
        snprintf(marker, sizeof marker, "%s.on", file); /* the in-game menu: the cheats are in this run */
        FILE *m = fopen(marker, "w");
        if (m) fclose(m);
        strcpy(wo3u_cheat_path, file);
        pthread_t th;
        if (!pthread_create(&th, NULL, wo3u_cheat_watch, NULL)) pthread_detach(th);
    }
#endif
}
""" + FN_OLD
CALL_OLD = '    bsr_cheats_install(segments, ns); /* bsr-android-cheats */\n'
CALL_NEW = CALL_OLD + '    wo3u_cheats_install(segments, ns); /* wo3u-cheats */\n'
RB_OLD = ('if [ "${GOW3_GAME_TITLE:-}" = CUSA00365 ] || [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ]; then '
          '# dw8-android-perf: Basara / DMC4 SE / RE Origins settings; wo3u-android\n')
RB_NEW = ('rm -f "$data_root/cheats.state.on" # wo3u-cheats: probe.c writes it when the cheats are in\n'
          'if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ] && [ "$(setting wo3u_cheats)" != 0 ] && [ -z "${WO3U_CHEATS:-}" ]; then # wo3u-cheats\n'
          '    export WO3U_CHEATS=1 WO3U_CHEATS_FILE="$data_root/cheats.state"\n'
          '    echo "Warriors Orochi 3 Ultimate: cheats on ($(tr \'\\n\' \' \' < "$WO3U_CHEATS_FILE" 2>/dev/null))"\n'
          'fi\n' + RB_OLD)


# wo3u-cheats2: the first form (one start-time switch, dmc.ini wo3u_onehit) is taken out before this one goes in.
OLD_RB = ('if [ "${GOW3_GAME_TITLE:-}" = CUSA00661 ] && [ -z "${WO3U_CHEATS:-}" ] && [ "$(setting wo3u_onehit)" = 1 ]; then # wo3u-cheats\n'
          '    export WO3U_CHEATS=onehit=1\n'
          'fi\n'
          'if [ -n "${WO3U_CHEATS:-}" ]; then echo "Warriors Orochi 3 Ultimate: cheats $WO3U_CHEATS"; fi # wo3u-cheats\n')
OLD_CALL = '    wo3u_cheats_install(segments, ns); /* wo3u-cheats */\n'


def strip_first(text):
    if 'wo3u_cheat_watch' in text or 'WO3U_CHEATS_FILE' in text or 'wo3u-cheats' not in text:
        return text
    s = text.find('/* wo3u-cheats: One Hit Kill')
    if s >= 0:
        e = text.index(FN_OLD, s)
        text = text[:s] + text[e:]
        text = text.replace(OLD_CALL, '', 1)
    text = text.replace(OLD_RB, '', 1)
    if 'wo3u-cheats' in text:
        sys.exit('STOP: an earlier wo3u-cheats is in another form; remove it by hand')
    return text


RT_SRC = r"""/* wo3u-cheats3: Infinite Health (fills up), Infinite Musou and Team Gauge at every flip, wo3u_cheats_patch.py. */
static void wo3u_cheat_flip(unsigned char *img) {
    static unsigned said;
    if (!img) return;
    const unsigned char *on = img + 0x1186f00; /* set by probe.c, 0 when the cheats are not in */
    if (!on[1] && !on[2] && !on[3]) return;
    unsigned char *players = *(unsigned char **)(img + 0x1030328), *mgr = *(unsigned char **)(img + 0x101f7d0);
    if (!mgr) mgr = *(unsigned char **)(img + 0x101f7d8);
    if (!players || !mgr) return;
    unsigned char *units = *(unsigned char **)(mgr + 0x10);
    if (!units) return;
    uint32_t count;
    memcpy(&count, players + 0x32d0, 4);
    if (count > 2) return;
    for (uint32_t i = 0; i < count; ++i) {
        unsigned char *pl = players + i * 0x1968u, *u = units + 0x1050 + i * 0xf50u;
        uint32_t want, id;
        float hp[2], mu[2]; /* maximum, now */
        memcpy(&want, pl + 0x5b8, 4);
        memcpy(&id, u + 0x60, 4);
        if (want != id || id > 0xb3u || !(u[0x138] & 3)) continue; /* not in a battle */
        memcpy(hp, u + 0x188, 8);
        memcpy(mu, u + 0x194, 8);
        if (!(hp[0] >= 1.0f && hp[0] <= 200000.0f && hp[1] >= 1.0f && hp[1] <= hp[0])) continue; /* down, or not set up yet */
        if (on[1] && hp[1] < hp[0]) memcpy(u + 0x18c, &hp[0], 4);
        if (on[2] && mu[0] >= 1.0f && mu[0] <= 200000.0f && mu[1] >= 0.0f && mu[1] < mu[0]) memcpy(u + 0x198, &mu[0], 4);
        if (on[3]) {
            float full = 0.0f, now;
            for (int c = 0; c < 3; ++c) {
                float chp;
                memcpy(&chp, pl + 0x19c + c * 0xf0, 4);
                if (chp >= 1.0f && chp <= 200000.0f) full += 100.0f;
            }
            memcpy(&now, pl + 0x195c, 4);
            if (now >= 0.0f && now < full) memcpy(pl + 0x195c, &full, 4);
        }
        if (!(said & (1u << i))) {
            said |= 1u << i;
            fprintf(stderr, "wo3u: cheats: player %u: unit %u, HP %g of %g, musou %g of %g\n", i + 1, id, (double)hp[1], (double)hp[0], (double)mu[1], (double)mu[0]);
        }
    }
}
"""
RT_DECL = 'static ABI int32_t wo3u60_submit_flip(int32_t handle, int32_t index, uint32_t mode, int64_t arg) {\n'
RT_CALL = '    wo3u_wide_flip(runtime_probe_image()); /* wo3u-widecam */\n'


def patch_runtime(path):
    text = path.read_text()  # written anew by dw8_android_patch.py at every build
    if 'wo3u_cheat_flip' in text:
        print('src/runtime_dw8.c (WO3U cheats): already patched')
        return
    for old in (RT_DECL, RT_CALL):
        if text.count(old) != 1:
            sys.exit(f'STOP: src/runtime_dw8.c (WO3U cheats): anchor found {text.count(old)}x (expected 1)')
    text = text.replace(RT_CALL, RT_CALL + '    wo3u_cheat_flip(runtime_probe_image()); /* wo3u-cheats3 */\n')
    path.write_text(text.replace(RT_DECL, RT_SRC + RT_DECL))
    print('src/runtime_dw8.c: patched (WO3U Infinite Health, Infinite Musou, Team Gauge)')


def strip_second(text):
    """probe.c with the cheats as of 2026-12-20 (One Hit Kill alone): the block is replaced by today's."""
    if 'wo3u_cheat_watch' not in text or 'wo3u_hp_cave' in text:
        return text
    s = text.index('/* wo3u-cheats: One Hit Kill')
    e = text.index(FN_OLD, s)
    return (text[:s] + text[e:]).replace(OLD_CALL, '', 1)


def patch(path, pairs, what):
    raw = path.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    text = strip_second(strip_first(raw.replace('\r\n', '\n')))
    if 'wo3u_cheat_watch' in text or 'WO3U_CHEATS_FILE' in text:
        print(f'{path.relative_to(ROOT)} ({what}): already patched')
        return
    for old, new in pairs:
        if text.count(old) != 1:
            sys.exit(f'STOP: {path.relative_to(ROOT)}: {what}: anchor found {text.count(old)}x (expected 1)')
        text = text.replace(old, new)
    path.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))
    print(f'{path.relative_to(ROOT)}: patched ({what})')


def main():
    probe, rb = ROOT / 'src/probe.c', ROOT / 'tools/android/device/run-bionic.sh'
    if not probe.exists() or not rb.exists():
        sys.exit('STOP: run from dmc_android (src/probe.c, tools/android/device/run-bionic.sh)')
    patch(probe, [(FN_OLD, FN_NEW), (CALL_OLD, CALL_NEW)], 'WO3U cheats')
    patch(rb, [(RB_OLD, RB_NEW)], 'WO3U cheats from gow3data/cheats.state')
    patch_runtime(ROOT / 'src/runtime_dw8.c')


if __name__ == '__main__':
    main()
