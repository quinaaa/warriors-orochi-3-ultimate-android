#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Static recompilation for Sengoku Basara 4 Sumeragi (CUSA01159) on the gow3_android runtime.

The recompiler and the runtime bridge are B4S-Android's (PotatoRecomp/DeZer04,
https://github.com/PotatoRecomp/B4S-Android, GPL-2.0-or-later): tools/recomp/lifter turns the player's own
eboot into C, tools/recomp/build_module.sh compiles it into recomp.so, runtime/b4s/recomp_bridge.cpp runs
those functions natively from FEX. This script copies the bridge into cpu/recomp/ and connects it to
cpu/guest_cpu_fex.cpp (gow3_android by zFitness, https://github.com/zFitness/gow3_android, GPL-2.0-or-later).

The module is derived from the game: the player makes it from their own dump, it is never in the APK.
Nothing changes unless bsr.env has BSR_RECOMP=1 (the module at <game folder>/../bsr_recomp.so) or
BSR_RECOMP=<path>.

Run from the repo root (dmc_android), after bsr_android_patch.py, with B4S-Android cloned next to it:
    python3 ../bsr_recomp_patch.py
Idempotent, marker `bsr-android-recomp`.
"""
import re
import sys
from pathlib import Path

MARK = 'bsr-android-recomp'
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
B4S = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT.resolve().parent / 'B4S-Android'

NOTICE = '''B4S static recompilation bridge, from B4S-Android by PotatoRecomp/DeZer04
https://github.com/PotatoRecomp/B4S-Android (GPL-2.0-or-later): runtime/b4s/recomp_bridge.{cpp,h,S} and
runtime/recomp/include/b4s_recomp.h, copied by bsr_recomp_patch.py with these changes:
  - b4s_cpu.h here is a small shim: b4s_host_stub is guest_cpu_host_function (cpu/guest_cpu_fex.cpp);
  - the boot file may be G3PROBE5 (gow3_android's name for the same layout as BBPROBE5), and its image size
    may be up to a page below the registered (page-rounded) image;
  - trampolines and the escape helper come from gow3_recomp_code_map (runtime_low_map, then registered
    as guest code with guest_cpu_code);
  - messages go to stdout/stderr only (no liblog).
The generated module (recomp.so) is made from the player's own eboot and is never distributed.
'''

SHIM = '''// SPDX-License-Identifier: GPL-2.0-or-later
// bsr-android-recomp: what recomp_bridge.cpp takes from B4S-Android's b4s_cpu.h, on gow3_android's guest CPU
// (cpu/guest_cpu_fex.cpp implements these).
#ifndef GOW3_B4S_CPU_SHIM_H
#define GOW3_B4S_CPU_SHIM_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
uint64_t b4s_host_stub(const void *fn, const char *name);
void *gow3_recomp_code_map(size_t size, int prot);
uintptr_t runtime_probe_image(uint64_t *size);
#ifdef __cplusplus
}
#endif
#endif
'''

INCLUDE_OLD = '#include "guest_cpu.h"\n'
INCLUDE_NEW = INCLUDE_OLD + ('#include "recomp/b4s_recomp.h"    // bsr-android-recomp: B4S-Android static recompilation\n'
                             '#include "recomp/recomp_bridge.h"\n')

FPCR_OLD = '    low_map = map;\n'
FPCR_NEW = FPCR_OLD + '    asm volatile("mrs %0, fpcr" : "=r"(host_fpcr)); // bsr-android-recomp: FPCR host functions run with\n'

GLOBALS_OLD = 'FEXCore::ArchHelpers::Arm64::UnalignedHandlerType unaligned_type;\n'
GLOBALS_NEW = GLOBALS_OLD + 'uint64_t host_fpcr; // bsr-android-recomp\n'

SYSCALL_OLD = '        Fatal("the game executed a syscall instruction (rip, rax)", rip, s.gregs[FEXCore::X86State::REG_RAX]);\n'
SYSCALL_NEW = ('        // bsr-android-recomp: the trampoline of a recompiled function (cpu/recomp/recomp_bridge.cpp) traps\n'
               '        // with a tagged number; the bridge runs the function natively and sets where FEX continues.\n'
               '        if (const uint64_t tag = s.gregs[FEXCore::X86State::REG_RAX] & 0xFFFFFFFFu;\n'
               '            (tag & ~uint64_t(B4S_RECOMP_ENTRY_MASK)) == B4S_RECOMP_ENTRY_TAG) {\n'
               '            b4s_recomp_enter_from_fex(frame, uint32_t(tag & B4S_RECOMP_ENTRY_MASK));\n'
               '            return;\n'
               '        }\n' + SYSCALL_OLD)

CALL_OLD = ('    static constexpr int arg_regs[6] = {REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9};\n'
            '    GuestThread* t = Current();\n')
CALL_NEW = ('    static constexpr int arg_regs[6] = {REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9};\n'
            '    // bsr-android-recomp: B4S_RECOMP\'s module is loaded and its entries patched before the first guest\n'
            '    // code runs (the image is relocated and patched by then; FEX has compiled nothing).\n'
            '    static std::once_flag recomp_once;\n'
            '    std::call_once(recomp_once, b4s_recomp_bridge_init);\n'
            '    GuestThread* t = Current();\n')

FAULT_OLD = ('            m.pc += *skip;\n'
             '            return 1;\n'
             '        }\n'
             '    }\n'
             '    return 0;\n'
             '}\n')


def fault_new(is_jit_param):
    if is_jit_param:
        body = ('    // bsr-android-recomp: recompiled native code makes its TSO accesses with LDAR/STLR as well; FEX\n'
                '    // emulates an unaligned one in place (IsJIT = false: not JIT code, nothing is backpatched).\n'
                '    if (sig == SIGBUS && info->si_code == BUS_ADRALN && b4s_recomp_owns_pc(m.pc)) {\n'
                '        if (const auto skip = FEXCore::ArchHelpers::Arm64::HandleUnalignedAccess(thread, unaligned_type, m.pc,\n'
                '                                                                                   reinterpret_cast<uint64_t*>(m.regs), false)) {\n'
                '            b4s_recomp_note_unaligned(m.pc);\n'
                '            m.pc += *skip;\n'
                '            return 1;\n'
                '        }\n'
                '    }\n')
    else:
        body = ('    // bsr-android-recomp: this FEX\'s HandleUnalignedAccess has no IsJIT parameter, so an unaligned\n'
                '    // LDAR/STLR in recompiled code cannot be emulated here: the fault goes on (crash report).\n')
    return ('            m.pc += *skip;\n'
            '            return 1;\n'
            '        }\n'
            '    }\n' + body +
            '    return 0;\n'
            '}\n')


EXTERN_OLD = '} // extern "C"\n'
EXTERN_NEW = r'''
// ---- bsr-android-recomp: what cpu/recomp/recomp_bridge.cpp needs from the guest CPU ----
// The game image: the guest code range at the recompiled code's base (B4S_RECOMP_IMAGE_BASE).
uintptr_t runtime_probe_image(uint64_t* size) {
    std::shared_lock lock(code_lock);
    for (const auto& [base, length] : code_ranges) {
        if (base == B4S_RECOMP_IMAGE_BASE) {
            if (size) {
                *size = length;
            }
            return base;
        }
    }
    if (size) {
        *size = 0;
    }
    return 0;
}

// Trampolines and the escape helper: guest-visible memory next to the image, registered as guest code.
void* gow3_recomp_code_map(size_t size, int prot) {
    void* p = low_map ? low_map(size, prot) : nullptr;
    if (p) {
        guest_cpu_code(reinterpret_cast<uintptr_t>(p), size);
    }
    return p;
}

uint64_t b4s_host_stub(const void* fn, const char* name) {
    (void)name;
    return guest_cpu_host_function(const_cast<void*>(fn));
}

// Native code calling an import: is `address` one of the host function stubs?
int b4s_cpu_hle_stub_info(uint64_t address, uint32_t* index, const void** fn, const char** name) {
    const auto base = reinterpret_cast<uint64_t>(stubs);
    if (!stubs || address < base + StubSize || address >= base + StubBytes || (address - base) % StubSize) {
        return 0;
    }
    const uint64_t i = (address - base) / StubSize;
    if (i >= stub_count.load(std::memory_order_acquire) || !stub_functions[i]) {
        return 0;
    }
    *index = uint32_t(i);
    *fn = stub_functions[i];
    *name = "";
    return 1;
}

// Host functions run with the host's FPCR (rounding, flush-to-zero), the guest's is put back after.
void b4s_cpu_hle_begin(uint32_t index, uint64_t call_site, B4SHleScope* scope) {
    uint64_t fpcr;
    asm volatile("mrs %0, fpcr" : "=r"(fpcr));
    scope->outer_hle = nullptr;
    scope->outer_site = call_site;
    scope->guest_fpcr = fpcr;
    scope->switched = fpcr != host_fpcr;
    if (scope->switched) {
        asm volatile("msr fpcr, %0" : : "r"(host_fpcr));
    }
    scope->index = index;
    scope->start = 0;
}

void b4s_cpu_hle_end(const B4SHleScope* scope) {
    uint64_t fpcr;
    asm volatile("mrs %0, fpcr" : "=r"(fpcr));
    if (scope->switched || fpcr != scope->guest_fpcr) {
        asm volatile("msr fpcr, %0" : : "r"(scope->guest_fpcr));
    }
}
} // extern "C"
'''

# bsr-android-recomp-stubs: the host function stubs were the first runtime_low_map allocation, at 0x800000000,
# so the game image came after them; recompiled code addresses the image at B4S_RECOMP_IMAGE_BASE
# (0x800000000). The stubs now go just below that address (still below 1 TiB), the image gets the base.
STUBS_OLD = '    stubs = static_cast<unsigned char*>(map(StubBytes, PROT_READ | PROT_WRITE));\n'
STUBS_NEW = (
    '    { // bsr-android-recomp-stubs: below the image base, so the image is at B4S_RECOMP_IMAGE_BASE\n'
    '#ifndef MAP_FIXED_NOREPLACE\n'
    '#define MAP_FIXED_NOREPLACE 0x100000\n'
    '#endif\n'
    '        void* want = reinterpret_cast<void*>(B4S_RECOMP_IMAGE_BASE - StubBytes - (uint64_t(1) << 20));\n'
    '        void* p = mmap(want, StubBytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);\n'
    '        if (p != MAP_FAILED && p != want) {\n'
    '            munmap(p, StubBytes);\n'
    '        }\n'
    '        stubs = p == want ? static_cast<unsigned char*>(p) : static_cast<unsigned char*>(map(StubBytes, PROT_READ | PROT_WRITE));\n'
    '    }\n')

CMAKE_OLD = 'add_library(gow3cpu SHARED "${GOW3CPU_DIR}/guest_cpu_fex.cpp" "${GOW3CPU_DIR}/host_call_arm64.S")\n'
CMAKE_NEW = ('add_library(gow3cpu SHARED "${GOW3CPU_DIR}/guest_cpu_fex.cpp" "${GOW3CPU_DIR}/host_call_arm64.S"\n'
             '  "${GOW3CPU_DIR}/recomp/recomp_bridge.cpp" "${GOW3CPU_DIR}/recomp/recomp_bridge.S") # bsr-android-recomp\n'
             'target_include_directories(gow3cpu PRIVATE "${GOW3CPU_DIR}" "${GOW3CPU_DIR}/recomp") # bsr-android-recomp\n')

RUN_OLD = '    echo "Basara: B4S pacing: VSync $GOW3_VSYNC'
RUN_NEW = r'''    # bsr-android-recomp: BSR_RECOMP=1 (bsr.env) runs the game's code from the recompiled module the player
    # made from their own eboot (B4S-Android's lifter), at <game folder>/../bsr_recomp.so; BSR_RECOMP=<path>
    # for another place. The bridge copies it into the app's files (/sdcard cannot hold code that runs).
    if [ -n "${BSR_RECOMP:-}" ] && [ "$BSR_RECOMP" != 0 ]; then
        bsr_mod=$BSR_RECOMP
        [ "$bsr_mod" = 1 ] && bsr_mod=$(dirname "${GOW3_GAME_DIR:-/nonexistent}")/bsr_recomp.so
        if [ -f "$bsr_mod" ]; then
            export B4S_RECOMP=$bsr_mod B4S_PRIVATE_DIR=$files B4S_RECOMP_BOOT=$base/data/boot-linked.bin
            echo "Basara: recompiled code from $bsr_mod (BSR_RECOMP)"
        else
            echo "Basara: BSR_RECOMP: no module at $bsr_mod, the game runs under FEX only"
        fi
    fi
''' + RUN_OLD


QUINA_OLD = '    if [ -n "${BSR_RECOMP:-}" ] && [ "$BSR_RECOMP" != 0 ]; then\n'
QUINA_NEW = ('    bsr_quina_mod=$files/quina_b4s/bsr_recomp.so # bsr-android-quina: the module of a personal APK\n'
             '    if [ -f "$bsr_quina_mod" ] && [ "${BSR_RECOMP:-}" != 0 ]; then\n'
             '        BSR_RECOMP=$bsr_quina_mod # wins over a module in Download; BSR_RECOMP=0 in bsr.env still turns it off\n'
             '    fi\n') + QUINA_OLD

def read(path):
    raw = path.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf


def write(path, text, crlf):
    path.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f'STOP: {what}: expected 1 match, found {n}')
    return text.replace(old, new)


def bridge_source(text):
    text = replace_once(text, '#include "b4s_cpu.h"\n',
                        '#include "b4s_cpu.h" // bsr-android-recomp: cpu/recomp/b4s_cpu.h, the shim\n', 'bridge include')
    text = replace_once(
        text,
        'extern "C" __attribute__((weak)) uintptr_t runtime_probe_image(uint64_t* size); // b4s/loader.c: the guest image\n'
        'extern "C" __attribute__((weak)) void* runtime_low_map(size_t size, int prot);  // pcport/runtime_memory.c\n',
        '// bsr-android-recomp: runtime_probe_image and gow3_recomp_code_map are in cpu/guest_cpu_fex.cpp (b4s_cpu.h)\n',
        'bridge runtime declarations')
    text, n = re.subn(r'runtime_low_map \? runtime_low_map\(([^()]*)\) : nullptr', r'gow3_recomp_code_map(\1)', text)
    if n != 2:
        sys.exit(f'STOP: bridge runtime_low_map calls: expected 2, found {n}')
    text = replace_once(text, '!memcmp(magic, "BBPROBE5", 8)',
                        '(!memcmp(magic, "BBPROBE5", 8) || !memcmp(magic, "G3PROBE5", 8))', 'bridge boot file magic')
    # gow3_android registers the image rounded up to pages (guest_cpu_code): the boot file's exact size is at
    # most one page below it.
    text = replace_once(text, 'ok = ok && size == g.image_size && ',
                        'ok = ok && size <= g.image_size && g.image_size - size < 0x10000 && ', 'bridge boot file size')
    text = replace_once(text, '  __android_log_write(error ? ANDROID_LOG_ERROR : ANDROID_LOG_INFO, "B4S/recomp", text);\n', '',
                        'bridge android log')
    text = replace_once(text, '#include <android/log.h>\n', '', 'bridge android log include')
    # sds-android-hleregs: an HLE call from native code also gives FEX every register, not only rsp: a Mono GC
    # signal taken in the host function reads them for its scan (The Seven Deadly Sins: objects only held in
    # rbx/r12-r15 by recompiled frames were missed). FEX's state is rewritten from c at the next exit anyway.
    text = replace_once(text, '  backend::Gregs(bt.T)[B4S_RSP] = sp;\n  B4SHleScope scope;\n',
                        '  memcpy(backend::Gregs(bt.T), c->gpr, sizeof c->gpr); // sds-android-hleregs\n'
                        '  backend::Gregs(bt.T)[B4S_RSP] = sp;\n  B4SHleScope scope;\n', 'bridge HLE registers')
    # sds-android-savedregs: a native function must give rbx, rbp and r12-r15 back as it got them. The Seven Deadly
    # Sins stopped in FEX code right after a virtual call with a stack pointer cut to 32 bits ("Guest fault at
    # 0x720294, address 0x4ebf730": [r15+r12+0x150], the guest stack is at 0x804f...), from many ranges of
    # recompiled functions: each return from native code to FEX compares them, the first 64 functions that change
    # one are logged ("recomp: image offset ... changed callee-saved ...") to leave them under FEX (EXCLUDE).
    text = replace_once(text, 'void EnterFromGuest(Thread* T, uint32_t k) {\n',
        '// sds-android-savedregs: functions that changed a callee-saved register, logged once each.\n'
        'void NoteSavedChange(uint64_t offset, const char* reg, uint64_t in, uint64_t out) {\n'
        '  static std::atomic<uint64_t> seen[64];\n'
        '  static std::atomic<int> count{0};\n'
        '  const int n = std::min(count.load(std::memory_order_relaxed), 64);\n'
        '  for (int i = 0; i < n; ++i) {\n'
        '    if (seen[i].load(std::memory_order_relaxed) == offset + 1) {\n'
        '      return;\n'
        '    }\n'
        '  }\n'
        '  const int slot = count.fetch_add(1, std::memory_order_relaxed);\n'
        '  if (slot >= 64) {\n'
        '    return;\n'
        '  }\n'
        '  seen[slot].store(offset + 1, std::memory_order_relaxed);\n'
        '  Warn("recomp: image offset 0x%llx changed callee-saved %s: 0x%llx -> 0x%llx (FEX code after it reads the "\n'
        '       "changed value; leave the function under FEX)", (unsigned long long)offset, reg, (unsigned long long)in,\n'
        '       (unsigned long long)out);\n'
        '}\n\n'
        'void EnterFromGuest(Thread* T, uint32_t k) {\n', 'bridge saved registers helper')
    text = replace_once(text, '  b4s_recomp_native_fn = e.guest - g.image;\n  e.fn(&c);\n  b4s_recomp_native_fn = outer_fn;\n',
        '  b4s_recomp_native_fn = e.guest - g.image;\n'
        '  static constexpr int kSaved[6] = {B4S_RBX, B4S_RBP, B4S_R12, B4S_R13, B4S_R14, B4S_R15}; // sds-android-savedregs\n'
        '  uint64_t saved_in[6];\n'
        '  for (int i = 0; i < 6; ++i) {\n'
        '    saved_in[i] = c.gpr[kSaved[i]];\n'
        '  }\n'
        '  e.fn(&c);\n'
        '  for (int i = 0; i < 6; ++i) {\n'
        '    if (c.gpr[kSaved[i]] != saved_in[i]) [[unlikely]] {\n'
        '      static const char* const kNames[6] = {"rbx", "rbp", "r12", "r13", "r14", "r15"};\n'
        '      NoteSavedChange(e.guest - g.image, kNames[i], saved_in[i], c.gpr[kSaved[i]]);\n'
        '      break;\n'
        '    }\n'
        '  }\n'
        '  b4s_recomp_native_fn = outer_fn;\n', 'bridge saved registers check')
    return ('// bsr-android-recomp: copied from B4S-Android (PotatoRecomp/DeZer04) by bsr_recomp_patch.py; see NOTICE.\n'
            + text)


# ---- b4s-android-malistock: Mali's stock drivers (and malisx) have no VK_EXT_robustness2 ----
# As B4S-Android (runtime/gpu, GPL-2.0-or-later): robustness2 is optional; without its null descriptors the
# renderer binds zeroed stand-ins (B4S's vk_null_resources.cpp, copied) where the game has no buffer or texture.
# Before, the device stopped at "Required Vulkan feature unavailable: robustBufferAccess2" (malisx2-0.7.0,
# Dimensity 1200, 2026-12-12).
MALI_MARK = 'b4s-android-malistock'
VK_DIR = 'gpu/shadps4/video_core/renderer_vulkan'

MALI_INST_OLD = '''    // bsr-android-robust2khr: the KHR promotion (Mali) has the same structures and features.
    ASSERT_MSG(add_extension(VK_EXT_ROBUSTNESS_2_EXTENSION_NAME) ||
                   add_extension("VK_KHR_robustness2"),
               "Required Vulkan extension unavailable: {} (or VK_KHR_robustness2)",
               VK_EXT_ROBUSTNESS_2_EXTENSION_NAME);

    const auto robustness2_features = feature_chain.get<vk::PhysicalDeviceRobustness2FeaturesEXT>();
    ASSERT_MSG(robustness2_features.robustBufferAccess2,
               "Required Vulkan feature unavailable: robustBufferAccess2");
    ASSERT_MSG(robustness2_features.robustImageAccess2,
               "Required Vulkan feature unavailable: robustImageAccess2");
    ASSERT_MSG(robustness2_features.nullDescriptor,
               "Required Vulkan feature unavailable: nullDescriptor");
'''
MALI_INST_NEW = '''    // b4s-android-malistock (as B4S-Android): optional; Mali's stock drivers lack it. Without it:
    // robustBufferAccess (v1) and zeroed stand-ins for unbound slots (vk_null_resources.cpp).
    // bsr-android-robust2khr: the KHR promotion (Mali) has the same structures and features.
    const auto robustness2_features = feature_chain.get<vk::PhysicalDeviceRobustness2FeaturesEXT>();
    robustness2 = robustness2_features.robustBufferAccess2 && robustness2_features.robustImageAccess2 &&
                  robustness2_features.nullDescriptor &&
                  (add_extension(VK_EXT_ROBUSTNESS_2_EXTENSION_NAME) || add_extension("VK_KHR_robustness2"));
    if (!robustness2) {
        LOG_WARNING(Render_Vulkan, "No robustness2: zeroed stand-ins for unbound slots, robustness v1");
    }
'''
MALI_UNLINK_OLD = '''    if (!custom_border_color) {
        device_chain.unlink<vk::PhysicalDeviceCustomBorderColorFeaturesEXT>();
    }
'''
MALI_UNLINK_NEW = '''    if (!robustness2) { // b4s-android-malistock
        device_chain.unlink<vk::PhysicalDeviceRobustness2FeaturesEXT>();
    }
''' + MALI_UNLINK_OLD
MALI_H_OLD = '''    /// Returns true when VK_EXT_custom_border_color is supported
    bool IsCustomBorderColorSupported() const {
'''
MALI_H_NEW = '''    /// b4s-android-malistock (B4S-Android): VK_EXT_robustness2 with null descriptors; without it
    /// (Mali's stock drivers) unbound slots get zeroed stand-ins (vk_null_resources.cpp).
    bool IsNullDescriptorSupported() const {
        return robustness2;
    }

''' + MALI_H_OLD
MALI_HM_OLD = '    bool custom_border_color{};\n'
MALI_HM_NEW = '    bool robustness2{}; // b4s-android-malistock\n' + MALI_HM_OLD

MALI_RH_OLD = '#include "video_core/renderer_vulkan/vk_scheduler.h"\n'
MALI_RH_NEW = MALI_RH_OLD + '#include "video_core/renderer_vulkan/vk_null_resources.h" // b4s-android-malistock\n'
MALI_RHM_OLD = '    std::unique_ptr<DrawPreparation> draw_prep;\n'
MALI_RHM_NEW = ('    std::unique_ptr<NullResources> null_resources; // b4s-android-malistock: stand-ins without null descriptors\n'
                '    std::vector<std::pair<u32, vk::ImageView>> null_image_views; // b4s-android-malistock: binding index, view\n'
                + MALI_RHM_OLD)

MALI_R_EDITS = [
    ('rasterizer constructor',
     '    draw_prep = std::make_unique<DrawPreparation>(pipeline_cache);\n',
     '    null_resources = std::make_unique<NullResources>(instance, scheduler); // b4s-android-malistock\n'
     '    draw_prep = std::make_unique<DrawPreparation>(pipeline_cache);\n'),
    ('vertex buffers',
     '''            host_buffers.emplace_back(VK_NULL_HANDLE);
            host_offsets.push_back(0);
        }
        host_sizes.push_back(buffer.GetSize());
''',
     '''            host_buffers.emplace_back(null_resources->Buffer()); // b4s-android-malistock
            host_offsets.push_back(0);
        }
        // b4s-android-malistock: the stand-in (no null descriptors) is bound whole.
        host_sizes.push_back(null_resources->Active() && host_buffers.back() == null_resources->Buffer()
                                 ? VK_WHOLE_SIZE : buffer.GetSize());
'''),
    ('clip planes',
     '                    buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);\n',
     '                    buffer_infos.emplace_back(null_resources->Buffer(), 0, VK_WHOLE_SIZE); // b4s-android-malistock\n'),
    ('null buffers',
     '                buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);\n',
     '                buffer_infos.emplace_back(null_resources->Buffer(), 0, VK_WHOLE_SIZE); // b4s-android-malistock\n'),
    ('image bindings cleared',
     '    image_bindings.clear();\n    image_binding_entries.clear();\n',
     '    image_bindings.clear();\n    null_image_views.clear(); // b4s-android-malistock\n    image_binding_entries.clear();\n'),
    ('null images (address 0)',
     '''        if (tsharp.Address() == 0 || data_fmt == AmdGpu::DataFormat::FormatInvalid) {
            image_bindings.emplace_back(VideoCore::ImageId{}, &image_desc_storage.emplace_back());
''',
     '''        if (tsharp.Address() == 0 || data_fmt == AmdGpu::DataFormat::FormatInvalid) {
            if (null_resources->Active()) { // b4s-android-malistock
                null_image_views.emplace_back(static_cast<u32>(image_bindings.size()),
                                              null_resources->ImageView(image_desc, tsharp));
            }
            image_bindings.emplace_back(VideoCore::ImageId{}, &image_desc_storage.emplace_back());
'''),
    ('null images (rejected T#)',
     '''                        tsharp.Address(), tsharp.pitch, tsharp.width, static_cast<u32>(data_fmt),
                        static_cast<u32>(num_fmt));
            image_bindings.emplace_back(VideoCore::ImageId{}, &image_desc_storage.emplace_back());
''',
     '''                        tsharp.Address(), tsharp.pitch, tsharp.width, static_cast<u32>(data_fmt),
                        static_cast<u32>(num_fmt));
            if (null_resources->Active()) { // b4s-android-malistock
                null_image_views.emplace_back(static_cast<u32>(image_bindings.size()),
                                              null_resources->ImageView(image_desc, tsharp));
            }
            image_bindings.emplace_back(VideoCore::ImageId{}, &image_desc_storage.emplace_back());
'''),
    ('null image descriptors',
     '''        bool is_storage = desc.type == VideoCore::TextureCache::BindingType::Storage;
        if (!image_id) {
            image_infos.emplace_back(VK_NULL_HANDLE, VK_NULL_HANDLE, vk::ImageLayout::eGeneral);
''',
     '''        bool is_storage = desc.type == VideoCore::TextureCache::BindingType::Storage;
        if (!image_id) {
            vk::ImageView stand_in{}; // b4s-android-malistock: VK_NULL_HANDLE with null descriptors
            for (const auto& [index, view] : null_image_views) {
                if (index == binding_index) {
                    stand_in = view;
                }
            }
            if (null_resources->Active() && !stand_in) {
                stand_in = null_resources->ImageView(Shader::ImageResource{}, AmdGpu::Image{});
            }
            image_infos.emplace_back(VK_NULL_HANDLE, stand_in, vk::ImageLayout::eGeneral);
'''),
    ('texture set memo off with stand-ins',
     '        Gow3Toggle::Disabled(Gow3Toggle::TextureSetMemo) || FrameCapture::Active()) {\n',
     '        Gow3Toggle::Disabled(Gow3Toggle::TextureSetMemo) || FrameCapture::Active() ||\n'
     '        null_resources->Active()) { // b4s-android-malistock: the memo has no stand-ins\n'),
]


def mali_stock():
    vk = ROOT / VK_DIR
    for name in ('vk_null_resources.h', 'vk_null_resources.cpp'):
        src = B4S / 'runtime/gpu/shadps4/video_core/renderer_vulkan' / name
        if not src.exists():
            sys.exit(f'STOP: {src} missing (B4S-Android without vk_null_resources)')
        text = src.read_text(encoding='utf-8')
        if name.endswith('.cpp'):
            text = text.replace('#include "common/assert.h"\n',
                                '#include <vector>\n#include "common/assert.h"\n#include "common/logging/log.h"\n', 1)
        (vk / name).write_text('// ' + MALI_MARK + ': copied from B4S-Android (PotatoRecomp/DeZer04, '
                               'GPL-2.0-or-later) by bsr_recomp_patch.py.\n' + text, encoding='utf-8')
    print(f'{VK_DIR}/vk_null_resources.h/.cpp: copied from B4S-Android')
    for name, edits in (('vk_instance.cpp', [('instance robustness2', MALI_INST_OLD, MALI_INST_NEW),
                                              ('instance unlink', MALI_UNLINK_OLD, MALI_UNLINK_NEW)]),
                        ('vk_instance.h', [('instance header', MALI_H_OLD, MALI_H_NEW),
                                            ('instance member', MALI_HM_OLD, MALI_HM_NEW)]),
                        ('vk_rasterizer.h', [('rasterizer include', MALI_RH_OLD, MALI_RH_NEW),
                                              ('rasterizer members', MALI_RHM_OLD, MALI_RHM_NEW)]),
                        ('vk_rasterizer.cpp', MALI_R_EDITS)):
        path = vk / name
        text, crlf = read(path)
        if MALI_MARK in text:
            print(f'{VK_DIR}/{name} (Mali stock drivers): already patched')
            continue
        for what, old, new in edits:
            if what == 'null buffers':
                n = text.count(old)
                if n < 1:
                    sys.exit(f'STOP: {name} {what}: anchor not found')
                text = text.replace(old, new)
            else:
                text = replace_once(text, old, new, f'{name} {what}')
        write(path, text, crlf)
        print(f'{VK_DIR}/{name}: patched (Mali stock drivers without robustness2)')


# ---- bsr-android-bc7: BC7 for the BC decoder (bsr-android-bcdecode), and the decoder on for malisx ----
# Mali's stock drivers (malisx) have no BC formats at all: every BC texture failed ("Bc3UnormBlock ... is not
# supported") and the game was black after the intro (Seeker, malisx2-0.7.0, 2026-12-12). The decoder (BC1-BC5 to
# RGBA8 on upload) now also takes BC7, checked against texture2ddecoder on 16000 random blocks of all 8 modes.
BC7_MARK = 'bsr-android-bc7'
BC7_GLSL = "#if BC_FORMAT == 7\n// bsr-android-bc7: BC7 (BPTC) blocks decoded to RGBA8 for drivers without BC at all (Mali stock / malisx).\n// Partition and anchor tables: the BPTC specification's (2 bits per texel for 3 subsets, texel 0 lowest).\nconst uint kP2[64] = uint[64](\n    0xCCCCu, 0x8888u, 0xEEEEu, 0xECC8u, 0xC880u, 0xFEECu, 0xFEC8u, 0xEC80u,\n    0xC800u, 0xFFECu, 0xFE80u, 0xE800u, 0xFFE8u, 0xFF00u, 0xFFF0u, 0xF000u,\n    0xF710u, 0x008Eu, 0x7100u, 0x08CEu, 0x008Cu, 0x7310u, 0x3100u, 0x8CCEu,\n    0x088Cu, 0x3110u, 0x6666u, 0x366Cu, 0x17E8u, 0x0FF0u, 0x718Eu, 0x399Cu,\n    0xAAAAu, 0xF0F0u, 0x5A5Au, 0x33CCu, 0x3C3Cu, 0x55AAu, 0x9696u, 0xA55Au,\n    0x73CEu, 0x13C8u, 0x324Cu, 0x3BDCu, 0x6996u, 0xC33Cu, 0x9966u, 0x0660u,\n    0x0272u, 0x04E4u, 0x4E40u, 0x2720u, 0xC936u, 0x936Cu, 0x39C6u, 0x639Cu,\n    0x9336u, 0x9CC6u, 0x817Eu, 0xE718u, 0xCCF0u, 0x0FCCu, 0x7744u, 0xEE22u);\nconst uint kP3[64] = uint[64](\n    0xAA685050u, 0x6A5A5040u, 0x5A5A4200u, 0x5450A0A8u, 0xA5A50000u, 0xA0A05050u, 0x5555A0A0u, 0x5A5A5050u,\n    0xAA550000u, 0xAA555500u, 0xAAAA5500u, 0x90909090u, 0x94949494u, 0xA4A4A4A4u, 0xA9A59450u, 0x2A0A4250u,\n    0xA5945040u, 0x0A425054u, 0xA5A5A500u, 0x55A0A0A0u, 0xA8A85454u, 0x6A6A4040u, 0xA4A45000u, 0x1A1A0500u,\n    0x0050A4A4u, 0xAAA59090u, 0x14696914u, 0x69691400u, 0xA08585A0u, 0xAA821414u, 0x50A4A450u, 0x6A5A0200u,\n    0xA9A58000u, 0x5090A0A8u, 0xA8A09050u, 0x24242424u, 0x00AA5500u, 0x24924924u, 0x24499224u, 0x50A50A50u,\n    0x500AA550u, 0xAAAA4444u, 0x66660000u, 0xA5A0A5A0u, 0x50A050A0u, 0x69286928u, 0x44AAAA44u, 0x66666600u,\n    0xAA444444u, 0x54A854A8u, 0x95809580u, 0x96969600u, 0xA85454A8u, 0x80959580u, 0xAA141414u, 0x96960000u,\n    0xAAAA1414u, 0xA05050A0u, 0xA0A5A5A0u, 0x96000000u, 0x40804080u, 0xA9A8A9A8u, 0xAAAAAA44u, 0x2A4A5254u);\nconst uint kA2[64] = uint[64](\n    15u,15u,15u,15u,15u,15u,15u,15u, 15u,15u,15u,15u,15u,15u,15u,15u,\n    15u, 2u, 8u, 2u, 2u, 8u, 8u,15u,  2u, 8u, 2u, 2u, 8u, 8u, 2u, 2u,\n    15u,15u, 6u, 8u, 2u, 8u,15u,15u,  2u, 8u, 2u, 2u, 2u,15u,15u, 6u,\n     6u, 2u, 6u, 8u,15u,15u, 2u, 2u, 15u,15u,15u,15u,15u, 2u, 2u,15u);\nconst uint kA3a[64] = uint[64](\n     3u, 3u,15u,15u, 8u, 3u,15u,15u,  8u, 8u, 6u, 6u, 6u, 5u, 3u, 3u,\n     3u, 3u, 8u,15u, 3u, 3u, 6u,10u,  5u, 8u, 8u, 6u, 8u, 5u,15u,15u,\n     8u,15u, 3u, 5u, 6u,10u, 8u,15u, 15u, 3u,15u, 5u,15u,15u,15u,15u,\n     3u,15u, 5u, 5u, 5u, 8u, 5u,10u,  5u,10u, 8u,13u,15u,12u, 3u, 3u);\nconst uint kA3b[64] = uint[64](\n    15u, 8u, 8u, 3u,15u,15u, 3u, 8u, 15u,15u,15u,15u,15u,15u,15u, 8u,\n    15u, 8u,15u, 3u,15u, 8u,15u, 8u,  3u,15u, 6u,10u,15u,15u,10u, 8u,\n    15u, 3u,15u,10u,10u, 8u, 9u,10u,  6u,15u, 8u,15u, 3u, 6u, 6u, 8u,\n    15u, 3u,15u,15u,15u,15u,15u,15u, 15u,15u,15u,15u, 3u,15u,15u, 8u);\nconst uint kW2[4] = uint[4](0u, 21u, 43u, 64u);\nconst uint kW3[8] = uint[8](0u, 9u, 18u, 27u, 37u, 46u, 55u, 64u);\nconst uint kW4[16] = uint[16](0u, 4u, 9u, 13u, 17u, 21u, 26u, 30u, 34u, 38u, 43u, 47u, 51u, 55u, 60u, 64u);\n//                           mode: 0   1   2   3   4   5   6   7\nconst uint kNS[8]  = uint[8](3u, 2u, 3u, 2u, 1u, 1u, 1u, 2u); // subsets\nconst uint kPB[8]  = uint[8](4u, 6u, 6u, 6u, 0u, 0u, 0u, 6u); // partition bits\nconst uint kRB[8]  = uint[8](0u, 0u, 0u, 0u, 2u, 2u, 0u, 0u); // rotation bits\nconst uint kISB[8] = uint[8](0u, 0u, 0u, 0u, 1u, 0u, 0u, 0u); // index selection bit\nconst uint kCB[8]  = uint[8](4u, 6u, 5u, 7u, 5u, 7u, 7u, 5u); // colour bits\nconst uint kAB[8]  = uint[8](0u, 0u, 0u, 0u, 6u, 8u, 7u, 5u); // alpha bits\nconst uint kEPB[8] = uint[8](1u, 0u, 0u, 1u, 0u, 0u, 1u, 1u); // a p-bit per endpoint\nconst uint kSPB[8] = uint[8](0u, 1u, 0u, 0u, 0u, 0u, 0u, 0u); // a p-bit per subset\nconst uint kIB[8]  = uint[8](3u, 3u, 2u, 2u, 2u, 2u, 4u, 2u); // index bits\nconst uint kIB2[8] = uint[8](0u, 0u, 0u, 0u, 3u, 2u, 0u, 0u); // second index bits\n\nuvec4 bc7_words;\nuint bc7_pos;\n\nuint Bc7Bits(uint n) {\n    if (n == 0u) {\n        return 0u;\n    }\n    const uint lo = bc7_pos >> 5u;\n    const uint sh = bc7_pos & 31u;\n    uint v = bc7_words[lo] >> sh;\n    if (sh + n > 32u) {\n        v |= bc7_words[lo + 1u] << (32u - sh);\n    }\n    bc7_pos += n;\n    return v & ((1u << n) - 1u);\n}\n\nuint Bc7Weight(uint bits, uint idx) {\n    return bits == 2u ? kW2[idx] : bits == 3u ? kW3[idx] : kW4[idx];\n}\n\n// Bits of an endpoint widened to 8 by repeating its top bits.\nuint Bc7Expand(uint v, uint bits) {\n    const uint x = v << (8u - bits);\n    return (x | (x >> bits)) & 255u;\n}\n\nuint Bc7Subset(uint ns, uint part, uint i) {\n    if (ns == 1u) {\n        return 0u;\n    }\n    if (ns == 2u) {\n        return (kP2[part] >> i) & 1u;\n    }\n    return (kP3[part] >> (2u * i)) & 3u;\n}\n\nbool Bc7Anchor(uint ns, uint part, uint i) {\n    if (i == 0u) {\n        return true;\n    }\n    if (ns == 2u) {\n        return i == kA2[part];\n    }\n    if (ns == 3u) {\n        return i == kA3a[part] || i == kA3b[part];\n    }\n    return false;\n}\n\nvoid Bc7Decode(uvec4 words, out uint texels[16]) {\n    bc7_words = words;\n    const uint first = words.x & 255u;\n    if (first == 0u) { // reserved mode: transparent black\n        for (uint i = 0u; i < 16u; ++i) {\n            texels[i] = 0u;\n        }\n        return;\n    }\n    const uint mode = uint(findLSB(first));\n    bc7_pos = mode + 1u;\n    const uint ns = kNS[mode];\n    const uint part = Bc7Bits(kPB[mode]);\n    const uint rot = Bc7Bits(kRB[mode]);\n    const uint isel = Bc7Bits(kISB[mode]);\n    uint ep[3][2][4]; // subset, endpoint, channel\n    for (uint c = 0u; c < 3u; ++c) {\n        for (uint s = 0u; s < ns; ++s) {\n            for (uint e = 0u; e < 2u; ++e) {\n                ep[s][e][c] = Bc7Bits(kCB[mode]);\n            }\n        }\n    }\n    for (uint s = 0u; s < ns; ++s) {\n        for (uint e = 0u; e < 2u; ++e) {\n            ep[s][e][3] = kAB[mode] > 0u ? Bc7Bits(kAB[mode]) : 255u;\n        }\n    }\n    uint cb = kCB[mode];\n    uint ab = kAB[mode];\n    if (kEPB[mode] != 0u || kSPB[mode] != 0u) {\n        for (uint s = 0u; s < ns; ++s) {\n            uint shared_p = kSPB[mode] != 0u ? Bc7Bits(1u) : 0u;\n            for (uint e = 0u; e < 2u; ++e) {\n                const uint p = kEPB[mode] != 0u ? Bc7Bits(1u) : shared_p;\n                for (uint c = 0u; c < 3u; ++c) {\n                    ep[s][e][c] = (ep[s][e][c] << 1u) | p;\n                }\n                if (ab > 0u) {\n                    ep[s][e][3] = (ep[s][e][3] << 1u) | p;\n                }\n            }\n        }\n        cb += 1u;\n        ab = ab > 0u ? ab + 1u : 0u;\n    }\n    for (uint s = 0u; s < ns; ++s) {\n        for (uint e = 0u; e < 2u; ++e) {\n            for (uint c = 0u; c < 3u; ++c) {\n                ep[s][e][c] = Bc7Expand(ep[s][e][c], cb);\n            }\n            if (ab > 0u) {\n                ep[s][e][3] = Bc7Expand(ep[s][e][3], ab);\n            }\n        }\n    }\n    const uint ib = kIB[mode];\n    const uint ib2 = kIB2[mode];\n    uint idx1[16];\n    uint idx2[16];\n    for (uint i = 0u; i < 16u; ++i) {\n        idx1[i] = Bc7Bits(ib - (Bc7Anchor(ns, part, i) ? 1u : 0u));\n    }\n    for (uint i = 0u; i < 16u; ++i) {\n        idx2[i] = ib2 > 0u ? Bc7Bits(ib2 - (i == 0u ? 1u : 0u)) : 0u;\n    }\n    for (uint i = 0u; i < 16u; ++i) {\n        const uint s = Bc7Subset(ns, part, i);\n        uint cw, aw;\n        if (ib2 == 0u) {\n            cw = Bc7Weight(ib, idx1[i]);\n            aw = cw;\n        } else if (isel == 0u) {\n            cw = Bc7Weight(ib, idx1[i]);\n            aw = Bc7Weight(ib2, idx2[i]);\n        } else {\n            cw = Bc7Weight(ib2, idx2[i]);\n            aw = Bc7Weight(ib, idx1[i]);\n        }\n        uvec4 col;\n        for (uint c = 0u; c < 3u; ++c) {\n            col[c] = ((64u - cw) * ep[s][0][c] + cw * ep[s][1][c] + 32u) >> 6u;\n        }\n        col.a = ((64u - aw) * ep[s][0][3] + aw * ep[s][1][3] + 32u) >> 6u;\n        if (rot == 1u) {\n            col = col.agbr;\n        } else if (rot == 2u) {\n            col = col.rabg;\n        } else if (rot == 3u) {\n            col = col.rgab;\n        }\n        texels[i] = col.r | (col.g << 8u) | (col.b << 16u) | (col.a << 24u);\n    }\n}\n#endif\n\n"
BC7_SHADER_EDITS = [
    ('header', '// BC1-BC5 blocks (already detiled', '// BC1-BC5 and BC7 blocks (already detiled'),
    ('defines', '// Defines: BC_FORMAT 1-5, BC_SNORM 1', '// Defines: BC_FORMAT 1-5 or 7 (bsr-android-bc7), BC_SNORM 1'),
    ('functions', 'void main() {\n', BC7_GLSL + 'void main() {\n'),
    ('main', '''    const uint row = p.blocks_w * 4u;
    const uint base = p.dst_word + layer * p.dst_layer_texels + by * 4u * row + bx * 4u;
''', '''    const uint row = p.blocks_w * 4u;
    const uint base = p.dst_word + layer * p.dst_layer_texels + by * 4u * row + bx * 4u;
#if BC_FORMAT == 7
    uint texels[16];
    Bc7Decode(uvec4(w0, w1, w2, w3), texels);
    for (uint i = 0u; i < 16u; ++i) {
        dst[base + (i >> 2u) * row + (i & 3u)] = texels[i];
    }
#else
'''),
    ('main end', '''        dst[base + (i >> 2u) * row + (i & 3u)] = texel;
    }
}
''', '''        dst[base + (i >> 2u) * row + (i & 3u)] = texel;
    }
#endif
}
'''),
]
BC7_FILES = [
    ('gpu/shadps4/video_core/host_shaders/CMakeLists.txt', [
        ('cmake', 'add_host_shader(decode_bc.comp decode_bc5s_comp BC_FORMAT=5 BC_SNORM=1)\n',
         'add_host_shader(decode_bc.comp decode_bc5s_comp BC_FORMAT=5 BC_SNORM=1)\n'
         'add_host_shader(decode_bc.comp decode_bc7_comp BC_FORMAT=7) # bsr-android-bc7\n')]),
    ('gpu/CMakeLists.txt', [ # the Android build's own host shader list
        ('gpu cmake', 'add_host_shader(decode_bc.comp decode_bc5s_comp BC_FORMAT=5 BC_SNORM=1)\n',
         'add_host_shader(decode_bc.comp decode_bc5s_comp BC_FORMAT=5 BC_SNORM=1)\n'
         'add_host_shader(decode_bc.comp decode_bc7_comp BC_FORMAT=7) # bsr-android-bc7\n')]),
    ('gpu/shadps4/video_core/texture_cache/tile_manager.cpp', [
        ('include', '#include "video_core/host_shaders/decode_bc5s_comp.h"\n',
         '#include "video_core/host_shaders/decode_bc5s_comp.h"\n'
         '#include "video_core/host_shaders/decode_bc7_comp.h" // bsr-android-bc7\n'),
        ('pipeline', '    case 13: code = DECODE_BC5S_COMP; break;\n',
         '    case 13: code = DECODE_BC5S_COMP; break;\n    case 7: code = DECODE_BC7_COMP; break; // bsr-android-bc7\n')]),
    ('gpu/shadps4/video_core/texture_cache/image_info.cpp', [
        ('kind', '        case AmdGpu::DataFormat::FormatBc5: bc_kind = 5; break;\n',
         '        case AmdGpu::DataFormat::FormatBc5: bc_kind = 5; break;\n'
         '        case AmdGpu::DataFormat::FormatBc7: bc_kind = 7; break; // bsr-android-bc7\n'),
        ('message', '(BSR_BC_DECODE decodes BC1-BC5)', '(BSR_BC_DECODE decodes BC1-BC5 and BC7)')]),
    ('gpu/shadps4/video_core/renderer_vulkan/liverpool_to_vk.cpp', [
        ('remap', '    case vk::Format::eBc4SnormBlock: case vk::Format::eBc5SnormBlock:\n',
         '    case vk::Format::eBc7UnormBlock: // bsr-android-bc7\n        return vk::Format::eR8G8B8A8Unorm;\n'
         '    case vk::Format::eBc7SrgbBlock:\n        return vk::Format::eR8G8B8A8Srgb;\n'
         '    case vk::Format::eBc4SnormBlock: case vk::Format::eBc5SnormBlock:\n'),
        ('message', 'GPU: BC1-BC5 textures decoded to RGBA8', 'GPU: BC1-BC5 and BC7 textures decoded to RGBA8')]),
    ('gpu/shadps4/video_core/texture_cache/texture_cache.cpp', [
        ('upload', '    if (image.info.bc_kind >= 1 && image.info.bc_kind <= 5) { // bsr-android-bcdecode\n',
         '    if ((image.info.bc_kind >= 1 && image.info.bc_kind <= 5) || image.info.bc_kind == 7) { // bsr-android-bcdecode, bsr-android-bc7\n')]),
    ('tools/android/device/run-bionic.sh', [
        ('malisx', '        echo "Present: malisx: frames copied by the CPU (GOW3_AHB_CPU_COPY=$GOW3_AHB_CPU_COPY)" ;;\n',
         '        export BSR_BC_DECODE=${BSR_BC_DECODE:-1} # bsr-android-bc7: no BC formats at all\n'
         '        echo "Present: malisx: frames copied by the CPU (GOW3_AHB_CPU_COPY=$GOW3_AHB_CPU_COPY), BC textures decoded (BSR_BC_DECODE=$BSR_BC_DECODE)" ;;\n')]),
]


def bc7():
    path = ROOT / 'gpu/shadps4/video_core/host_shaders/decode_bc.comp'
    text, crlf = read(path)
    if BC7_MARK in text:
        print('decode_bc.comp (BC7): already patched')
    else:
        for what, old, new in BC7_SHADER_EDITS:
            text = replace_once(text, old, new, f'decode_bc.comp {what}')
        write(path, text, crlf)
        print('decode_bc.comp: patched (BC7 decoder)')
    for name, edits in BC7_FILES:
        path = ROOT / name
        text, crlf = read(path)
        if BC7_MARK in text:
            print(f'{name} (BC7): already patched')
            continue
        for what, old, new in edits:
            text = replace_once(text, old, new, f'{name} {what}')
        write(path, text, crlf)
        print(f'{name}: patched (BC7 / malisx BC decode)')


# ---- bsr-android-no16: malisx's shader compiler (Mesa's kraid) panicked on a 16-bit instruction ----
# "encode_v9.rs: Failed to encode instruction: Unsupported lanes2 value", the game stopped while making a shader
# (Seeker, malisx2-0.7.0, 2026-12-12). GOW3_NO_16BIT=1: the device is taken as without float16 / int16 / int8 in
# shaders, so the recompiler writes 32-bit code; run-bionic sets it for malisx.
NO16_MARK = 'bsr-android-no16'
NO16_OLD = '    vk13_features = feature_chain.get<vk::PhysicalDeviceVulkan13Features>();\n'
NO16_NEW = NO16_OLD + (
    '    if (const char* no16 = std::getenv("GOW3_NO_16BIT"); no16 && no16[0] == \'1\') { // bsr-android-no16\n'
    '        features.shaderInt16 = false;\n'
    '        vk12_features.shaderFloat16 = false;\n'
    '        vk12_features.shaderInt8 = false;\n'
    '        LOG_WARNING(Render_Vulkan, "GOW3_NO_16BIT=1: shaders without float16, int16 and int8");\n'
    '    }\n')
NO16_RB_OLD = '        export BSR_BC_DECODE=${BSR_BC_DECODE:-1} # bsr-android-bc7: no BC formats at all\n'
NO16_RB_NEW = NO16_RB_OLD + '        export GOW3_NO_16BIT=${GOW3_NO_16BIT:-1} # bsr-android-no16: its compiler panics on 16-bit code\n'


def no16():
    for name, old, new in (('gpu/shadps4/video_core/renderer_vulkan/vk_instance.cpp', NO16_OLD, NO16_NEW),
                           ('tools/android/device/run-bionic.sh', NO16_RB_OLD, NO16_RB_NEW)):
        path = ROOT / name
        text, crlf = read(path)
        if NO16_MARK in text:
            print(f'{name} (no 16-bit shaders): already patched')
            continue
        write(path, replace_once(text, old, new, f'{name} no 16-bit'), crlf)
        print(f'{name}: patched (GOW3_NO_16BIT, on for malisx)')


# ---- bsr-android-badshaders: shaders the driver itself cannot build are learnt and left out ----
# malisx's compiler (Mesa's kraid) still panicked with GOW3_NO_16BIT=1 ("encode_v9.rs: Unsupported lanes2
# value", game stopped 134 in the first stage, Seeker, 2026-12-12): a bug in the driver for some shaders. With
# GOW3_BAD_SHADERS_FILE set (run-bionic: for malisx), a SIGABRT while a pipeline is being built writes its
# vs/ps hashes to that file; at the next start draws with those shaders are left out before their pipeline
# is built, so the game goes on without them.
BADSH_MARK = 'bsr-android-badshaders'
BADSH_INC_OLD = '#include <unordered_set>\n'
BADSH_INC_NEW = BADSH_INC_OLD + '#include <atomic>\n#include <csignal>\n#include <fcntl.h>\n#include <unistd.h>\n#include <utility>\n#include <vector> // bsr-android-badshaders\n'
BADSH_FN_OLD = 'std::atomic<u64> g_gow3_compile_ns;\n' # before every use (module builds come first)
BADSH_FN_OLD_V2 = 'const GraphicsPipeline* PipelineCache::GetGraphicsPipeline(const DrawIndirectParams params,\n'
BADSH_FN_NEW = r'''// bsr-android-badshaders: pipelines the driver aborted on (GOW3_BAD_SHADERS_FILE, "vs/ps" hex per line; "h/0"
// for one shader alone: every draw or dispatch with it). Builds in flight are kept in slots, so the abort is
// matched to them from any thread (the driver may abort on a thread of its own).
namespace {
constexpr int kBsrSlots = 64;
std::atomic<u64> g_bsr_slot_vs[kBsrSlots], g_bsr_slot_ps[kBsrSlots];
std::atomic<int> g_bsr_slot_tid[kBsrSlots];
thread_local int t_bsr_slot = -1;
struct sigaction g_bsr_old_abort{};
char g_bsr_bad_path[512];
void BsrBadAbort(int sig);

void BsrHex(char* out, u64 v) {
    static const char hex[] = "0123456789abcdef";
    for (int i = 0; i < 16; ++i) {
        out[i] = hex[(v >> (60 - 4 * i)) & 15];
    }
}

void BsrInstallAbort() {
    struct sigaction cur{};
    sigaction(SIGABRT, nullptr, &cur);
    if (cur.sa_handler == BsrBadAbort) {
        return;
    }
    struct sigaction sa{};
    sa.sa_handler = BsrBadAbort;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGABRT, &sa, &g_bsr_old_abort);
}

void BsrBadAbort(int sig) {
    static const char msg[] = "GPU: the driver aborted building shaders vs/ps ";
    static const char msg_all[] = "GPU: the driver aborted on another thread; builds in flight vs/ps ";
    static const char msg_none[] = "GPU: abort with no shader build in flight (not a shader the driver could not build)\n";
    static const char msg2[] = "GPU: they are left out from the next start (GOW3_BAD_SHADERS_FILE)\n";
    if (g_bsr_bad_path[0]) {
        char lines[kBsrSlots * 34];
        int n = 0;
        bool own = false;
        for (int i = 0; i < kBsrSlots; ++i) {
            const bool mine = i == t_bsr_slot;
            if (g_bsr_slot_tid[i].load() == 0 || (t_bsr_slot >= 0 && !mine)) {
                continue;
            }
            own = own || mine;
            BsrHex(lines + n * 34, g_bsr_slot_vs[i].load());
            lines[n * 34 + 16] = '/';
            BsrHex(lines + n * 34 + 17, g_bsr_slot_ps[i].load());
            lines[n * 34 + 33] = '\n';
            ++n;
        }
        if (n > 0) {
            const int fd = open(g_bsr_bad_path, O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0644);
            if (fd >= 0) {
                [[maybe_unused]] ssize_t w = write(fd, lines, n * 34);
                close(fd);
            }
            [[maybe_unused]] ssize_t w1 = own ? write(2, msg, sizeof(msg) - 1) : write(2, msg_all, sizeof(msg_all) - 1);
            [[maybe_unused]] ssize_t w2 = write(2, lines, n * 34);
            [[maybe_unused]] ssize_t w3 = write(2, msg2, sizeof(msg2) - 1);
        } else {
            [[maybe_unused]] ssize_t w4 = write(2, msg_none, sizeof(msg_none) - 1);
        }
    }
    sigaction(SIGABRT, &g_bsr_old_abort, nullptr);
    raise(sig);
}

const std::vector<std::pair<u64, u64>>& BsrBadShaders() {
    static const std::vector<std::pair<u64, u64>> list = [] {
        std::vector<std::pair<u64, u64>> out;
        const char* f = std::getenv("GOW3_BAD_SHADERS_FILE");
        if (!f || !*f) {
            return out;
        }
        std::snprintf(g_bsr_bad_path, sizeof(g_bsr_bad_path), "%s", f);
        if (FILE* in = std::fopen(f, "r")) {
            char buf[128];
            while (std::fgets(buf, sizeof(buf), in)) {
                const char* slash = std::strchr(buf, '/');
                if (slash) {
                    out.emplace_back(std::strtoull(buf, nullptr, 16), std::strtoull(slash + 1, nullptr, 16));
                }
            }
            std::fclose(in);
        }
        BsrInstallAbort();
        std::printf("GPU: %zu shader pairs the driver could not build are left out (GOW3_BAD_SHADERS_FILE)\n",
                    out.size());
        return out;
    }();
    return list;
}

bool BsrIsBad(u64 vs, u64 ps) {
    for (const auto& [v, p] : BsrBadShaders()) {
        if ((v == vs && p == ps) || (p == 0 && v != 0 && (v == vs || v == ps))) {
            return true;
        }
    }
    return false;
}

template <typename Infos>
u64 BsrStageHash(const Infos& infos, Shader::SwStage stage) {
    const auto* info = infos[static_cast<u32>(stage)];
    return info ? info->pgm_hash : 0;
}

struct BsrBuildMark {
    int slot = -1;
    BsrBuildMark(u64 vs, u64 ps) {
        if (!g_bsr_bad_path[0] || t_bsr_slot >= 0) {
            return;
        }
        BsrInstallAbort(); // again: a handler set later (crash reports) would hide this one
        const int tid = static_cast<int>(gettid());
        for (int i = 0; i < kBsrSlots; ++i) {
            int expected = 0;
            if (g_bsr_slot_tid[i].compare_exchange_strong(expected, -1)) {
                g_bsr_slot_vs[i].store(vs);
                g_bsr_slot_ps[i].store(ps);
                g_bsr_slot_tid[i].store(tid);
                slot = i;
                t_bsr_slot = i;
                break;
            }
        }
    }
    ~BsrBuildMark() {
        if (slot >= 0) {
            t_bsr_slot = -1;
            g_bsr_slot_tid[slot].store(0);
        }
    }
};
} // namespace

''' + BADSH_FN_OLD
BADSH_GFX_OLD = '''        return nullptr;
    }
    const bool bsr_async = AsyncCompilation() && BsrAsyncDraw(sel.regs); // bsr-android-hybridasync
'''
BADSH_GFX_NEW = '''        return nullptr;
    }
    if (const u64 bad_vs = BsrStageHash(sel.infos, Shader::SwStage::Vertex),
        bad_ps = BsrStageHash(sel.infos, Shader::SwStage::Fragment);
        BsrIsBad(bad_vs, bad_ps)) { // bsr-android-badshaders
        static std::vector<std::pair<u64, u64>> logged;
        if (std::ranges::find(logged, std::pair{bad_vs, bad_ps}) == logged.end()) {
            logged.emplace_back(bad_vs, bad_ps);
            std::printf("GPU: left out vs %016llx ps %016llx (the driver could not build them)\\n",
                        (unsigned long long)bad_vs, (unsigned long long)bad_ps);
        }
        return nullptr;
    }
    const bool bsr_async = AsyncCompilation() && BsrAsyncDraw(sel.regs); // bsr-android-hybridasync
'''
BADSH_ASYNC_OLD = '''                PhaseTimer compile{g_gow3_async_ns};
                auto& s = build->selection;
'''
BADSH_ASYNC_NEW = BADSH_ASYNC_OLD + '''                const BsrBuildMark bad_mark{BsrStageHash(s.infos, Shader::SwStage::Vertex),
                                            BsrStageHash(s.infos, Shader::SwStage::Fragment)};
'''
BADSH_SYNC_OLD = '''        GraphicsPipeline::SerializationSupport sdata{};
        it.value() = std::make_unique<GraphicsPipeline>('''
BADSH_SYNC_NEW = '''        GraphicsPipeline::SerializationSupport sdata{};
        const BsrBuildMark bad_mark{BsrStageHash(sel.infos, Shader::SwStage::Vertex),
                                    BsrStageHash(sel.infos, Shader::SwStage::Fragment)};
        it.value() = std::make_unique<GraphicsPipeline>('''
BADSH_CS_OLD = '''    const auto [it, is_new] = compute_pipelines.try_emplace(compute_key);
'''
BADSH_CS_NEW = '''    if (sel.infos[0] && BsrIsBad(sel.infos[0]->pgm_hash, 0)) { // bsr-android-badshaders
        return nullptr;
    }
''' + BADSH_CS_OLD
BADSH_CSB_OLD = '''        ComputePipeline::SerializationSupport sdata{};
        it.value() = std::make_unique<ComputePipeline>('''
BADSH_CSB_NEW = '''        ComputePipeline::SerializationSupport sdata{};
        const BsrBuildMark bad_mark{sel.infos[0] ? sel.infos[0]->pgm_hash : 0, 0};
        it.value() = std::make_unique<ComputePipeline>('''
BADSH_MOD_OLD = '''        auto patch = GetShaderPatch(build->info.pgm_hash, build->info.hw_stage,
                                    build->permutation, "spv");
'''
BADSH_MOD_NEW = BADSH_MOD_OLD + '''        const BsrBuildMark bad_mark{build->info.pgm_hash, 0}; // bsr-android-badshaders: module
'''
BADSH_MOD2_OLD = '''    auto patch = GetShaderPatch(info.pgm_hash, info.hw_stage, perm_idx, "spv");
    const bool is_patched = patch && EmulatorSettings.IsPatchShaders();
'''
BADSH_MOD2_NEW = BADSH_MOD2_OLD + '''    const BsrBuildMark bad_mark{info.pgm_hash, 0}; // bsr-android-badshaders: module
'''
BADSH_RB_OLD = '        export GOW3_NO_16BIT=${GOW3_NO_16BIT:-1} # bsr-android-no16: its compiler panics on 16-bit code\n'
BADSH_RB_NEW = BADSH_RB_OLD + ('        export GOW3_BAD_SHADERS_FILE=${GOW3_BAD_SHADERS_FILE:-$data_root/malisx_bad_shaders.txt} # bsr-android-badshaders\n'
    '        export RUST_BACKTRACE=${RUST_BACKTRACE:-1} # bsr-android-badshaders: where its compiler panics\n'
    '        [ -f "$GOW3_BAD_SHADERS_FILE" ] && echo "GPU: malisx: $(wc -l < "$GOW3_BAD_SHADERS_FILE") shader pairs it cannot build are left out"\n')


# bsr-android-badshaders v1 (no slots): taken back out before v2 goes in, the tree is patched in place
BADSH_V1_CACHE = (
    ('#include <unordered_set>\n',
     '#include <unordered_set>\n#include <csignal>\n#include <fcntl.h>\n#include <unistd.h>\n#include <utility>\n#include <vector> // bsr-android-badshaders\n'),
    ('const GraphicsPipeline* PipelineCache::GetGraphicsPipeline(const DrawIndirectParams params,\n',
     '// bsr-android-badshaders: pipelines the driver aborted on (GOW3_BAD_SHADERS_FILE, "vs/ps" hex per line).\nnamespace {\nthread_local u64 t_bsr_build_vs = 0, t_bsr_build_ps = 0;\nthread_local bool t_bsr_building = false;\nstruct sigaction g_bsr_old_abort{};\nchar g_bsr_bad_path[512];\n\nvoid BsrBadAbort(int sig) {\n    if (t_bsr_building && g_bsr_bad_path[0]) {\n        static const char hex[] = "0123456789abcdef";\n        char line[34];\n        for (int i = 0; i < 16; ++i) {\n            line[i] = hex[(t_bsr_build_vs >> (60 - 4 * i)) & 15];\n            line[17 + i] = hex[(t_bsr_build_ps >> (60 - 4 * i)) & 15];\n        }\n        line[16] = \'/\';\n        line[33] = \'\\n\';\n        const int fd = open(g_bsr_bad_path, O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0644);\n        if (fd >= 0) {\n            [[maybe_unused]] ssize_t w = write(fd, line, sizeof(line));\n            close(fd);\n        }\n        static const char msg[] = "GPU: the driver aborted building shaders vs/ps ";\n        static const char msg2[] = "GPU: they are left out from the next start (GOW3_BAD_SHADERS_FILE)\\n";\n        [[maybe_unused]] ssize_t w1 = write(2, msg, sizeof(msg) - 1);\n        [[maybe_unused]] ssize_t w2 = write(2, line, sizeof(line));\n        [[maybe_unused]] ssize_t w3 = write(2, msg2, sizeof(msg2) - 1);\n    }\n    sigaction(SIGABRT, &g_bsr_old_abort, nullptr);\n    raise(sig);\n}\n\nconst std::vector<std::pair<u64, u64>>& BsrBadShaders() {\n    static const std::vector<std::pair<u64, u64>> list = [] {\n        std::vector<std::pair<u64, u64>> out;\n        const char* f = std::getenv("GOW3_BAD_SHADERS_FILE");\n        if (!f || !*f) {\n            return out;\n        }\n        std::snprintf(g_bsr_bad_path, sizeof(g_bsr_bad_path), "%s", f);\n        if (FILE* in = std::fopen(f, "r")) {\n            char buf[128];\n            while (std::fgets(buf, sizeof(buf), in)) {\n                const char* slash = std::strchr(buf, \'/\');\n                if (slash) {\n                    out.emplace_back(std::strtoull(buf, nullptr, 16), std::strtoull(slash + 1, nullptr, 16));\n                }\n            }\n            std::fclose(in);\n        }\n        struct sigaction sa{};\n        sa.sa_handler = BsrBadAbort;\n        sigemptyset(&sa.sa_mask);\n        sigaction(SIGABRT, &sa, &g_bsr_old_abort);\n        std::printf("GPU: %zu shader pairs the driver could not build are left out (GOW3_BAD_SHADERS_FILE)\\n",\n                    out.size());\n        return out;\n    }();\n    return list;\n}\n\nbool BsrIsBad(u64 vs, u64 ps) {\n    for (const auto& [v, p] : BsrBadShaders()) {\n        if (v == vs && p == ps) {\n            return true;\n        }\n    }\n    return false;\n}\n\ntemplate <typename Infos>\nu64 BsrStageHash(const Infos& infos, Shader::SwStage stage) {\n    const auto* info = infos[static_cast<u32>(stage)];\n    return info ? info->pgm_hash : 0;\n}\n\nstruct BsrBuildMark {\n    BsrBuildMark(u64 vs, u64 ps) {\n        t_bsr_build_vs = vs;\n        t_bsr_build_ps = ps;\n        t_bsr_building = true;\n    }\n    ~BsrBuildMark() {\n        t_bsr_building = false;\n    }\n};\n} // namespace\n\nconst GraphicsPipeline* PipelineCache::GetGraphicsPipeline(const DrawIndirectParams params,\n'),
    ('        return nullptr;\n    }\n    const bool bsr_async = AsyncCompilation() && BsrAsyncDraw(sel.regs); // bsr-android-hybridasync\n',
     '        return nullptr;\n    }\n    if (const u64 bad_vs = BsrStageHash(sel.infos, Shader::SwStage::Vertex),\n        bad_ps = BsrStageHash(sel.infos, Shader::SwStage::Fragment);\n        BsrIsBad(bad_vs, bad_ps)) { // bsr-android-badshaders\n        static std::vector<std::pair<u64, u64>> logged;\n        if (std::ranges::find(logged, std::pair{bad_vs, bad_ps}) == logged.end()) {\n            logged.emplace_back(bad_vs, bad_ps);\n            std::printf("GPU: left out vs %016llx ps %016llx (the driver could not build them)\\n",\n                        (unsigned long long)bad_vs, (unsigned long long)bad_ps);\n        }\n        return nullptr;\n    }\n    const bool bsr_async = AsyncCompilation() && BsrAsyncDraw(sel.regs); // bsr-android-hybridasync\n'),
    ('                PhaseTimer compile{g_gow3_async_ns};\n                auto& s = build->selection;\n',
     '                PhaseTimer compile{g_gow3_async_ns};\n                auto& s = build->selection;\n                const BsrBuildMark bad_mark{BsrStageHash(s.infos, Shader::SwStage::Vertex),\n                                            BsrStageHash(s.infos, Shader::SwStage::Fragment)};\n'),
    ('        GraphicsPipeline::SerializationSupport sdata{};\n        it.value() = std::make_unique<GraphicsPipeline>(',
     '        GraphicsPipeline::SerializationSupport sdata{};\n        const BsrBuildMark bad_mark{BsrStageHash(sel.infos, Shader::SwStage::Vertex),\n                                    BsrStageHash(sel.infos, Shader::SwStage::Fragment)};\n        it.value() = std::make_unique<GraphicsPipeline>('),
    ('    const auto [it, is_new] = compute_pipelines.try_emplace(compute_key);\n',
     '    if (sel.infos[0] && BsrIsBad(sel.infos[0]->pgm_hash, 0)) { // bsr-android-badshaders\n        return nullptr;\n    }\n    const auto [it, is_new] = compute_pipelines.try_emplace(compute_key);\n'),
    ('        ComputePipeline::SerializationSupport sdata{};\n        it.value() = std::make_unique<ComputePipeline>(',
     '        ComputePipeline::SerializationSupport sdata{};\n        const BsrBuildMark bad_mark{sel.infos[0] ? sel.infos[0]->pgm_hash : 0, 0};\n        it.value() = std::make_unique<ComputePipeline>('),
)
BADSH_V1_RB = ('        export GOW3_NO_16BIT=${GOW3_NO_16BIT:-1} # bsr-android-no16: its compiler panics on 16-bit code\n',
               '        export GOW3_NO_16BIT=${GOW3_NO_16BIT:-1} # bsr-android-no16: its compiler panics on 16-bit code\n        export GOW3_BAD_SHADERS_FILE=${GOW3_BAD_SHADERS_FILE:-$data_root/malisx_bad_shaders.txt} # bsr-android-badshaders\n        [ -f "$GOW3_BAD_SHADERS_FILE" ] && echo "GPU: malisx: $(wc -l < "$GOW3_BAD_SHADERS_FILE") shader pairs it cannot build are left out"\n')


def badshaders():
    cache = 'gpu/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
    steps = ((cache, ((BADSH_INC_OLD, BADSH_INC_NEW), (BADSH_FN_OLD, BADSH_FN_NEW), (BADSH_GFX_OLD, BADSH_GFX_NEW),
                      (BADSH_ASYNC_OLD, BADSH_ASYNC_NEW), (BADSH_SYNC_OLD, BADSH_SYNC_NEW),
                      (BADSH_CS_OLD, BADSH_CS_NEW), (BADSH_CSB_OLD, BADSH_CSB_NEW),
                      (BADSH_MOD_OLD, BADSH_MOD_NEW), (BADSH_MOD2_OLD, BADSH_MOD2_NEW))),
             ('tools/android/device/run-bionic.sh', ((BADSH_RB_OLD, BADSH_RB_NEW),)))
    for name, pairs in steps:
        path = ROOT / name
        text, crlf = read(path)
        v1 = BADSH_V1_CACHE if name == cache else (BADSH_V1_RB,)
        if BADSH_MARK in text and 'kBsrSlots' not in text and 'RUST_BACKTRACE' not in text:
            for old, new in reversed(v1):
                text = replace_once(text, new, old, f'{name} bad shaders v1 out')
            print(f'{name}: first version of the driver-bad shaders taken out')
        start = text.find('// bsr-android-badshaders: pipelines the driver aborted on')
        use = text.find('BsrBuildMark bad_mark')
        if name == cache and start > use >= 0:
            # first v2: the helpers came after their first use (vk_pipeline_cache.cpp:649 unknown type BsrBuildMark)
            end = text.index('} // namespace\n\n' + BADSH_FN_OLD_V2, start) + len('} // namespace\n\n')
            block = text[start:end]
            text = text[:start] + text[end:]
            text = replace_once(text, BADSH_FN_OLD, block + BADSH_FN_OLD, f'{name} bad shaders helpers up')
            write(path, text, crlf)
            print(f'{name}: driver-bad shader helpers moved before their first use')
            continue
        if BADSH_MARK in text:
            print(f'{name} (driver-bad shaders): already patched')
            continue
        for old, new in pairs:
            text = replace_once(text, old, new, f'{name} bad shaders')
        write(path, text, crlf)
        print(f'{name}: patched (shaders the driver aborts on are learnt and left out)')


# ---- bsr-android-baddraws: the abort can come while a draw is recorded, not while a pipeline is built ----
# With bsr-android-badshaders the log said "abort with no shader build in flight" (Seeker, malisx2, 2026-12-12):
# Mesa's Mali drivers build some shaders at draw time (blend shaders, for blend states and formats the hardware
# cannot do itself), and those use 16-bit math. The draw being recorded is noted, and on such an abort its vs/ps
# go to GOW3_BAD_SHADERS_FILE like a pipeline's: at the next start that draw is left out.
BADDRAW_MARK = 'bsr-android-baddraws'
BADDRAW_DECL_OLD = 'void BsrBadAbort(int sig);\n'
BADDRAW_DECL_NEW = BADDRAW_DECL_OLD + '''std::atomic<u64> g_bsr_draw_vs{0}, g_bsr_draw_ps{0}; // bsr-android-baddraws: the draw being recorded
std::atomic<int> g_bsr_draw_tid{0};

void BsrDec(char* out, int& n, int v) { // a thread id for the log, without printf in a signal handler
    char tmp[12];
    int k = 0;
    do {
        tmp[k++] = char('0' + v % 10);
        v /= 10;
    } while (v > 0 && k < 11);
    while (k > 0) {
        out[n++] = tmp[--k];
    }
}
'''
BADDRAW_NONE_OLD = '''        } else {
            [[maybe_unused]] ssize_t w4 = write(2, msg_none, sizeof(msg_none) - 1);
        }
'''
BADDRAW_NONE_NEW = '''        } else if (g_bsr_draw_tid.load() != 0) { // bsr-android-baddraws
            char line[34];
            BsrHex(line, g_bsr_draw_vs.load());
            line[16] = '/';
            BsrHex(line + 17, g_bsr_draw_ps.load());
            line[33] = '\\n';
            const int fd = open(g_bsr_bad_path, O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0644);
            if (fd >= 0) {
                [[maybe_unused]] ssize_t w = write(fd, line, sizeof(line));
                close(fd);
            }
            char who[96];
            int n2 = 0;
            const char* a = "GPU: (abort on thread ";
            while (*a) who[n2++] = *a++;
            BsrDec(who, n2, static_cast<int>(gettid()));
            const char* b = ", draws recorded on ";
            while (*b) who[n2++] = *b++;
            BsrDec(who, n2, g_bsr_draw_tid.load());
            who[n2++] = ')';
            who[n2++] = '\\n';
            static const char msg_draw[] = "GPU: the driver aborted while a draw was recorded, vs/ps ";
            [[maybe_unused]] ssize_t w5 = write(2, msg_draw, sizeof(msg_draw) - 1);
            [[maybe_unused]] ssize_t w6 = write(2, line, sizeof(line));
            [[maybe_unused]] ssize_t w7 = write(2, who, n2);
            [[maybe_unused]] ssize_t w8 = write(2, msg2, sizeof(msg2) - 1);
        } else {
            [[maybe_unused]] ssize_t w4 = write(2, msg_none, sizeof(msg_none) - 1);
        }
'''
BADDRAW_FN_OLD = '} // namespace\n\nstd::atomic<u64> g_gow3_compile_ns;\n'
BADDRAW_FN_NEW = '''} // namespace

// bsr-android-baddraws: called by the rasterizer for every draw it records (only with GOW3_BAD_SHADERS_FILE).
void BsrNoteDrawShaders(u64 vs, u64 ps) {
    if (!g_bsr_bad_path[0]) {
        return;
    }
    thread_local const int tid = static_cast<int>(gettid());
    g_bsr_draw_vs.store(vs, std::memory_order_relaxed);
    g_bsr_draw_ps.store(ps, std::memory_order_relaxed);
    g_bsr_draw_tid.store(tid, std::memory_order_relaxed);
}

std::atomic<u64> g_gow3_compile_ns;
'''
BADDRAW_RAST_DECL_OLD = 'void Rasterizer::DrawRecord(const GraphicsPipeline* pipeline, const PreparedDraw* used_prepared,\n'
BADDRAW_RAST_DECL_NEW = ('void BsrNoteDrawShaders(u64 vs, u64 ps); // bsr-android-baddraws (vk_pipeline_cache.cpp)\n\n'
                         'static void BsrNoteDraw(const GraphicsPipeline* pipeline) {\n'
                         '    if (pipeline) {\n'
                         '        const auto* ps = pipeline->GetStages()[u32(Shader::SwStage::Fragment)];\n'
                         '        BsrNoteDrawShaders(pipeline->GetStage(Shader::SwStage::Vertex).pgm_hash, ps ? ps->pgm_hash : 0);\n'
                         '    }\n'
                         '}\n\n' + BADDRAW_RAST_DECL_OLD)
BADDRAW_RAST_A_OLD = '''                            bool is_indexed, u32 index_offset, const DrawPredication& pred) {
    if (DrawPipe::OnStageB()) {
'''
BADDRAW_RAST_A_NEW = '''                            bool is_indexed, u32 index_offset, const DrawPredication& pred) {
    BsrNoteDraw(pipeline); // bsr-android-baddraws
    if (DrawPipe::OnStageB()) {
'''
BADDRAW_RAST_B_OLD = '''                                    const IndirectDraw& indirect, const DrawPredication& pred) {
    if (DrawPipe::OnStageB()) {
'''
BADDRAW_RAST_B_NEW = '''                                    const IndirectDraw& indirect, const DrawPredication& pred) {
    BsrNoteDraw(pipeline); // bsr-android-baddraws
    if (DrawPipe::OnStageB()) {
'''


def baddraws():
    steps = (('gpu/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp',
              ((BADDRAW_DECL_OLD, BADDRAW_DECL_NEW), (BADDRAW_NONE_OLD, BADDRAW_NONE_NEW), (BADDRAW_FN_OLD, BADDRAW_FN_NEW))),
             ('gpu/shadps4/video_core/renderer_vulkan/vk_rasterizer.cpp',
              ((BADDRAW_RAST_DECL_OLD, BADDRAW_RAST_DECL_NEW), (BADDRAW_RAST_A_OLD, BADDRAW_RAST_A_NEW),
               (BADDRAW_RAST_B_OLD, BADDRAW_RAST_B_NEW))))
    for name, pairs in steps:
        path = ROOT / name
        text, crlf = read(path)
        if BADDRAW_MARK in text:
            print(f'{name} (driver aborts while drawing): already patched')
            continue
        for old, new in pairs:
            text = replace_once(text, old, new, f'{name} bad draws')
        write(path, text, crlf)
        print(f'{name}: patched (a driver abort while a draw is recorded is learnt too)')


# ---- bsr-android-baddrawps: a draw-time abort is the pixel shader's (its blend shader), not the pair's ----
# Two runs aborted on vs 52aed57b and vs e4bd7f4d with the same ps e1e048d4 (Seeker, malisx2, 2026-12-12): the
# shader the driver builds at draw time comes from the pixel shader and its blend state, so the pixel shader alone
# ("ps/0": every draw with it) is written, not one pair per crash.
BDPS_MARK = 'bsr-android-baddrawps'
BDPS_OLD = '''            BsrHex(line, g_bsr_draw_vs.load());
            line[16] = '/';
            BsrHex(line + 17, g_bsr_draw_ps.load());
'''
BDPS_NEW = '''            const u64 draw_ps = g_bsr_draw_ps.load(); // bsr-android-baddrawps: the pixel shader alone
            BsrHex(line, draw_ps ? draw_ps : g_bsr_draw_vs.load());
            line[16] = '/';
            BsrHex(line + 17, 0);
'''
BDPS_MSG_OLD = '"GPU: the driver aborted while a draw was recorded, vs/ps "'
BDPS_MSG_NEW = '"GPU: the driver aborted while a draw was recorded, its pixel shader (all its draws) "'


def baddrawps():
    name = 'gpu/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
    path = ROOT / name
    text, crlf = read(path)
    if BDPS_MARK in text:
        print(f'{name} (draw-time aborts by pixel shader): already patched')
        return
    text = replace_once(text, BDPS_OLD, BDPS_NEW, f'{name} bad draws by ps')
    text = replace_once(text, BDPS_MSG_OLD, BDPS_MSG_NEW, f'{name} bad draws by ps message')
    write(path, text, crlf)
    print(f'{name}: patched (a draw-time abort leaves out its pixel shader)')


# ---- bsr-android-blendlog: which blend states the draws malisx aborts on have in common ----
# The draws it aborts on (draw-time blend shaders, bsr-android-baddraws) are left out by pixel shader, so effects go
# missing (Seeker, 2026-12-12: ps e1e048d4, e302ac3a, a21b2e9c). With GOW3_BAD_SHADERS_FILE set, each blend state is
# logged once ("GPU: blend ..."; the left-out ones with their vs/ps) to find what the driver cannot do and change
# that instead.
BLOG_MARK = 'bsr-android-blendlog'
BLOG_FN_OLD = 'struct BsrBuildMark {\n'
BLOG_FN_NEW = '''// bsr-android-blendlog: per colour target data/number/export format, CB_BLEND_CONTROL raw, write mask; logic op.
void BsrLogBlend(const char* what, u64 vs, u64 ps, const GraphicsPipelineKey& key) {
    if (!g_bsr_bad_path[0]) {
        return;
    }
    char sig[512];
    int n = 0;
    for (u32 i = 0; i < key.num_color_attachments && i < key.blend_controls.size() && n < 440; ++i) {
        u32 raw = 0;
        std::memcpy(&raw, &key.blend_controls[i], sizeof(raw) < sizeof(key.blend_controls[i]) ? sizeof(raw) : sizeof(key.blend_controls[i]));
        const auto& cb = key.color_buffers[i];
        n += std::snprintf(sig + n, sizeof(sig) - n, " rt%u:df%u nf%u ef%u bc%08x wm%x", i, u32(cb.data_format),
                           u32(cb.num_format), u32(cb.export_format), raw, u32(key.write_masks[i]));
    }
    std::snprintf(sig + n, sizeof(sig) - n, " lop%u", u32(key.logic_op));
    static std::mutex mutex;
    static std::unordered_set<std::string> seen;
    std::scoped_lock lock{mutex};
    const bool left_out = std::strcmp(what, "built") != 0;
    if (!seen.insert(left_out ? std::string(what) + sig + std::to_string(ps) : std::string(sig)).second) {
        return;
    }
    std::printf("GPU: blend %s vs %016llx ps %016llx:%s\\n", what, (unsigned long long)vs, (unsigned long long)ps, sig);
}

''' + BLOG_FN_OLD
BLOG_ASYNC_OLD = '''                const BsrBuildMark bad_mark{BsrStageHash(s.infos, Shader::SwStage::Vertex),
                                            BsrStageHash(s.infos, Shader::SwStage::Fragment)};
'''
BLOG_ASYNC_NEW = BLOG_ASYNC_OLD + '''                BsrLogBlend("built", BsrStageHash(s.infos, Shader::SwStage::Vertex),
                            BsrStageHash(s.infos, Shader::SwStage::Fragment), s.graphics_key); // bsr-android-blendlog
'''
BLOG_SYNC_OLD = '''        const BsrBuildMark bad_mark{BsrStageHash(sel.infos, Shader::SwStage::Vertex),
                                    BsrStageHash(sel.infos, Shader::SwStage::Fragment)};
'''
BLOG_SYNC_NEW = BLOG_SYNC_OLD + '''        BsrLogBlend("built", BsrStageHash(sel.infos, Shader::SwStage::Vertex),
                    BsrStageHash(sel.infos, Shader::SwStage::Fragment), sel.graphics_key); // bsr-android-blendlog
'''
BLOG_SKIP_OLD = '            logged.emplace_back(bad_vs, bad_ps);\n'
BLOG_SKIP_NEW = BLOG_SKIP_OLD + '            BsrLogBlend("left out", bad_vs, bad_ps, sel.graphics_key); // bsr-android-blendlog\n'


def blendlog():
    name = 'gpu/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
    path = ROOT / name
    text, crlf = read(path)
    if BLOG_MARK in text:
        print(f'{name} (blend log): already patched')
        return
    for old, new in ((BLOG_FN_OLD, BLOG_FN_NEW), (BLOG_ASYNC_OLD, BLOG_ASYNC_NEW), (BLOG_SYNC_OLD, BLOG_SYNC_NEW),
                     (BLOG_SKIP_OLD, BLOG_SKIP_NEW)):
        text = replace_once(text, old, new, f'{name} blend log')
    write(path, text, crlf)
    print(f'{name}: patched (blend states logged for malisx)')


# ---- bsr-android-spvdump: the SPIR-V of every shader, to find what malisx's compiler cannot encode ----
# The blend log showed the draws malisx aborts on have blending off (bc00000000) or a blend other draws use fine
# (Seeker, 2026-12-12): not blend shaders, the pixel shaders themselves, compiled late by the driver. With
# GOW3_SPV_DUMP_DIR set (KEY=value in gow3data/bsr.env), every SPIR-V module is written there to compare the
# shaders it aborts on with the others.
SPVD_MARK = 'bsr-android-spvdump'
SPVD_OLD = '''    if (!EmulatorSettings.IsDumpShaders()) {
        return;
    }

    using namespace Common::FS;
    const auto dump_dir = GetUserPath(PathType::ShaderDir) / "dumps";
'''
SPVD_NEW = '''    using namespace Common::FS;
    const char* spv_dir = ext == "spv" ? std::getenv("GOW3_SPV_DUMP_DIR") : nullptr; // bsr-android-spvdump
    if (!EmulatorSettings.IsDumpShaders() && !(spv_dir && *spv_dir)) {
        return;
    }
    const auto dump_dir = spv_dir && *spv_dir ? std::filesystem::path{spv_dir}
                                              : GetUserPath(PathType::ShaderDir) / "dumps";
'''


def spvdump():
    name = 'gpu/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
    path = ROOT / name
    text, crlf = read(path)
    if SPVD_MARK in text:
        print(f'{name} (SPIR-V dump): already patched')
        return
    text = replace_once(text, SPVD_OLD, SPVD_NEW, f'{name} spv dump')
    write(path, text, crlf)
    print(f'{name}: patched (GOW3_SPV_DUMP_DIR writes every SPIR-V module)')


# ---- bsr-android-fragscale: the FragCoord rescale without 16-bit extracts (malisx's compiler panics on them) ----
# The pixel shaders malisx aborts on ("encode_v9.rs: Unsupported lanes2 value") all read FragCoord.xy, which the
# rescale to the native 1920x1080 space turns into float(packed & 0xffff) and float(packed >> 16): Mesa makes those
# 16-bit extracts (half-register lanes) and malisx's kraid cannot encode them in its u2f (Seeker, 2026-12-12, SPIR-V
# dump: every such shader, none of the others). Width as packed & 0x7fff (no extract pattern, sizes stay under
# 32768) and height as floor(float(packed) / 65536) (exact while the width is 8..65527), same values everywhere.
FSC_MARK = 'bsr-android-fragscale'
FSC_OLD = '''        const Id dimension = comp == 0
            ? ctx.OpBitwiseAnd(ctx.U32[1], packed, ctx.ConstU32(65535u))
            : ctx.OpShiftRightLogical(ctx.U32[1], packed, ctx.ConstU32(16u));
'''
FSC_NEW = '''        // bsr-android-fragscale: no 16-bit extracts (iand 0xffff, ushr 16): malisx cannot encode their lanes.
        const Id dimension = comp == 0
            ? ctx.OpBitwiseAnd(ctx.U32[1], packed, ctx.ConstU32(0x7fffu))
            : ctx.OpConvertFToU(ctx.U32[1], ctx.OpFloor(ctx.F32[1],
                  ctx.OpFMul(ctx.F32[1], ctx.OpConvertUToF(ctx.F32[1], packed), ctx.ConstF32(1.0f / 65536.0f))));
'''


def fragscale():
    name = 'gpu/shadps4/shader_recompiler/backend/spirv/emit_spirv_context_get_set.cpp'
    path = ROOT / name
    text, crlf = read(path)
    if FSC_MARK in text:
        print(f'{name} (FragCoord rescale without 16-bit extracts): already patched')
        return
    text = replace_once(text, FSC_OLD, FSC_NEW, f'{name} fragscale')
    write(path, text, crlf)
    print(f'{name}: patched (FragCoord rescale without 16-bit extracts, for malisx)')


# ---- bsr-android-fragscale2 (2026-12-18): still "Unsupported lanes2 value" with fragscale (Pixel 7, malisx2 0.7.1,
# Basara: SPIR-V dump fs e1e048d4 has the fragscale code): u2f(packed & 0x7fff) is a value Mesa can prove fits in 16
# bits, and it still reaches kraid as a half-register lane. No mask at all now: the height comes from float math as
# before (floor(float(packed) / 65536), exact for these sizes), the width is packed - (height << 16), which Mesa
# cannot narrow. Same values as fragscale and as the original iand/ushr.
FSC2_MARK = 'bsr-android-fragscale2'
FSC2_OLD = FSC_NEW
FSC2_NEW = """        // bsr-android-fragscale bsr-android-fragscale2: no 16-bit extracts and no mask: malisx cannot encode the lanes.
        const Id packed_high = ctx.OpConvertFToU(ctx.U32[1], ctx.OpFloor(ctx.F32[1],
            ctx.OpFMul(ctx.F32[1], ctx.OpConvertUToF(ctx.F32[1], packed), ctx.ConstF32(1.0f / 65536.0f))));
        const Id dimension = comp == 0
            ? ctx.OpISub(ctx.U32[1], packed, ctx.OpShiftLeftLogical(ctx.U32[1], packed_high, ctx.ConstU32(16u)))
            : packed_high;
"""


def fragscale2():
    name = 'gpu/shadps4/shader_recompiler/backend/spirv/emit_spirv_context_get_set.cpp'
    path = ROOT / name
    text, crlf = read(path)
    if FSC2_MARK in text:
        print(f'{name} (FragCoord rescale without masks): already patched')
        return
    text = replace_once(text, FSC2_OLD, FSC2_NEW, f'{name} fragscale2')
    write(path, text, crlf)
    print(f'{name}: patched (FragCoord rescale without masks, for malisx)')


# ---- bsr-android-knownbad (2026-12-18): the shaders malisx2's compiler (kraid, 0.7.1) panics on in Basara,
# found one start at a time on the Pixel 7 (G710): "encode_v9.rs: Unsupported lanes2 value", the accumulator of a
# MKVEC.v2i8 its lowering (lower_mkvec_swz.rs) cannot place. A panic kills the process, so each one cost a start; the
# list now starts with them (left out with all their draws), and a new one is still added by badshaders.
KB_MARK = 'bsr-android-knownbad'
KB2_MARK = 'bsr-android-knownbad2'
KB_OLD = '        [ -f "$GOW3_BAD_SHADERS_FILE" ] && echo "GPU: malisx: $(wc -l < "$GOW3_BAD_SHADERS_FILE") shader pairs it cannot build are left out"\n'
KB_NEW = ('        if [ "${GOW3_GAME_TITLE:-}" = CUSA01159 ]; then # bsr-android-knownbad: kraid panics on these (Basara)\n'
          '            for bsr_bad in 00000000e1e048d4 00000000e302ac3a 00000000a9fa2301 00000000a21b2e9c 00000000d0c3d675; do\n'
          '                grep -qs "^$bsr_bad/" "$GOW3_BAD_SHADERS_FILE" || echo "$bsr_bad/0000000000000000" >> "$GOW3_BAD_SHADERS_FILE"\n'
          '            done\n'
          '        fi\n' + KB_OLD)


def knownbad():
    name = 'tools/android/device/run-bionic.sh'
    path = ROOT / name
    text, crlf = read(path)
    old_list = 'for bsr_bad in 00000000e1e048d4 00000000e302ac3a 00000000a9fa2301; do\n'
    list2 = 'for bsr_bad in 00000000e1e048d4 00000000e302ac3a 00000000a9fa2301 00000000a21b2e9c; do\n'
    if KB_MARK in text and list2 in text: # bsr-android-knownbad3: d0c3d675 too
        write(path, text.replace(list2, list2.replace('; do', ' 00000000d0c3d675; do')), crlf)
        print(f'{name}: patched (malisx known bad Basara shaders: d0c3d675 added)')
        return
    if KB_MARK in text and old_list in text: # bsr-android-knownbad2: a21b2e9c too
        write(path, text.replace(old_list, old_list.replace('; do', ' 00000000a21b2e9c 00000000d0c3d675; do')), crlf)
        print(f'{name}: patched (malisx known bad Basara shaders: a21b2e9c added)')
        return
    if KB_MARK in text:
        print(f'{name} (malisx known bad shaders, Basara): already patched')
        return
    text = replace_once(text, KB_OLD, KB_NEW, f'{name} knownbad')
    write(path, text, crlf)
    print(f'{name}: patched (malisx: the known bad Basara shaders listed from the first start)')


def main():
    cpu = ROOT / 'cpu'
    if not (cpu / 'guest_cpu_fex.cpp').exists():
        sys.exit('STOP: run from the dmc_android repo root (cpu/guest_cpu_fex.cpp missing)')
    sources = {
        'recomp_bridge.cpp': B4S / 'runtime/b4s/recomp_bridge.cpp',
        'recomp_bridge.h': B4S / 'runtime/b4s/recomp_bridge.h',
        'recomp_bridge.S': B4S / 'runtime/b4s/recomp_bridge.S',
        'b4s_recomp.h': B4S / 'runtime/recomp/include/b4s_recomp.h',
    }
    for name, path in sources.items():
        if not path.exists():
            sys.exit(f'STOP: {path} missing: clone https://github.com/PotatoRecomp/B4S-Android next to dmc_android')
    out = cpu / 'recomp'
    out.mkdir(exist_ok=True)
    for name, path in sources.items():
        text = path.read_text(encoding='utf-8')
        if name == 'recomp_bridge.cpp':
            text = bridge_source(text)
        (out / name).write_text(text, encoding='utf-8')
    (out / 'b4s_cpu.h').write_text(SHIM, encoding='utf-8')
    (out / 'NOTICE').write_text(NOTICE, encoding='utf-8')
    print('cpu/recomp/: B4S-Android recomp bridge copied (recomp_bridge.cpp/.h/.S, b4s_recomp.h, b4s_cpu.h shim, NOTICE)')
    mali_stock() # b4s-android-malistock
    bc7() # bsr-android-bc7
    no16() # bsr-android-no16
    badshaders() # bsr-android-badshaders
    baddraws() # bsr-android-baddraws
    baddrawps() # bsr-android-baddrawps
    blendlog() # bsr-android-blendlog
    spvdump() # bsr-android-spvdump
    fragscale() # bsr-android-fragscale
    fragscale2() # bsr-android-fragscale2
    knownbad() # bsr-android-knownbad

    path = cpu / 'gow3cpu.cmake'
    text, crlf = read(path)
    if MARK in text:
        print('cpu/gow3cpu.cmake: already patched')
    else:
        write(path, replace_once(text, CMAKE_OLD, CMAKE_NEW, 'gow3cpu.cmake sources'), crlf)
        print('cpu/gow3cpu.cmake: patched (recomp bridge sources)')

    path = cpu / 'guest_cpu_fex.cpp'
    text, crlf = read(path)
    if MARK in text:
        print('cpu/guest_cpu_fex.cpp: already patched')
    else:
        arm64 = ROOT / 'third_party/FEX/FEXCore/include/FEXCore/Utils/ArchHelpers/Arm64.h'
        decl = arm64.read_text(encoding='utf-8', errors='replace') if arm64.exists() else ''
        m = re.search(r'HandleUnalignedAccess\s*\(([^)]*)\)', decl)
        is_jit = bool(m and m.group(1).count(',') >= 4)
        text = replace_once(text, INCLUDE_OLD, INCLUDE_NEW, 'guest_cpu_fex.cpp include')
        text = replace_once(text, GLOBALS_OLD, GLOBALS_NEW, 'guest_cpu_fex.cpp globals')
        text = replace_once(text, FPCR_OLD, FPCR_NEW, 'guest_cpu_fex.cpp host FPCR')
        text = replace_once(text, SYSCALL_OLD, SYSCALL_NEW, 'guest_cpu_fex.cpp HandleSyscall')
        text = replace_once(text, CALL_OLD, CALL_NEW, 'guest_cpu_fex.cpp guest_cpu_call')
        text = replace_once(text, FAULT_OLD, fault_new(is_jit), 'guest_cpu_fex.cpp guest_cpu_handle_fault')
        if text.count(EXTERN_OLD) != 1:
            sys.exit('STOP: guest_cpu_fex.cpp: expected one closing extern "C"')
        text = text.replace(EXTERN_OLD, EXTERN_NEW)
        write(path, text, crlf)
        print('cpu/guest_cpu_fex.cpp: patched (recomp entries, init, unaligned accesses%s, HLE stubs)'
              % ('' if is_jit else ': NOT emulated, this FEX has no IsJIT parameter'))

    text, crlf = read(path)
    if 'bsr-android-recomp-stubs' in text:
        print('cpu/guest_cpu_fex.cpp (stubs below the image): already patched')
    else:
        write(path, replace_once(text, STUBS_OLD, STUBS_NEW, 'guest_cpu_fex.cpp stubs'), crlf)
        print('cpu/guest_cpu_fex.cpp: patched (host stubs below 0x800000000, the image at the recompiled base)')

    path = ROOT / 'tools/android/device/run-bionic.sh'
    text, crlf = read(path)
    if MARK in text:
        print('tools/android/device/run-bionic.sh: already patched')
    else:
        if RUN_OLD not in text:
            sys.exit('STOP: run-bionic.sh: the Basara pacing block is missing (run bsr_android_patch.py first)')
        write(path, replace_once(text, RUN_OLD, RUN_NEW, 'run-bionic.sh recomp'), crlf)
        print('tools/android/device/run-bionic.sh: patched (BSR_RECOMP in bsr.env)')
    # bsr-android-quina: a personal APK (bsr_android_apk.sh with BSR_PERSONAL=1) installs the player's own module at
    # files/quina_b4s/bsr_recomp.so (QuinaRecomp.java); it is used unless bsr.env says BSR_RECOMP=0. Under /data the
    # bridge loads it in place (no copy at every start).
    text, crlf = read(path)
    if 'bsr-android-quina' in text:
        print('tools/android/device/run-bionic.sh (module of the personal APK): already patched')
    else:
        write(path, replace_once(text, QUINA_OLD, QUINA_NEW, 'run-bionic.sh personal module'), crlf)
        print('tools/android/device/run-bionic.sh: patched (files/quina_b4s/bsr_recomp.so of a personal APK)')


if __name__ == '__main__':
    main()
