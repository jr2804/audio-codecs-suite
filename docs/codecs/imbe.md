# IMBE — Improved Multi-Band Excitation (P25 Vocoder)

## Overview

**IMBE** (Improved Multi-Band Excitation) is a speech coding standard used in
**APCO Project 25 Phase 1** (P25) digital radio systems. It was developed by
Digital Voice Systems Inc. (DVSI) and standardized by the TIA as
**TIA-102.BABA-1**.

IMBE operates at a fixed **7200 bps** with optional forward error correction
(FEC) adding 4400 bps of redundancy (total 11,600 bps channel rate). It is
designed for **narrowband speech** at 8 kHz sample rate, mono only.

| Parameter | Value |
|-----------|-------|
| Standard | TIA-102.BABA-1 |
| Bitrate | 7.2 kbps (fixed) |
| Sample Rate | 8 kHz |
| Channels | Mono (1) |
| Frame Size | 20 ms |
| Frame Bytes | 11 (raw) or 18 (with FEC) |
| Audio Bandwidth | 300–3400 Hz (narrowband) |

## Build & Install

### Prerequisites

- `g++` (C++ compiler)
- `make`
- `libsndfile-dev` (for WAV I/O in CLI tools)

### Quick setup

```bash
audio-codecs setup imbe
```

### Manual build

The IMBE codec is built from two GPLv2 open-source repositories:

1. **[g4klx/imbe_vocoder](https://github.com/g4klx/imbe_vocoder)** — Core IMBE
   encoder/decoder library by Pavel Yazev (based on the TIA reference).
2. **[g4klx/AMBETools](https://github.com/g4klx/AMBETools)** — CLI tools by
   Jonathan Naylor (G4KLX) that wrap the vocoder library.

```bash
# Clone both repos
git clone --depth 1 https://github.com/g4klx/imbe_vocoder.git
git clone --depth 1 https://github.com/g4klx/AMBETools.git

# Build the IMBE static library
cd imbe_vocoder/src/lib
make -j
cd ../../..

# Build the CLI tools (expects imbe_vocoder at ../../imbe_vocoder)
cd AMBETools
make -j
```

This produces:

- `AMBETools/WAV2AMBE/wav2ambe` — encoder (WAV → IMBE bitstream)
- `AMBETools/AMBE2WAV/ambe2wav` — decoder (IMBE bitstream → WAV)
- `AMBETools/AMBE2DVTOOL/ambe2dvtool` — AMBE↔DVTOOL converter (not used)

## Usage

### CLI

```bash
# Encode WAV to IMBE (P25 mode, FEC enabled by default)
audio-codecs encode input.wav imbe

# Encode without FEC (raw 11-byte frames)
audio-codecs encode input.wav imbe --no-fec

# Decode IMBE back to WAV
audio-codecs decode input.imbe imbe --output output.wav
```

### Python API

```python
from audio_codecs_suite.codecs.imbe import IMBECodec
from audio_codecs_suite.core.options import IMBEEncodeOptions, IMBEDecodeOptions

codec = IMBECodec()

# Encode with FEC (default)
encoded = codec.encode("speech.wav", IMBEEncodeOptions(fec=True))

# Decode
decoded = codec.decode(encoded)

# Without FEC
encoded_raw = codec.encode("speech.wav", IMBEEncodeOptions(fec=False))
decoded_raw = codec.decode(encoded_raw, opts=IMBEDecodeOptions(fec=False))
```

## FEC Modes

IMBE supports two frame formats:

| Mode | Frame Size | Description |
|------|-----------|-------------|
| **FEC** (default) | 18 bytes | Hamming (16,11) error correction applied to each frame. More robust against bit errors. |
| **Raw** | 11 bytes | No forward error correction. Lower overhead but no protection. |

The FEC mode uses Hamming codes to protect the most critical bits in each IMBE
frame, providing resilience against channel errors — important in P25 radio
transmissions.

## Technical Notes

### IMBE vs AMBE

- **IMBE** (Improved MBE): Used in P25 Phase 1. Software encode+decode available.
- **AMBE** (Advanced MBE): Used in D-STAR, DMR, NXDN. Patents have expired, but
  no open-source **encoder** currently exists (mbelib provides decode only).
- Both are DVSI proprietary vocoders. The IMBE software implementation by Pavel
  Yazev predates the open-sourcing of the TIA reference code.

### Roundtrip Verification

```bash
# Generate test signal
sox -n test.wav synth 0.5 sine 440

# Encode → decode
wav2ambe -m p25 test.wav encoded.imbe
ambe2wav -m p25 encoded.imbe decoded.wav

# Verify duration matches
soxi decoded.wav
# → Duration: 00:00:00.50 (25 frames × 20ms)
```

### Frame Timing

Each IMBE frame represents **20 ms** of audio. At 8 kHz sample rate, that's
160 samples per frame. A 0.5-second signal produces exactly 25 frames.

## Licensing

- **imbe_vocoder**: GPLv2 — Copyright © Pavel Yazev
- **AMBETools**: GPLv2 — Copyright © Jonathan Naylor G4KLX
- **IMBE patents**: Originally held by DVSI. The underlying IMBE algorithm is
  covered by TIA-102.BABA-1 which has been available for implementation.

> **Note:** This software implementation is provided for educational and
> evaluation purposes. Commercial deployment of IMBE may require additional
> licensing from DVSI.
