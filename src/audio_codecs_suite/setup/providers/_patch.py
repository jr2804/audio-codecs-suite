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


def _parse_unified_diff(text: str) -> dict[str, list[tuple[str, str]]]:
    """Parse a unified diff into {file_path: [(old, new), ...]}."""
    result: dict[str, list[tuple[str, str]]] = {}
    current_file = None
    current_old_lines: list[str] = []
    current_new_lines: list[str] = []
    in_hunk = False

    for line in text.split("\n"):
        if line.startswith("--- "):
            continue
        if line.startswith("+++ "):
            # Extract path, removing leading a/ or b/
            path = line[4:].strip()
            current_file = path
            result.setdefault(current_file, [])
            continue
        if line.startswith("@@"):
            # Flush previous hunk
            if in_hunk and current_old_lines and current_file:
                old = "".join(current_old_lines)
                new = "".join(current_new_lines)
                if old != new:
                    result[current_file].append((old, new))
            current_old_lines = []
            current_new_lines = []
            in_hunk = True
            continue
        if in_hunk:
            if line.startswith("-"):
                current_old_lines.append(line[1:])
            elif line.startswith("+"):
                current_new_lines.append(line[1:])
            elif line.startswith(" "):
                current_old_lines.append(line[1:])
                current_new_lines.append(line[1:])
            else:
                # Context line or empty
                pass

    # Flush last hunk
    if in_hunk and current_old_lines and current_file:
        old = "".join(current_old_lines)
        new = "".join(current_new_lines)
        if old != new:
            result[current_file].append((old, new))

    return result
