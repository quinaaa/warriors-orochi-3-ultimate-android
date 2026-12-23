# Sources

The Android runtime and launcher are built from these upstream trees plus the changes in `patches/` and the
scripts in this repository. For v0.3.0 (2026-12-23).

| Tree | Upstream | Commit | Changes |
|---|---|---|---|
| `dmc_android` (zFitness/gow3_android with the ports' patches) | https://github.com/zFitness/gow3_android | `046791de0fd4639b0b479afe8fc7ec67e538925d` | patches/dmc_android.diff (as of v0.2.0), then the `*_patch.py` scripts |
| `B4S-Android` (PotatoRecomp / DeZer04): .pkg reader, recompiler bridge | https://github.com/PotatoRecomp/B4S-Android | `6d69a502c2536823ce576d73f96779fcfed3e0d9` | none |

The runtime changes since v0.2.0 are in `dw8_android_patch.py`, `wo3u_wide_patch.py` and `wo3u_cheats_patch.py`;
`wo3u_android_apk.sh` applies them on top of the diff by itself.

Rebuilding: see BUILD.md.
