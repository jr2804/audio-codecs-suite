# Python API

## Core concepts

### Codec protocol

All codecs implement the `Codec` protocol:

```python
from audio_codecs_suite.core.codec import Codec, CodecResult

result: CodecResult = codec.encode(input_path, opts)
decoded: CodecResult = codec.decode(encoded_path, output_path=None, opts=None)
```

### Composable options

Each codec has its own options dataclass. Options are composable via inheritance — each codec only exposes options relevant to it.

```python
from audio_codecs_suite import AMRCodec, AMREncodeOptions

codec = AMRCodec()
result = codec.encode("input.wav", AMREncodeOptions(bitrate=12.2, dtx=False))
```

## Options reference

### AMR

```python
from audio_codecs_suite import AMREncodeOptions, AMRDecodeOptions

# Encode
codec.encode(path, AMREncodeOptions(bitrate=12.2, dtx=False))

# Decode
codec.decode(encoded_path, output_path=None, opts=AMRDecodeOptions())
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `bitrate` | `float` | `12.2` | Bitrate in kbps. Options: 4.75, 5.15, 5.90, 6.70, 7.40, 7.95, 10.2, 12.2 |
| `dtx` | `bool` | `False` | Discontinuous Transmission (silence suppression) |

### AMR-WB

```python
from audio_codecs_suite import AMRWBEncodeOptions, AMRWBDecodeOptions

codec.encode(path, AMRWBEncodeOptions(bitrate=12.65, dtx=True))
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `bitrate` | `float` | `12.65` | Bitrate in kbps. Options: 6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85 |
| `dtx` | `bool` | `False` | Discontinuous Transmission |

### EVS

```python
from audio_codecs_suite import EVSEncodeOptions, EVSDecodeOptions

codec.encode(path, EVSEncodeOptions(
    bitrate=64.0,
    bandwidth="wideband",   # narrowband | wideband | superwideband | fullband
    dtx=False,
    voip=True,
    bitstream_format="header",
))
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `bitrate` | `float` | `64.0` | Bitrate in kbps. Range: 5.9–128 (native), 6.6–23.85 (AMR-WB IO) |
| `bandwidth` | `str` | `"wideband"` | Audio bandwidth: `narrowband`, `wideband`, `superwideband`, `fullband` |
| `dtx` | `bool` | `False` | Discontinuous Transmission |
| `voip` | `bool` | `True` | VoIP mode. False = AMR-WB interoperability mode |
| `bitstream_format` | `str` | `"header"` | `header` or `no-header` |

### G.722

```python
from audio_codecs_suite import G722EncodeOptions, G722DecodeOptions

codec.encode(path, G722EncodeOptions(bitrate=64.0))
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `bitrate` | `float` | `64.0` | Bitrate in kbps. Options: 48, 56, 64 |

### LC3plus

```python
from audio_codecs_suite import LC3PlusEncodeOptions, LC3PlusDecodeOptions

codec.encode(path, LC3PlusEncodeOptions(
    bitrate=64.0,
    bandwidth="wideband",
    sample_rate=16000,
    bitstream_format="wav",
))
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `bitrate` | `float` | `64.0` | Bitrate in kbps. Range: 16–160 |
| `bandwidth` | `str` | `"wideband"` | Audio bandwidth |
| `sample_rate` | `int` | `16000` | Output sample rate (8/16/24/32/44.1/48 kHz) |
| `bitstream_format` | `str` | `"wav"` | `wav` (native) or `raw` |

## Pipeline

For batch processing:

```python
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.config import CodecConfig

config = CodecConfig(cache_dir=Path("/my/cache"))
pipeline = Pipeline(config=config)

results = pipeline.run_batch(
    input_dir=Path("./samples"),
    codec_name="amr",
    bitrate=12.2,
    output_dir=Path("./results"),
    pattern="*.wav",
)

for result in results:
    print(f"{result.input_path.name}: encoded={result.encoded_path}, decoded={result.decoded_path}")
```

## Setup manager

For managing codec installation:

```python
from audio_codecs_suite.setup.manager import SetupManager, SetupAllResult

manager = SetupManager()

# Set up one codec
bin_dir = manager.setup_codec("amr")

# Set up all codecs, continuing on failure
result: SetupAllResult = manager.setup_all()
for name, path in result.succeeded.items():
    print(f"✓ {name}: {path}")
for name, error in result.failed.items():
    print(f"✗ {name}: {error}")

# Check if installed
is_installed = manager.is_codec_installed("amr")

# Get license text
license_text = manager.get_license("amr")
```

## Codec registry

```python
from audio_codecs_suite.core.registry import registry

# List all registered codecs
codecs = registry.list_all()
print(codecs)  # ['amr', 'amr-wb', 'evs', 'g722', 'lc3plus', 'passthrough']

# Check installation status
codecs_with_status = registry.list_all_with_status(config=CodecConfig())
for entry in codecs_with_status:
    print(f"{entry['name']}: installed={entry['installed']}")
```
