# External Integrations

## Integration Model

This package is an **orchestrator**, not a service consumer. All "integrations" fall into two categories:

1. **Build-time downloads** of reference C source code from SDO (3GPP, ITU-T) and OSS (GitHub, SourceForge, Mozilla, OSU OSL, mpg123.de) servers, performed by per-codec providers.
2. **Subprocess invocations** of the resulting native binaries (encoders/decoders) cached under `~/.cache/audio-codecs-suite/<codec>/`.

All HTTP downloads go through `niquests` via `src/audio_codecs_suite/setup/providers/_download.py`, which enforces `https://`.

## Codecs Orchestrated (19 total + passthrough)

| Codec | Wrapper | Provider | Standards body |
|-------|---------|----------|----------------|
| AMR-NB | `codecs/amr.py` | `setup/providers/amr.py` | 3GPP TS 26.104 |
| AMR-WB | `codecs/amr_wb.py` | `setup/providers/amr_wb.py` | 3GPP TS 26.204 |
| EVS | `codecs/evs.py` | `setup/providers/evs.py` | 3GPP TS 26.443 |
| IVAS | `codecs/ivas.py` | `setup/providers/ivas.py` | 3GPP TS 26.258 |
| G.718 | `codecs/g718.py` | `setup/providers/g718.py` | ITU-T G.718 |
| G.719 | `codecs/g719.py` | `setup/providers/g719.py` | ITU-T G.719 |
| G.722 | `codecs/g722.py` | `setup/providers/g722.py` | ITU-T G.722 (sippy/libg722) |
| G.722.1 | `codecs/g7221.py` | `setup/providers/g7221.py` | ITU-T G.722.1 |
| G.723.1 | `codecs/g723.py` | `setup/providers/itu_codecs.py` | ITU-T G.723.1 |
| G.726 | `codecs/g726.py` | `setup/providers/itu_codecs.py` | ITU-T G.726 (openitu/STL) |
| G.729 | `codecs/g729.py` | `setup/providers/itu_codecs.py` | ITU-T G.729 |
| G.729.1 | `codecs/g729_1.py` | `setup/providers/itu_codecs.py` | ITU-T G.729.1 |
| LC3 | `codecs/lc3.py` | `setup/providers/lc3.py` | Bluetooth SIG (google/liblc3) |
| LC3plus | `codecs/lc3plus.py` | `setup/providers/lc3plus.py` | ETSI TS 103 634 (arkq/LC3plus) |
| Opus | `codecs/opus.py` | `setup/providers/opus.py` | IETF RFC 6716 (Xiph.org) |
| SBC / mSBC | `codecs/sbc.py` | `setup/providers/sbc.py` | Bluetooth SIG (google/libsbc) |
| MP3 | `codecs/mp3.py` | `setup/providers/mp3.py` | MPEG-1/2 Layer III (LAME + mpg123) |
| Codec2 | `codecs/codec2.py` | `setup/providers/codec2.py` | drowe67/codec2 |
| IMBE | `codecs/imbe.py` | `setup/providers/imbe.py` | g4klx/imbe_vocoder + g4klx/AMBETools |
| (passthrough) | `codecs/passthrough.py` | — | identity codec for testing |

## Source Download Locations

**3GPP — ZIP archives over HTTPS:**

- AMR-NB: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/26104-j00.zip`
- AMR-WB: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/26204-j00.zip`
- EVS: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/26443-j00.zip`
- IVAS: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.258/26258-j20.zip`

**ITU-T — ZIP archives via `dologin` URLs:**

- G.718, G.719, G.722.1, G.723.1, G.729, G.729.1: corresponding `dologin_pub.asp` URLs in each provider.

**GitHub — `git clone`:**

- `https://github.com/openitu/STL.git` — G.726/G.723.1/G.729/G.729.1
- `https://github.com/sippy/libg722.git` — G.722
- `https://github.com/google/liblc3.git` — LC3
- `https://github.com/arkq/LC3plus.git` — LC3plus
- `https://github.com/google/libsbc.git` — SBC
- `https://github.com/drowe67/codec2.git` — Codec2
- `https://github.com/g4klx/imbe_vocoder.git` and `https://github.com/g4klx/AMBETools.git` — IMBE

**Other archives:**

- Opus: `https://ftp.osuosl.org/pub/xiph/releases/opus` plus Mozilla mirror for opus-tools on Windows.
- MP3: LAME from SourceForge, mpg123 from SourceForge + `https://www.mpg123.de/download/win64/...`.

## Build-Time System Dependencies

- C compiler — `gcc` (preferred, including MinGW), `clang`, or MSVC.
- `make` — for autotools / Makefile-based codecs (3GPP/ITU-T).
- `cmake` — for CMake-based codecs (LC3, LC3plus, libsbc, libg722, codec2).
- `git` — clones GitHub-hosted sources.
- `pkg-config` — shimmed via `_pkgconfig_shim.sh` when needed.

## Network Egress Summary

When a user runs `audio-codecs setup --setup-all`, the package reaches these hosts over HTTPS:

- `www.3gpp.org` — 3GPP reference C sources (4 codecs)
- `www.itu.int` — ITU-T reference C sources (6 codecs)
- `github.com` — git clones for 8 codec repos and the MinGW toolchain
- `ftp.osuosl.org`, `archive.mozilla.org` — Opus releases
- `sourceforge.net`, `www.mpg123.de` — LAME and mpg123 releases

No other network endpoints are contacted at runtime once binaries are cached.
