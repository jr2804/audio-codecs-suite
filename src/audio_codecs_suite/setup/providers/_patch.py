"""Cross-platform unified-diff patch application.

Applies unified diff patches to source files without requiring the
external ``patch`` command (which is unavailable on native Windows).
"""

from __future__ import annotations

from pathlib import Path

from audio_codecs_suite.exceptions import BuildError


def apply_patch(
    patch_file: Path,
    target_dir: Path,
    *,
    codec_name: str,
    strip: int = 1,
) -> None:
    """Apply a unified-diff patch file to files under *target_dir*.

    Args:
        patch_file: Path to the ``.patch`` file (unified diff format).
        target_dir: Root directory to resolve file paths against.
        codec_name: Codec name for error messages.
        strip: Number of leading path components to strip (like ``-p``).

    Raises:
        BuildError: If the patch fails to apply.
    """
    if not patch_file.is_file():
        raise BuildError(codec_name, f"Patch file not found: {patch_file}")

    patch_text = patch_file.read_text(encoding="utf-8")
    hunks = _parse_unified_diff(patch_text)

    for file_path_str, changes in hunks.items():
        parts = Path(file_path_str).parts
        if strip > 0:
            parts = parts[strip:]
        target = target_dir / Path(*parts) if parts else target_dir / file_path_str

        if not target.is_file():
            raise BuildError(codec_name, f"Patch target not found: {target}")

        original = target.read_text(encoding="utf-8")
        patched = original
        for old_text, new_text in changes:
            if old_text not in patched:
                raise BuildError(
                    codec_name,
                    f"Patch hunk failed for {target}: expected text not found (upstream source may have changed)",
                )
            patched = patched.replace(old_text, new_text, 1)

        target.write_text(patched, encoding="utf-8")


def _flush_hunk(
    current_file: str | None,
    old_lines: list[str],
    new_lines: list[str],
    result: dict[str, list[tuple[str, str]]],
) -> None:
    """Flush accumulated hunk lines into result dict."""
    if current_file and old_lines:
        old = "".join(old_lines)
        new = "".join(new_lines)
        if old != new:
            result.setdefault(current_file, []).append((old, new))


def _process_hunk_line(line: str, old_lines: list[str], new_lines: list[str]) -> None:
    """Add a hunk line to the appropriate accumulator."""
    if line.startswith("-"):
        old_lines.append(line[1:])
    elif line.startswith("+"):
        new_lines.append(line[1:])
    elif line.startswith(" "):
        old_lines.append(line[1:])
        new_lines.append(line[1:])


def _parse_unified_diff(text: str) -> dict[str, list[tuple[str, str]]]:
    """Parse a unified diff into {file_path: [(old, new), ...]}."""
    result: dict[str, list[tuple[str, str]]] = {}
    current_file = None
    old_lines: list[str] = []
    new_lines: list[str] = []
    in_hunk = False

    for line in text.split("\n"):
        if line.startswith("--- "):
            continue
        if line.startswith("+++ "):
            _flush_hunk(current_file, old_lines, new_lines, result)
            current_file = line[4:].strip()
            old_lines = []
            new_lines = []
            in_hunk = False
            continue
        if line.startswith("@@"):
            _flush_hunk(current_file, old_lines, new_lines, result)
            old_lines = []
            new_lines = []
            in_hunk = True
            continue
        if in_hunk:
            _process_hunk_line(line, old_lines, new_lines)

    _flush_hunk(current_file, old_lines, new_lines, result)
    return result
