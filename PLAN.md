# PLAN: Audio Codecs Suite — Standardized Speech Codec Evaluation Toolkit

## Goal

A Python package + CLI that encodes and decodes speech signals using official SDO reference implementations (downloaded/built on demand, never bundled). The primary use case is preparing clean vs. codec-degraded signal pairs for external quality evaluation. Supports batch processing of directories.

## Context

- **Current state:** Greenfield project. No code exists yet.
- **Project root:** `/root/.openclaw/workspace-coder/projects/audio-codecs-suite/`
- **Key principle:** Python code does NOT implement codecs — it orchestrates official SDO reference code/executables, downloaded and built on demand.
- **Key principle:** No quality metrics in this project — that is a separate concern.
- **Key principle:** Reference code/executables are NEVER part of the repository. A `codec setup` mechanism downloads/extracts/builds them into a user-local cache directory.

### Supported Codecs

| # | Codec | SDO | Standard | Bitrates | Sample Rates | Status |
|---|-------|-----|----------|----------|-------------|--------|
| 1 | AMR-NB | 3GPP | TS 26.073 (fixed-point), TS 26.104 (float-point) | 4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2 kbps | 8 kHz | ✅ |
| 2 | AMR-WB | 3GPP | TS 26.173 (fixed-point), TS 26.204 (float-point) | 6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85 kbps | 16 kHz | ✅ |
| 3 | EVS | 3GPP | TS 26.441–26.451 | 5.9–128 kbps | 8, 16, 32, 48 kHz | ✅ |
| 4 | G.722 | ITU-T | G.722 (2009) | 64, 56, 48 kbps | 16 kHz | ✅ |
| 5 | LC3 | ETSI / ISO | TS 103 634 | 16–320 kbps | 8, 16, 32, 48 kHz | ✅ |
| 6 | LC3+ | ETSI / Fraunhofer | (ETSI, not Bluetooth SIG) | 16–320+ kbps | 8, 16, 32, 48 kHz | ✅ |
| 7 | Opus | IETF | RFC 6716 | 6–510 kbps | 8, 12, 16, 24, 48 kHz | ✅ |
| 8 | SBC/mSBC | Bluetooth SIG | A2DP / HFP 1.7 | 128–512 kbps | 16, 32, 44.1, 48 kHz | ✅ |
| 9 | G.723.1 | ITU-T | G.723.1 (2006) | 5.3, 6.3 kbps | 8 kHz | ✅ |
| 10 | G.726 | ITU-T | G.726 (1990) | 16, 24, 32, 40 kbps | 8 kHz | ✅ |
| 11 | G.729 | ITU-T | G.729 Annex B | 8 kbps | 8 kHz | ✅ |
| 12 | G.729.1 | ITU-T | G.729.1 (2008) | 8–32 kbps | 8, 16 kHz | ✅ |
| 13 | Codec2 | freedesktop.org | Codec 2 | 700–3200 bps | 8 kHz | ✅ |
| 14 | IVAS | 3GPP | TS 26.258 v18.2.0 | 5.9–512 kbps | 8, 16, 32, 48 kHz | ✅ |
| 15 | G.722.1 | ITU-T | G.722.1 (2005) + Annex C | 24, 32, 48 kbps | 16, 32 kHz | ✅ |
| 16 | MP3 | ISO/IETF | MPEG-1/2 Layer III | 32–320 kbps | 8–48 kHz | ✅ |
| 17 | Lyra | Google | Lyra v2 | 3.2–9.2 kbps | 16 kHz | 🔧 Bazel |
| 18 | IMBE | TIA/DVSI | TIA-102.BABA-1 (P25) | 7.2 kbps | 8 kHz | ✅ |
| 19 | AMBE | DVSI | AMBE+2 | 2.0–3.6 kbps | 8 kHz | 🔧 No encoder |
| 20 | G.719 | ITU-T | G.719 (2008) | 32–96 kbps | 16, 32, 48 kHz | ❌ Blocked |
| 21 | G.718 | ITU-T | G.718 (2008) + Annex B/C | 8–32 kbps | 8, 16 kHz | ❌ Blocked |

### Reference Implementation Sources

| Codec | Source | URL / Reference | Format | Build Required |
|-------|--------|-----------------|--------|---------------|
| AMR-NB | 3GPP FTP | `3gpp.org/ftp/Specs/archive/26_series/26.104` | ANSI-C source | ✅ compile |
| AMR-WB | 3GPP FTP | `3gpp.org/ftp/Specs/archive/26_series/26.204` | ANSI-C source | ✅ compile |
| EVS | 3GPP FTP | `3gpp.org/ftp/tsg_sa/WG4_CODEC/EVS_Testing/CR26442/` & `CR26443/` | ANSI-C source (encoder + decoder) | ✅ compile |
| G.722 | ITU-T App. IV | `itu.int/rec/T-REC-G.722-200911-S!AppIV/en` | ANSI-C source (STL2009) | ✅ compile |
| LC3 | ETSI / Fraunhofer | `github.com/google/liblc3` (qualified reference) | C source (CMake) | ✅ cmake build |
| LC3+ | ETSI / Fraunhofer | `github.com/Fraunhofer-IIS/LC3plus` or ETSI portal | C source (CMake) | ✅ cmake build |
| IMBE | g4klx/imbe_vocoder | `github.com/g4klx/imbe_vocoder` + `g4klx/AMBETools` | C++ source (Make) | ✅ compile |

> **Note on LC3:** Google's `liblc3` is the qualified reference for Bluetooth SIG LC3. Fraunhofer also provides reference code; both are derived from the ETSI standard (TS 103 634).

> **Note on LC3+:** Defined by ETSI (not Bluetooth SIG — LC3+ is NOT royalty-free and NOT compatible with standard LC3). Fraunhofer provides the reference implementation. Available from ETSI portal (requires account) or via Fraunhofer GitHub mirror.

> **Note on licensing:** All 3GPP reference code is available for evaluation purposes. ITU-T G.722 reference code is freely available. LC3 is royalty-free. LC3+ has licensing terms via Fraunhofer. Each codec's setup should display its license terms before downloading.

### Key Files (planned)

- `src/audio_codecs_suite/cli.py` — Typer CLI entry point
- `src/audio_codecs_suite/core/codec.py` — `CodecProtocol` ABC
- `src/audio_codecs_suite/core/pipeline.py` — Encode/Decode pipeline
- `src/audio_codecs_suite/core/result.py` — `CodecResult` dataclass
- `src/audio_codecs_suite/core/registry.py` — Codec registry
- `src/audio_codecs_suite/io/audio.py` — WAV I/O, sample rate conversion
- `src/audio_codecs_suite/codecs/amr_nb.py` — AMR-NB wrapper
- `src/audio_codecs_suite/codecs/amr_wb.py` — AMR-WB wrapper
- `src/audio_codecs_suite/codecs/evs.py` — EVS wrapper
- `src/audio_codecs_suite/codecs/g722.py` — G.722 wrapper
- `src/audio_codecs_suite/codecs/lc3.py` — LC3 wrapper
- `src/audio_codecs_suite/codecs/lc3_plus.py` — LC3+ wrapper
- `src/audio_codecs_suite/setup/manager.py` — Download/extract/build orchestrator
- `src/audio_codecs_suite/setup/providers.py` — Per-codec download & build recipes
- `src/audio_codecs_suite/config.py` — Paths, cache dir, settings

### Patterns to Follow

- src layout (`src/audio_codecs_suite/`)
- Typer CLI (`typer[rich]`)
- pyproject.toml for metadata, deps, entry points
- uv for dependency management
- Co-located tests: `src/audio_codecs_suite/module_test.py`
- Google-style docstrings, mandatory type hints

### Dependencies

- `numpy` — signal array operations
- `soundfile` or `scipy.io.wavfile` — WAV I/O
- `typer[rich]` — CLI framework
- `pydub` — format conversion helpers (optional)
- External: C compiler (`gcc`/`clang`), `cmake`, `make` — for building reference code

## Phases

### Phase 1: Project Scaffold + Core Architecture

**Deliverable:** Package structure, CLI skeleton, audio I/O, codec protocol, registry, pipeline, and codec setup manager skeleton — tested with a trivial passthrough codec.

- [ ] Initialize project with `uv init`, pyproject.toml, src layout
- [ ] Add dependencies: numpy, soundfile, typer[rich]
- [ ] Create `src/audio_codecs_suite/io/audio.py` — WAV read/write, sample rate validation, mono handling, channel/depth info
- [ ] Create `src/audio_codecs_suite/core/codec.py` — `CodecProtocol` ABC with `encode(input_path, bitrate) -> Path` and `decode(encoded_path) -> Path`
- [ ] Create `src/audio_codecs_suite/core/result.py` — `CodecResult` dataclass (input, output, encoded, codec name, bitrate, sample rate, metadata)
- [ ] Create `src/audio_codecs_suite/core/pipeline.py` — `Pipeline.run(input_path, codec_name, bitrate) -> CodecResult`
- [ ] Create `src/audio_codecs_suite/core/registry.py` — Codec discovery by name, list available
- [ ] Create `src/audio_codecs_suite/config.py` — `CodecConfig` with cache directory, paths
- [ ] Create `src/audio_codecs_suite/exceptions.py` — `CodecError`, `CodecNotInstalledError`, `AudioFormatError`, `BuildError`
- [ ] Create `src/audio_codecs_suite/setup/manager.py` — `SetupManager` that checks cache, downloads, extracts, builds
- [ ] Create test fixtures: small WAV files (8kHz, 16kHz)
- [ ] Write unit tests for I/O, pipeline, registry

### Phase 2: Codec Setup System + AMR-NB

**Deliverable:** The setup system works end-to-end. AMR-NB is the first real codec — download, build, encode, decode.

- [ ] Create `src/audio_codecs_suite/setup/providers.py` — Base `SetupProvider` ABC and `AMRNBProvider`
- [ ] Implement AMR-NB download from 3GPP FTP, build with gcc, produce encoder/decoder executables
- [ ] Create `src/audio_codecs_suite/codecs/amr_nb.py` — subprocess wrapper for AMR-NB encoder/decoder
- [ ] Register AMR-NB in registry
- [ ] Integration test: real WAV → AMR-NB encode → decode → WAV, verify output exists
- [ ] CLI command: `audio-codecs setup amr-nb` — downloads and builds
- [ ] CLI command: `audio-codecs list codecs` — shows AMR-NB with status (installed/not installed)

### Phase 3: AMR-WB + G.722

**Deliverable:** AMR-WB and G.722 codecs fully working.

- [ ] Create `AMRWBProvider` — download from 3GPP, build
- [ ] Create `G722Provider` — download from ITU-T, build (STL2009)
- [ ] Create `src/audio_codecs_suite/codecs/amr_wb.py`
- [ ] Create `src/audio_codecs_suite/codecs/g722.py`
- [ ] Register both in registry
- [ ] Integration tests for both codecs

### Phase 4: EVS

**Deliverable:** EVS codec working at multiple bitrates and sample rates.

- [ ] Create `EVSProvider` — download from 3GPP FTP (CR26442 encoder + CR26443 decoder), build
- [ ] Create `src/audio_codecs_suite/codecs/evs.py` — support multiple bitrates and sample rates (8/16/32/48 kHz)
- [ ] Register in registry
- [ ] Integration tests across bitrates

### Phase 5: LC3 + LC3+

**Deliverable:** LC3 and LC3+ codecs working.

- [ ] Create `LC3Provider` — clone google/liblc3, cmake build, produce encoder/decoder
- [ ] Create `LC3PlusProvider` — clone Fraunhofer LC3plus, cmake build
- [ ] Create `src/audio_codecs_suite/codecs/lc3.py`
- [ ] Create `src/audio_codecs_suite/codecs/lc3_plus.py`
- [ ] Register both in registry
- [ ] Integration tests for both

### Phase 6: CLI Polish + Batch Processing

**Deliverable:** Full CLI with batch mode, rich output, JSON export.

- [ ] `audio-codecs evaluate INPUT.wav --codec evs --bitrate 24` — encode + decode, output pair
- [ ] `audio-codecs evaluate DIR/ --codec amr-nb --bitrate 12.2` — batch mode, process all WAV files
- [ ] `audio-codecs setup --all` — build all codecs
- [ ] `audio-codecs status` — show which codecs are installed
- [ ] Rich output: progress bars, summary tables
- [ ] `--output-dir` flag to control where decoded files land
- [ ] `--format json|csv` export option
- [ ] End-to-end CLI tests

## Validation

- [ ] `uv run audio-codecs setup amr-nb` — downloads, builds, prints success
- [ ] `uv run audio-codecs list codecs` — shows all 6 codecs with install status
- [ ] `uv run audio-codecs evaluate test.wav --codec amr-nb --bitrate 12.2` — produces decoded WAV
- [ ] `uv run audio-codecs evaluate test_dir/ --codec evs --bitrate 24 --output-dir results/` — batch processes all files
- [ ] `uv run pytest --cov=src/audio_codecs_suite --cov-report=term-missing` — 90%+ coverage
- [ ] `uv run ruff check src/ tests/` — no errors
- [ ] `uv build` — produces installable wheel

## Progress

- [x] (2026-04-05 16:55Z) Created initial PLAN.md
- [x] (2026-04-05 17:18Z) Revised PLAN.md v2 — removed metrics, focused on speech codecs, SDO reference only, added batch + setup system
- [x] (2026-04-06) Phase 1 complete: project scaffold, core architecture, passthrough codec, 48 tests
- [x] (2026-04-06) Phase 2 complete: AMR-NB codec working end-to-end, setup system with provider pattern
- [x] (2026-04-06) Codeberg repo created: jr2804/audio-codecs-suite
- [x] (2026-04-07) Added 8 codecs: LC3, Opus, SBC/mSBC, G.723, G.726, G.729, G.729.1, Codec2
- [x] (2026-04-07) Switched to niquests for downloads (SSL cert fix)
- [x] (2026-04-07) ITU-T G.723.1 support with GCC patch
- [x] (2026-04-09) Ruff lint fixes across all modules — 257 tests pass, all checks clean
- [x] (2026-04-09) Fixed EVS CLI args to match 3GPP TS 26.443 reference syntax
- [x] (2026-04-09) Added shared ITU-T build helpers (GCC patch, lowercase rename, compile+link)
- [x] (2026-04-09) All phases 2–5 complete: AMR-WB, EVS, G.722, LC3, LC3+, plus 7 extra codecs

## Decisions

- Decision: No quality metrics in this package / Rationale: Out of scope, metrics are a separate concern / Date: 2026-04-05
- Decision: Only SDO reference code, never third-party implementations / Rationale: Standard conformance requires reference code / Date: 2026-04-05
- Decision: Reference code downloaded/built on demand, never in repo / Rationale: Licensing, repo size, updateability / Date: 2026-04-05
- Decision: Setup manager pattern with per-codec providers / Rationale: Each codec has unique download/build requirements / Date: 2026-04-05
- Decision: Subprocess wrappers for all codecs / Rationale: Clean boundary, reference code is C/C++, no FFI complexity / Date: 2026-04-05
- Decision: Start with AMR-NB as first real codec / Rationale: Simplest build, validates the setup + wrapper pattern end-to-end / Date: 2026-04-05
- Decision: Typer for CLI / Rationale: Type-hint driven, less boilerplate / Date: 2026-04-05
- Decision: Batch processing as core feature / Rationale: Evaluation scenarios typically need many files / Date: 2026-04-05
- Decision: Cache directory for built codecs (default `~/.cache/audio-codecs-suite/`) / Rationale: User-local, survives package updates / Date: 2026-04-05

## Notes

- 3GPP reference code for AMR-NB/WB/EVS is available on 3GPP FTP but may require navigating the spec archive. URLs should be verified during implementation.
- ITU-T G.722 reference is part of STL2009 (Software Tool Library). Available from ITU-T website.
- LC3: Google's liblc3 provides `elc3` encoder and `dlc3` decoder CLIs. This is the Bluetooth-qualified reference.
- LC3+: Fraunhofer's LC3plus is the reference. Note: LC3+ is NOT compatible with standard LC3, and has licensing terms.
- All C reference code needs a C compiler (gcc/clang) and cmake (for LC3/LC3+). The setup manager should check for these prerequisites.
- Some 3GPP reference code may use fixed-point arithmetic — float-point versions exist for most speech codecs.
- EVS has the most complex build (two separate packages: encoder + decoder).

## IVAS Implementation Plan (3GPP TS 26.258)

**Source:** 3GPP TS 26.258 v18.2.0 (`26258-j20.zip` → `26258_IVAS-FL-3_0.zip`, 178 MB, 977 files)
**Build:** GNU Makefile in `c-code/`, produces `IVAS_cod`, `IVAS_dec`, `IVAS_rend`, `ISAR_post_rend`, `IVAS_cod_fmtsw`, `ambi_converter`

### IVAS Audio Formats & Channels

| Format | Encoder Flag | Channels | Notes |
|--------|-------------|----------|-------|
| EVS Mono | *(default)* | 1 | Full EVS interop, 5.9–128 kbps |
| Stereo | `-stereo` | 2 | Stereo/binaural |
| ISM 1–4 | `-ism [+Ch Files]` | 1–4 | Object-based, + metadata CSVs |
| SBA (Ambisonics) | `-sba +/-Order` | 4/9/16 | Order 1→4ch, 2→9ch, 3→16ch |
| MASA | `-masa Ch File` | 1–2 | + metadata `.met` file |
| MC | `-mc InputConf` | 6/8/10/12 | 5.1(6), 7.1(8), 5.1.2(8), 5.1.4(10), 7.1.4(12) |
| ISM-SBA | `-ism_sba` | up to 20 | Object + Scene combined |
| ISM-MASA | `-ism_masa` | up to 6 | Object + MASA combined |

**Max encoder input:** 16 channels (HOA3 / combined)
**Max decoder output:** 16 speakers (custom layouts)
**Decoder output configs:** MONO, STEREO, 5_1, 7_1, 5_1_2, 5_1_4, 7_1_4, FOA, HOA2, HOA3, BINAURAL, BINAURAL_ROOM_IR, BINAURAL_ROOM_REVERB, BINAURAL_SPLIT_CODED, BINAURAL_SPLIT_PCM, EXT

### Bitrates (bps)

- EVS Mono: 5900(VBR), 7200–128000
- AMR-WB IO: 6600–23850
- Stereo: 13200–256000
- ISM (1–4): 13200–512000
- SBA/MASA/MC/ISM-SBA/ISM-MASA: 13200–512000

### Sample Rates: 8, 16, 32, 48 kHz

---

### Phase 1: Provider + EVS-Mono Interop
**Goal:** Download, build, and run IVAS codec in EVS-mono mode (simplest path, validates build).

- [ ] IVAS provider (`setup/providers/ivas.py`): download `26258-j20.zip`, extract inner ZIP, `make` in `c-code/`
- [ ] IVAS codec wrapper (`codecs/ivas.py`): standalone (not SubprocessCodec), EVS-mono encode/decode
- [ ] IVAS options: `IVASEncodeOptions`, `IVASDecodeOptions` (mono subset)
- [ ] Basic tests: provider download+build, mono encode/decode roundtrip
- [ ] Register `ivas` in codec registry

### Phase 2: Multi-Channel Formats (Stereo, MC, SBA)
**Goal:** Support multi-channel interleaved WAV I/O and format-specific encoder flags.

- [ ] Extend I/O layer for multi-channel WAV (interleaved channels)
- [ ] Add `IvasAudioFormat` enum: MONO, STEREO, MC_5_1, MC_7_1, MC_5_1_2, MC_5_1_4, MC_7_1_4, SBA_FOA, SBA_HOA2, SBA_HOA3
- [ ] Extend `IVASEncodeOptions` with `audio_format`, `mc_config`, `sba_order`, `sba_3d`
- [ ] Extend `IVASDecodeOptions` with `output_config`
- [ ] CLI args updated for IVAS format selection
- [ ] Tests for stereo, 5.1, FOA roundtrips

### Phase 3: Object-Based Audio (ISM) with Metadata
**Goal:** Support ISM 1–4 with CSV metadata sidecar files.

- [ ] ISM metadata model: parse/generate ISM CSV files (azimuth, elevation, radius, spread, gain, yaw, pitch, non-diegetic)
- [ ] Extend `IVASEncodeOptions` with `ism_count`, `ism_extended`, `ism_metadata_files`
- [ ] Encoder CLI construction for ISM format
- [ ] Tests with synthetic ISM metadata + multi-object audio

### Phase 4: MASA + Combined Formats (ISM-SBA, ISM-MASA)
**Goal:** Full IVAS format coverage including MASA metadata.

- [ ] MASA metadata model: parse `.met` files
- [ ] MASA encode with metadata sidecar
- [ ] ISM-SBA combined format
- [ ] ISM-MASA combined format
- [ ] Tests for all combined formats

### Phase 5: Decoder Rendering + Binaural Output
**Goal:** Full decoder output rendering capabilities.

- [ ] Binaural rendering with head tracking (quaternion/Euler trajectory files)
- [ ] HRTF filter file support
- [ ] Renderer config file support
- [ ] Room reverb rendering
- [ ] Standalone `IVAS_rend` wrapper for offline rendering
- [ ] Custom loudspeaker layout files

### Phase 6: Format Switching + Utilities
**Goal:** Advanced IVAS features.

- [ ] `IVAS_cod_fmtsw` wrapper (format switching across frames)
- [ ] `ambi_converter` wrapper (Ambisonics convention conversion)
- [ ] `ISAR_post_rend` wrapper (split binaural rendering)
- [ ] RTP/VOIP mode support in decoder
- [ ] DTX/CNG support
- [ ] Full characterization test suite
