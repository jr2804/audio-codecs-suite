# IVAS (Immersive Voice and Audio Services)

## Overview

IVAS is the 3GPP immersive audio codec standardized in 2022 (Rel-18, TS 26.258). It extends EVS to support spatial and immersive audio — from mono to full 3D audio with up to 20 channels. IVAS is designed for 5G VoNR, XR (extended reality), conferencing, and immersive media.

IVAS supports 8 audio format families, covering traditional mono/stereo, object-based audio (ISM), scene-based audio (Ambisonics/SBA), metadata-assisted spatial audio (MASA), multi-channel loudspeaker layouts, and combined modes.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | 3GPP TS 26.258 |
| **Release** | Rel-18 (2022) |
| **SDO** | 3GPP |
| **Reference** | <https://www.3gpp.org/ftp/Specs/archive/26_series/26.258/> |

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | ACELP/TCX/MDCT hybrid (inherits EVS core) |
| **Sample rates** | 8, 16, 32, 48 kHz |
| **Frame sizes** | 20 ms |
| **Bitrates** | 5.9–512 kbps (format-dependent) |
| **Channels** | 1–20 (format-dependent) |

## Audio formats

| Format | Description | Channels | Bitrates (kbps) | Metadata |
|--------|-------------|:--------:|-----------------|:--------:|
| **mono** | EVS-compatible mono | 1 | 5.9–128 | No |
| **stereo** | Stereo / binaural | 2 | 13.2–256 | No |
| **ism** | Individual Source Metadata (object-based) | 1–4 | 13.2–512 | **Required** |
| **sba** | Scene-Based Audio (Ambisonics ACN/SN3D) | 4/9/16 (orders 1–3) | 13.2–512 | No |
| **masa** | Metadata-Assisted Spatial Audio | 1–2 | 13.2–512 | **Required** |
| **mc** | Multi-channel loudspeaker | 6/8/10/12 | 13.2–512 | No |
| **ism_sba** | Combined object + scene | 5–20 | 13.2–512 | **Required** |
| **ism_masa** | Combined object + MASA | 2–6 | 13.2–512 | **Required** |

### Multi-channel layouts (MC)

| Config | Layout | Channels |
|--------|--------|:--------:|
| `5_1` | 5.1 surround | 6 |
| `7_1` | 7.1 surround | 8 |
| `5_1_2` | 5.1.2 Dolby Atmos | 8 |
| `5_1_4` | 5.1.4 Dolby Atmos | 10 |
| `7_1_4` | 7.1.4 Dolby Atmos | 12 |

### SBA (Ambisonics) orders

| Order | Name | Channels |
|-------|------|:--------:|
| 1 | FOA (First Order) | 4 |
| 2 | HOA2 (Second Order) | 9 |
| 3 | HOA3 (Third Order) | 16 |

## In this toolkit

### Setup

```bash
audio-codecs setup ivas
```

Downloads `26258-j20.zip` from 3GPP FTP, extracts the inner IVAS source, and builds 6 executables with `make CC=gcc OPTIM=2`:

- `IVAS_cod` — encoder
- `IVAS_dec` — decoder
- `IVAS_rend` — standalone renderer (format conversion)
- `ISAR_post_rend` — ISAR post-renderer (split binaural → full binaural)
- `STI_PKIIGen` — spatial team identity key generator
- `ambi_converter` — Ambisonics convention converter

### CLI

```bash
# Mono (EVS-compatible)
audio-codecs encode input.wav ivas --bitrate 13.2 --audio-format mono
audio-codecs decode input.ivas ivas --output output.wav

# Stereo
audio-codecs encode input.wav ivas --bitrate 64 --audio-format stereo

# SBA (First Order Ambisonics, 4 channels)
audio-codecs encode input.wav ivas --bitrate 128 --audio-format sba --sba-order 1

# Multi-channel 5.1
audio-codecs encode input.wav ivas --bitrate 256 --audio-format mc --mc-config 5_1
```

### Python API

```python
from audio_codecs_suite import IVASCodec, IVASEncodeOptions, IVASDecodeOptions

codec = IVASCodec()

# Mono
result = codec.encode("input.wav", IVASEncodeOptions(bitrate=13.2, audio_format="mono"))

# Stereo
result = codec.encode("stereo.wav", IVASEncodeOptions(bitrate=64.0, audio_format="stereo"))

# SBA (First Order Ambisonics)
result = codec.encode("foa.wav", IVASEncodeOptions(bitrate=128.0, audio_format="sba", sba_order=1))

# MC 5.1
result = codec.encode("surround.wav", IVASEncodeOptions(bitrate=256.0, audio_format="mc", mc_config="5_1"))

# Decode
decoded = codec.decode(result.encoded_path, opts=IVASDecodeOptions(output_config="MONO"))

# Render 5.1 → binaural (no encode/decode)
from audio_codecs_suite.core.options import IvasRenderOptions
rendered = codec.render("surround.wav", IvasRenderOptions(input_format="5_1", output_format="BINAURAL"))

# Convert Ambisonics conventions (ACN-SN3D → ACN-N3D)
from audio_codecs_suite.core.options import IvasAmbiConvertOptions
converted = codec.convert_ambisonics("foa.wav", IvasAmbiConvertOptions(input_convention=0, output_convention=1))
```

### Encode options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `bitrate` | `float` | `13.2` | Target bitrate in kbps |
| `audio_format` | `str` | `"mono"` | Format: `mono`, `stereo`, `ism`, `sba`, `masa`, `mc`, `ism_sba`, `ism_masa` |
| `sample_rate` | `int \| None` | `None` | Override sample rate (auto-detected from input) |
| `dtx` | `bool` | `False` | Discontinuous Transmission |
| `ism_count` | `int` | `1` | Number of ISM objects (1–4) |
| `ism_extended` | `bool` | `False` | Extended metadata (radius, yaw, pitch) |
| `ism_metadata_files` | `list \| None` | `None` | Metadata CSV paths per object |
| `sba_order` | `int` | `1` | Ambisonics order (1=FOA, 2=HOA2, 3=HOA3) |
| `sba_3d` | `bool` | `True` | Full 3D components (True) or 2D planar (False) |
| `masa_channels` | `int` | `1` | MASA transport channels (1 or 2) |
| `masa_metadata_file` | `str \| None` | `None` | MASA metadata file path |
| `mc_config` | `str` | `"5_1"` | Loudspeaker layout: `5_1`, `7_1`, `5_1_2`, `5_1_4`, `7_1_4` |

### Decode options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `output_config` | `str` | `"MONO"` | Output format: MONO, STEREO, 5_1, 7_1, 5_1_2, 5_1_4, 7_1_4, FOA, HOA2, HOA3, BINAURAL, etc. |
| `sample_rate` | `int \| None` | `None` | Override output sample rate |
| `hrtf_file` | `str \| None` | `None` | HRTF filter file for binaural rendering |
| `head_tracking_file` | `str \| None` | `None` | Head rotation trajectory file |
| `delay_compensation` | `bool` | `True` | Decoder delay compensation |

### Utility methods

#### render() — IVAS_rend

Converts between IVAS audio formats without encoding/decoding.

```python
from audio_codecs_suite.core.options import IvasRenderOptions

rendered = codec.render("input.wav", IvasRenderOptions(
    input_format="5_1",
    output_format="BINAURAL",
    hrtf_file="hrtf.bin",
))
```

#### render_isar() — ISAR_post_rend

Converts split binaural (coded or PCM) to full binaural output.

```python
from audio_codecs_suite.core.options import IvasIsarRenderOptions

binaural = codec.render_isar("split.wav", IvasIsarRenderOptions(
    input_format="BINAURAL_SPLIT_PCM",
))
```

#### convert_ambisonics() — ambi_converter

Converts between Ambisonics conventions (ACN-SN3D, ACN-N3D, FuMa-MaxN, FuMa-FuMa, SID-SN3D, SID-N3D).

```python
from audio_codecs_suite.core.options import IvasAmbiConvertOptions

converted = codec.convert_ambisonics("foa.wav", IvasAmbiConvertOptions(
    input_convention=0,   # ACN-SN3D
    output_convention=1,  # ACN-N3D
))
```

### Known quirks

- **Mono decode**: Uses EVS mode (`-evs` flag) internally — the reference code segfaults when using `MONO` OutputConf with EVS-mono bitstreams.
- **Metadata formats**: ISM, MASA, ISM-SBA, ISM-MASA require metadata files for encoding. Functional tests for these formats are skipped pending sample metadata.
- **Bitrate units**: All bitrate values in the Python API are in **kbps** (e.g., 13.2, 64.0, 512.0). The CLI encoder expects bps internally — the wrapper handles conversion.

## License

3GPP reference implementation — provided for evaluation purposes. Subject to patent licensing for commercial deployment.
