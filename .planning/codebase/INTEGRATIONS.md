# External Integrations

**Analysis Date:** 2026-04-10

## APIs & External Services

**HTTP Downloads:**
- niquests library — Used for all codec source code downloads
  - Location: `src/audio_codecs_suite/setup/providers/_download.py`
  - Purpose: Fetch tarballs, zip files from official sources

**Official Standards Sources:**
- 3GPP (3rd Generation Partnership Project) — Reference implementations for AMR, AMR-WB, EVS
- ITU-T (International Telecommunication Union) — G.7xx series codecs
- ETSI (European Telecommunications Standards Institute) — LC3, LC3plus references
- GitHub repositories — LC3, LC3plus, Opus, SBC, Codec2 sources

## Data Storage

**Databases:**
- None — All data stored on local filesystem

**File Storage:**
- Local filesystem only
- Cache directory: `~/.cache/audio-codecs-suite/<codec>/<platform>/bin/`
- Platform-aware subdirectories (e.g., `windows-x86_64`, `linux-aarch64`)
- Temporary files: `~/.cache/audio-codecs-suite/tmp/`

**Caching:**
- No dedicated caching layer
- Codec binaries persist in cache directory after build
- No HTTP caching layer detected

## Authentication & Identity

**Auth Provider:**
- None — No authentication system implemented
- Public codec sources only (no private API access)

## Monitoring & Observability

**Error Tracking:**
- None — No external error tracking service

**Logs:**
- Standard Python logging via typer/rich console output
- No structured logging framework detected
- Build errors captured in `BuildError` exceptions

## CI/CD & Deployment

**Hosting:**
- Local CLI tool — No hosting platform required

**CI Pipeline:**
- `.pre-commit-config.yaml` present — Git hook automation
- No GitHub Actions or other CI configuration detected in repository

## MCP (Model Context Protocol) Integrations

**Configured MCP Servers** (from `opencode.json`):

| Server | Type | Command | Purpose |
|--------|------|---------|---------|
| `grepai` | local | `grepai mcp-serve` | Semantic code search and tracing |
| `cytoscnpy-mcp` | local | `cytoscnpy mcp-server` | Python static analysis and security scanning |

**MCP Configuration:**
```json
{
  "mcp": {
    "grepai": {
      "type": "local",
      "command": ["grepai", "mcp-serve"],
      "enabled": true
    },
    "cytoscnpy-mcp": {
      "type": "local",
      "command": ["cytoscnpy", "mcp-server"],
      "enabled": true
    }
  }
}
```

## Environment Configuration

**Required Environment Variables:**
- None strictly required (all optional with defaults)

**Optional Environment Variables:**
- `XDG_CACHE_HOME` — Override default cache directory location

**Secrets Location:**
- No secrets required for core functionality
- Codec downloads from public sources only

## Webhooks & Callbacks

**Incoming:**
- None — CLI tool with no server component

**Outgoing:**
- None — No webhook notifications

## External Codec Dependencies

**Reference Implementations:**

| Codec | Source Type | Build System | License |
|-------|-------------|--------------|---------|
| AMR | 3GPP download | Custom makefiles | 3GPP |
| AMR-WB | 3GPP download | Custom makefiles | 3GPP |
| Codec2 | GitHub (rowangoddard/codec2) | CMake | LGPL |
| EVS | 3GPP download | Custom makefiles | 3GPP |
| G.722 | ITU-T download | Custom makefiles | ITU-T |
| G.723.1 | ITU-T download | Custom makefiles | ITU-T |
| G.726 | ITU-T download | Custom makefiles | ITU-T |
| G.729 | ITU-T download | Custom makefiles | ITU-T |
| G.729.1 | ITU-T download | Custom makefiles | ITU-T |
| LC3 | GitHub (google/low_complexity_communication_codec) | CMake | Apache 2.0 |
| LC3plus | GitHub (fgnd/low_complexity_communication_codec_plus) | CMake | BSD |
| Opus | GitHub (xiph/opus) | Autotools/CMake | BSD |
| SBC/mSBC | GitHub (bluez/bluez) | Autotools | GPL/LGPL |

## Binary Distribution

**Pre-built Binaries:**
- Not implemented — All codecs built from source
- `download_prebuilt()` method exists as stub in `SetupProvider` base class

**Platform Support:**
- Windows (x86_64, ARM64)
- Linux (x86_64, aarch64, ppc64le, s390x, riscv64, armv7l)
- macOS (x86_64, ARM64)

## File Format Integrations

**Audio Formats:**
- WAV (via soundfile/libsndfile)
- Raw PCM (headerless, explicit parameters required)
- Codec-specific formats (e.g., `.amr`, `.evs`, `.lc3`)

**Resampling:**
- soxr library — High-quality sample rate conversion
- Preserves multi-channel audio (no mono mixdown)

---

*Integration audit: 2026-04-10*
