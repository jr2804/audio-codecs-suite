# Passthrough — Null Codec

## Overview

Passthrough is not a real codec — it is a utility codec that copies audio files through the pipeline without any encoding or decoding. It exists solely to validate the toolkit's core architecture (registry, pipeline, I/O handling) without requiring any external codec implementations. Passthrough is always "installed" and has zero processing overhead.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | None (file copy) |
| **Sample rates** | Any (8, 16, 32, 48 kHz supported) |
| **Bitrates** | N/A (0 kbps placeholder) |
| **Channels** | 1–999 (pass-through) |
| **Complexity** | None |
| **Latency** | 0 ms |

## In this toolkit

### CLI

```bash
audio-codecs encode input.wav passthrough
audio-codecs decode input.wav passthrough --output output.wav
```

### Python API

```python
from audio_codecs_suite import PassthroughCodec, PassthroughEncodeOptions, PassthroughDecodeOptions

codec = PassthroughCodec()
result = codec.encode("input.wav", PassthroughEncodeOptions(bitrate=0.0))
decoded = codec.decode(result.encoded_path, opts=PassthroughDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Ignored (placeholder) |

### File formats

- **Input**: WAV (any format)
- **Output (encoded)**: Copy of input (`.wav`)
- **Decoded output**: Copy of encoded file (`.wav`)

## License

No external dependencies. Passthrough uses only Python standard library (`shutil`).
