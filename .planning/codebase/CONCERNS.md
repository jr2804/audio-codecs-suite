# Codebase Concerns

**Analysis Date:** 2026-05-31

## Tech Debt

**Inconsistent subprocess execution path:**
- Issue: A shared `run_codec_command` / `run_build_command` helper exists in `src/audio_codecs_suite/core/runners.py` (lines 11-82), yet several codec wrappers bypass it and inline `subprocess.run(...)` with their own timeout / error handling.
- Files:
  - `src/audio_codecs_suite/codecs/ivas.py:706-722` — private `_run()` duplicates runner logic (timeout=600, manual `TimeoutExpired` translation).
  - `src/audio_codecs_suite/codecs/lc3.py:92` and `src/audio_codecs_suite/codecs/lc3.py:143` — two ad-hoc `subprocess.run` call sites.
  - `src/audio_codecs_suite/codecs/opus.py:155` — ad-hoc `subprocess.run` outside the runner helper.
- Impact: Drift in error messages, timeout policy, and `# noqa: S603` placement; future security/policy changes (e.g. logging, sandboxing) must be applied in 4+ places.
- Fix approach: Migrate IVAS, LC3, and Opus wrappers to call `run_codec_command` so all codec invocations share one chokepoint. Keep the inline `subprocess.run` only for build-time `_download.py` curl fallback.

**Default decode options registered in a hardcoded map:**
- Issue: `_DEFAULT_DECODE_OPTS` in `src/audio_codecs_suite/core/subprocess_codec.py:40-44` lists only `amr`, `amr-wb`, `g722`. All other codecs fall through to a `try: self.DecodeOptions()` constructor probe (`subprocess_codec.py:260-264`).
- Impact: Adding a codec whose `DecodeOptions` requires arguments raises `CodecError` with a generic "No default decode options" message instead of failing at registration time.
- Fix approach: Move default-decode-options to a `ClassVar` on each codec subclass (consistent with `encoder_bin`, `decoder_bin`), eliminate the centralized dict.

**`BaseException` swallowed during decode cleanup:**
- File: `src/audio_codecs_suite/core/subprocess_codec.py:213`
- Issue: `except BaseException:` is used to ensure raw-PCM cleanup; this catches `KeyboardInterrupt` / `SystemExit` and re-raises, but the breadth is broader than needed and bypasses ruff `BLE001` checks.
- Fix approach: Replace with a `try/finally` that performs the `unlink` unconditionally when `raw_pcm_file.is_file()` is True after the call.

**Hardcoded `-lm` patching of upstream Makefile:**
- File: `src/audio_codecs_suite/setup/providers/g719.py:133-138`
- Issue: Build code does an in-place string replacement of `-lm` in the upstream ITU-T Makefile to be platform-aware (relies on the exact token appearing).
- Impact: Silent breakage if upstream rewords / removes the flag in a future release.
- Fix approach: Apply a real patch under `patches/g719-lm-flag.patch` (mirroring the `patches/g723.1-typedef-gcc.patch` model) and use `git apply` / `patch -p0`.

**Codec registration ordering relies on import side effects:**
- File: `src/audio_codecs_suite/codecs/__init__.py:10-29`
- Issue: All 19 codec modules are imported with `# noqa: F401` purely to trigger `_register()` at import time. Failure to import any single module (e.g. missing optional dep, syntax error in one wrapper) breaks the entire registry.
- Impact: One broken codec wrapper makes the whole CLI unusable.
- Fix approach: Wrap each import in `try/except` and log a warning; or convert to entry-point-based discovery via `importlib.metadata`.

## Known Bugs

**mSBC decoding broken in upstream `dsbc`:**
- File: `tests/test_smoke.py:352` (`@pytest.mark.xfail(reason="mSBC encode works but dsbc decoder cannot parse mSBC format")`)
- Symptoms: mSBC encode succeeds but the bluez `dsbc` decoder fails to parse the produced bitstream.
- Trigger: any `mSBC` decode path.
- Workaround: None in code. Test marked xfail; user-facing decode will fail with a `CodecError` exit-code message.

**`g729_1.py` docstring uses `XXXXX` placeholders for bitrate flag:**
- File: `src/audio_codecs_suite/codecs/g729_1.py:25-26`
- Issue: Docstring shows `encoder -rXXXXX input.raw output.g7291` instead of a documented bitrate value.
- Impact: User-facing API doc is unclear.
- Fix approach: Replace with concrete examples (e.g., `-r12000`, `-r32000`) drawn from `supported_bitrates`.

## Security Considerations

**Subprocess invocations use `shell=False` but bandit warnings are blanket-suppressed:**
- Files: `src/audio_codecs_suite/core/runners.py:32`, `src/audio_codecs_suite/core/runners.py:68`, `src/audio_codecs_suite/setup/providers/_download.py:59`, `src/audio_codecs_suite/codecs/opus.py:155`, `src/audio_codecs_suite/codecs/ivas.py:709`, `src/audio_codecs_suite/codecs/lc3.py:92`, `src/audio_codecs_suite/codecs/lc3.py:143`.
- Risk: All call sites use `# noqa: S603` (bandit "subprocess without shell"). The actual usage is safe (no `shell=True`, no string concatenation; arguments are list-typed), but the suppression is global; a future refactor that introduces a user-controlled string into the argv would not re-trigger the lint.
- Current mitigation: Argument lists are constructed from typed dataclass options; no `shell=True` anywhere (`grep "shell=True" src` returns nothing).
- Recommendations: Replace `# noqa: S603` with a comment explaining each callsite is argv-list-only; add a pre-commit guard that fails if `shell=True` ever appears under `src/`.

**No checksum / signature verification of downloaded sources:**
- File: `src/audio_codecs_suite/setup/providers/_download.py` (entire module).
- Risk: ITU-T ZIPs, 3GPP archives, prebuilt mpg123 / opus-tools binaries, ETSI G.722.1 packages are downloaded over HTTPS and unzipped without integrity checks. A compromised CDN / DNS hijack would silently install malicious binaries into `~/.cache/audio-codecs-suite/`.
- Current mitigation: HTTPS-only (`_download.py:29-30` rejects non-HTTPS URLs); `niquests` validates TLS via `certifi`.
- Recommendations: Add per-provider `expected_sha256: ClassVar[str]` and verify against the downloaded bytes before extraction. Particularly important for prebuilt Windows binaries (`mp3.py`, `itu_codecs.py:480`, `g718.py:111`).

**Pre-built Windows binaries downloaded from third-party hosts:**
- Files: `src/audio_codecs_suite/setup/providers/mp3.py:52-77` (mpg123 prebuilt URL), `src/audio_codecs_suite/setup/providers/opus.py:49` (Mozilla archive zip).
- Risk: Supply-chain — these URLs are not under SDO control. If the host is compromised the user runs untrusted code from a path inside their cache.
- Current mitigation: HTTPS only.
- Recommendations: Pin SHA256, prefer building from source on Windows when MSYS2/MinGW is available (already partially done in `mp3.py:81-85`).

**ZIP extraction without path traversal protection:**
- Files: `src/audio_codecs_suite/setup/providers/opus.py:335` (`zf.extractall(...)  # noqa: S202 — controlled build env`), `src/audio_codecs_suite/setup/providers/mp3.py:155` (`zf.extractall(prebuilt_dir)  # noqa: S202`).
- Risk: A malicious ZIP could write outside `prebuilt_dir` via `../` entries (Zip Slip).
- Current mitigation: Comment "controlled build env" — relies on upstream archive being benign.
- Recommendations: Validate each member's `name` against the destination prefix before `extract`, or use `zipfile.ZipFile.extract` with member-by-member normalization.

## Performance Bottlenecks

**Sequential codec build in `setup --all`:**
- File: `src/audio_codecs_suite/setup/manager.py` (`setup_all`).
- Problem: Building 19 codecs serially can take 10–30 minutes; many builds are independent (different source trees) and could run in parallel.
- Cause: `setup_all` iterates providers one by one.
- Improvement path: Use a thread/process pool keyed on provider; respect `build_job_count()` from `setup/platform.py:123`.

**Encode pipeline writes raw PCM to disk:**
- File: `src/audio_codecs_suite/core/subprocess_codec.py:167-174`
- Problem: Every encode round-trips through a temporary `.raw` file; for batch evaluation across 1000s of clips this multiplies disk I/O and wear.
- Cause: Reference codec CLIs only accept file paths, not stdin.
- Improvement path: Use `tempfile.NamedTemporaryFile` on RAM-backed `tmpfs` when available (Linux `/dev/shm`), or pipe via FIFO where the codec supports it (Opus `opusenc -` reads stdin).

## Fragile Areas

**IVAS wrapper is monolithic and bypasses `SubprocessCodec`:**
- File: `src/audio_codecs_suite/codecs/ivas.py` (816 lines).
- Why fragile: Implements its own resampling, format dispatch, metadata handling, renderer wrappers, and subprocess execution outside the shared base class.
- Safe modification: Touch only one format-flag branch at a time; rerun the IVAS-tagged tests in `tests/test_ivas.py` and `tests/test_smoke.py:783-857`.
- Test coverage: Smoke tests exist but only when the IVAS binary is installed — most CI runs skip via `pytest.skip("ivas not installed")`.

**`SetupProvider` plumbing relies on stable upstream archive layouts:**
- Files: ITU-T ZIP source-dir detection in `src/audio_codecs_suite/setup/providers/itu_codecs.py:265, 374`, EVS `c-code/` location in `src/audio_codecs_suite/setup/providers/evs.py:75-85`, AMR/AMR-WB `c-code/` in `src/audio_codecs_suite/setup/providers/amr.py:74-84` and `src/audio_codecs_suite/setup/providers/amr_wb.py:74-84`.
- Why fragile: Each provider greps the extracted tree for a hardcoded subdirectory or filename pattern.
- Safe modification: When upstream releases a new revision, manually inspect the archive layout before bumping URLs.
- Test coverage: Network-dependent build tests are skipped in CI; layout drift would only surface in a real `setup` run.

**Git clones from `HEAD` without commit pinning:**
- Files: `src/audio_codecs_suite/setup/providers/sbc.py:56`, `src/audio_codecs_suite/setup/providers/lc3.py:58`, `src/audio_codecs_suite/setup/providers/lc3plus.py:58`, `src/audio_codecs_suite/setup/providers/g722.py:104`, `src/audio_codecs_suite/setup/providers/codec2.py:61`, `src/audio_codecs_suite/setup/providers/imbe.py:92,98`, `src/audio_codecs_suite/setup/providers/itu_codecs.py:147`.
- Why fragile: All use `git clone --depth 1` against the default branch — no `--branch` or post-clone `git checkout <sha>`. `LC3plusProvider.source_version = "arkq/LC3plus (git HEAD)"` (`lc3plus.py:32`) explicitly admits this.
- Impact: Two users running `audio-codecs setup lc3plus` on different days may get different reference binaries.
- Fix approach: Add `pinned_commit: ClassVar[str]` per provider; clone with `--depth 1 --branch <tag>` or full clone + `git checkout <sha>`.

## Scaling Limits

**Single-process codec execution:**
- Current capacity: One encode/decode at a time per Pipeline instance.
- Limit: For batch evaluations on multi-core hosts, throughput is bounded by serial subprocess spawn.
- Scaling path: `Pipeline` is stateless across input files — `concurrent.futures.ProcessPoolExecutor` over `Pipeline.run` would scale linearly until cache I/O saturates.

## Platform-Specific Concerns

**Windows requires manual MSYS2/MinGW provisioning for several codecs:**
- IMBE: `src/audio_codecs_suite/setup/providers/imbe.py:11-14` — needs `pacman -S mingw-w64-ucrt-x86_64-libsndfile` (winlibs does not ship libsndfile).
- MP3: `src/audio_codecs_suite/setup/providers/mp3.py:85` — error message instructs user to "install LAME and mpg123 via winget/choco/scoop, or set up MSYS2/MinGW".
- G.718, G.719: `src/audio_codecs_suite/setup/providers/g718.py:14, src/audio_codecs_suite/setup/providers/g719.py:35` — MSYS2/MinGW64 required.
- Risk: Hard-to-diagnose build failures for Windows users without a documented bootstrapping recipe in the repo (no `docs/setup.md` Windows section captured here).
- Recommendation: Provide a one-shot MSYS2 package list and reference it from CLI errors.

**Pre-built Windows binary fallback paths add platform-specific code branches:**
- Files: `src/audio_codecs_suite/setup/providers/mp3.py:69-105`, `src/audio_codecs_suite/setup/providers/itu_codecs.py:449-510` (G.729.1 prebuilt `.exe` from ITU ZIP), `src/audio_codecs_suite/setup/providers/g718.py:78-130` (Windows pre-built Part 1).
- Risk: Two parallel codepaths per codec (build-from-source vs prebuilt) doubles the maintenance surface.
- Recommendation: Define a strict precedence (try prebuilt, on failure fall back to source) and unit-test both branches with mocks.

**Brace expansion incompatibility:**
- File: `src/audio_codecs_suite/setup/providers/g718.py:210` — comment "(brace expansion is a bash feature, not available in Windows make)" indicates a Makefile patch was needed.
- Risk: Future ITU-T G.718 / G.719 / G.722.1 source revisions reintroducing brace expansion will fail silently on Windows.

**`os.sched_getaffinity` is Linux-only:**
- File: `src/audio_codecs_suite/setup/platform.py:131-136`
- Mitigation: Already wrapped in `try/except AttributeError`; fallback to `os.cpu_count()` is correct.

## Dependencies at Risk

**`niquests` as primary HTTP client with `curl` fallback:**
- File: `src/audio_codecs_suite/setup/providers/_download.py:32-35`
- Risk: `niquests` is a smaller-community fork of `requests`; if upstream stalls the project loses a key dependency.
- Impact: Users behind proxies / with non-default CA bundles would degrade to the curl path which lacks the same retry / HTTP/2 behavior.
- Migration plan: The `curl` fallback already exists as a safety net. Document `niquests` deprecation policy in pinned-version notes.

**Untagged GitHub source repositories:**
- `https://github.com/sippy/libg722` (G.722 — `g722.py:79` "git HEAD"), `https://github.com/arkq/LC3plus` (LC3+ — `lc3plus.py:32` "git HEAD"), `https://github.com/google/liblc3` (LC3), `https://github.com/g4klx/imbe_vocoder`, `https://github.com/g4klx/AMBETools`, `https://github.com/drowe67/codec2`.
- Risk: Repository deletion, force-push, or breaking API change in upstream `master` cascades into our build.
- Migration plan: Pin to known-good commits (see Fragile Areas above), mirror the tarballs to a stable artifact host as a contingency.

## Missing Critical Features

**Lyra and AMBE not implemented:**
- File: `PLAN.md:35-37` lists Lyra (Bazel) and AMBE (no encoder) as "🔧" status.
- Problem: These codecs are documented as supported in the original plan but have no provider/wrapper modules. `grep "Lyra" src` returns no matches; `AMBE` only appears as part of the IMBE wrapper (g4klx AMBETools used as IMBE CLI, not actual AMBE codec).
- Blocks: Anyone expecting Lyra v2 (Google low-bitrate neural codec) or AMBE+2 (DVSI proprietary) coverage from the suite.
- Note: AMR-NB (`AMR-NB`) per AGENTS.md is referred to as "AMR" in the registered codec — naming inconsistency vs PLAN.md.

**No codec discovery via entry-points:**
- File: `src/audio_codecs_suite/codecs/__init__.py`
- Problem: Third parties cannot register a custom codec without modifying this package. Plugin architecture would let users add proprietary codecs (e.g. internal AMBE+2 implementation) out-of-tree.
- Recommendation: Expose `audio_codecs_suite.codecs` as a Python entry-point group.

## Test Coverage Gaps

**Network/binary-dependent tests skipped when codecs not installed:**
- File: `tests/test_smoke.py:126, 199, 245, 278, 310, 325, 342, 357, 375, 390, 421, 452, 477, 498, 516, 534, 552, 650, 668, 686, 720, 741, 783, 857, 916, 936, 953, 971, 985`
- File: `tests/test_integration.py:118, 153, 164, 184, 194, 211, 220, 232, 242, 253, 264, 275`
- What's not tested: Real encode/decode roundtrips for all 19 codecs — every test starts with `pytest.skip("<codec> not installed")` when the binary is missing.
- Risk: CI runs without `mise run build-all` produce a green result that does not exercise any codec. The 100% coverage requirement (AGENTS.md:17) is satisfied via mock paths, not real reference binaries.
- Priority: High — at least one nightly CI job should run `mise run build-all && mise test`.

**`tests/test_smoke.py:215` codifies skip-bitrate workarounds:**
- Issue: A `_get_skip_bitrates(codec_name)` helper is needed because some bitrate × samplerate combinations are known to fail roundtrip — those failures are not tracked anywhere except the helper.
- Risk: Silent regressions in newly-supported bitrates are masked.
- Fix approach: Convert each skip into an `xfail(reason=...)` with a referenced upstream issue.

## Out-of-Scope Reminders (per AGENTS.md)

**Quality metrics / scoring is not part of this project (AGENTS.md:7).** Do NOT add:
- POLQA, PESQ, ViSQOL, STOI, MOS, or any objective quality estimator.
- Subjective listening test infrastructure.
- Reference comparison utilities ("clean vs degraded" diffing) beyond producing the encoded/decoded files.

If a feature request crosses this boundary, redirect it to a downstream package that consumes the encoded/decoded artifacts produced by `audio-codecs evaluate`.

## Licensing & Patent Concerns of Vendored / Built References

The repository ships **no** SDO C reference code, but the build pipeline downloads patent-encumbered code into the user's cache. Each provider publishes a `license_text()` block; review when distributing built binaries:

- **AMR / AMR-WB / EVS / IVAS** — 3GPP reference code; "may require licensing from the patent holders" (`amr.py:120-122`, `amr_wb.py:120-122`, `evs.py:121-123`, `ivas.py:152-156`). IVAS additionally protected by patents.
- **LC3** — Bluetooth SIG patent pool (`lc3.py:94`).
- **LC3+** — ETSI IPR Policy April 2019; "No patent licence is granted by implication" (`lc3plus.py:98-100`).
- **G.722.1** — Royalty-free license from Polycom (`g7221.py:156`).
- **G.722** — ITU-T standard (`g722.py:147-152`).
- **G.723.1 / G.729 / G.729.1** — ITU-T reference; "Commercial use may require licensing from patent holders" (`itu_codecs.py:312, 413, 552`).
- **G.726** — ITU-T STL under ITU-T GPL (`itu_codecs.py:182-191`).
- **G.718 / G.719** — © ITU-T / Polycom (`g718.py:248-253`, `g719.py:150-154`).
- **IMBE** — DVSI patents; reference is "for evaluation purposes" (`imbe.py:152-163`); CLI tools (`g4klx/AMBETools`) are GPLv2.
- **Opus** — BSD 3-Clause (`opus.py:292-300`) — only fully free of the bunch.
- **MP3** — patents expired (2017); LAME and mpg123 distribution still has historical caveats (`mp3.py:261`).
- **SBC** — bluez (GPLv2 / LGPL).

**Risk:** A user running `audio-codecs setup --all` ends up with patent-encumbered binaries on their machine. Redistribution of those binaries (e.g. baking them into a Docker image) may require licensing.

**Mitigation in code:** `audio-codecs setup --show-licenses` (`cli/commands.py:54-56`) lets users review terms before downloading. Consider making this output **mandatory** on first install (interactive `[y/N]` prompt) for non-Opus / non-MP3 codecs.

## External Build Toolchain Risks

The project depends on host-installed tooling that is **not** verified by `pyproject.toml`:

- **gcc / clang** — required for ITU-T, 3GPP, IVAS, EVS, G.7xx, AMR, AMR-WB, IMBE. Detected via `setup/platform.py:74-88`.
- **make** — required for almost all providers (`required_tools = frozenset({"make"})` on most `SetupProvider` subclasses).
- **cmake** — required for Opus and (optionally) other CMake-based codecs (`opus.py:138`).
- **git** — required for all GitHub-sourced codecs (LC3, LC3+, Opus, SBC, Codec2, IMBE).
- **curl** — fallback downloader (`_download.py:54`). Only used if `niquests` fails.

**Risk:** No single error path warns users about missing toolchain ahead of time. `manager.py:143` raises `BuildError("Prerequisites not met")` at build-time, after the download has already happened.

**Recommendation:** Add an `audio-codecs doctor` command that surveys the environment and reports each missing tool with the install commands for the host OS — covered partially by `mise run status` (AGENTS.md:45) but only for "is the binary built?", not "can I build it?".

---

*Concerns audit: 2026-05-31*
