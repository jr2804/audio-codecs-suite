"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler


@register_provider
class G722Provider(SetupProvider):
    """Download and build the ITU-T G.722 codec via sippy/libg722.

    Source: https://github.com/sippy/libg722

    Builds the libg722 library, then compiles the contrib CLI wrapper
    (g722_cli.c) to produce g722_encoder and g722_decoder executables.
    """

    codec_name = "g722"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.722 (11/1988, confirmed 2012)"
    source_version: ClassVar[str] = "sippy/libg722 (git HEAD)"

    SOURCE_URL = "https://github.com/sippy/libg722.git"

    ENCODER_NAME = "g722_encoder"
    DECODER_NAME = "g722_decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    # The CLI wrapper source — embedded as a string so the package is self-contained
    _CLI_C_SOURCE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "g722.h"

int main(int argc, char *argv[]) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <encode|decode> <input> <output> [mode]\\n", argv[0]);
        return 1;
    }
    int mode = 2;  /* default: 64 kbps */
    if (argc > 4) mode = atoi(argv[4]);

    FILE *fin = fopen(argv[2], "rb");
    if (!fin) { perror("input"); return 1; }
    FILE *fout = fopen(argv[3], "wb");
    if (!fout) { perror("output"); fclose(fin); return 1; }

    g722_encode_state_t enc;
    g722_decode_state_t dec;

    if (strcmp(argv[1], "encode") == 0) {
        g722_encode_init(&enc, 64000, (mode == 0) ? G722_SAMPLE_RATE_8000 : 0);
        int16_t inbuf[320];
        uint8_t outbuf[320];
        size_t n;
        while ((n = fread(inbuf, sizeof(int16_t), 320, fin)) > 0) {
            int out_n = g722_encode(&enc, outbuf, inbuf, n);
            fwrite(outbuf, 1, out_n, fout);
        }
    } else if (strcmp(argv[1], "decode") == 0) {
        g722_decode_init(&dec, 64000, (mode == 0) ? G722_SAMPLE_RATE_8000 : 0);
        uint8_t inbuf[320];
        int16_t outbuf[320];
        size_t n;
        while ((n = fread(inbuf, 1, 320, fin)) > 0) {
            int out_n = g722_decode(&dec, outbuf, inbuf, n);
            fwrite(outbuf, sizeof(int16_t), out_n, fout);
        }
    }
    fclose(fin);
    fclose(fout);
    return 0;
}
"""

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the libg722 repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        run_build_command(
            ["git", "clone", "--depth", "1", self.SOURCE_URL, str(source_dir)],
            codec_name=self.codec_name,
        )
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libg722 and compile the CLI wrapper."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        # Build libg722 using its Makefile
        run_build_command(
            ["make", "-C", str(source_dir)],
            codec_name=self.codec_name,
        )

        # Write the CLI wrapper source
        cli_c = self.build_dir / "g722_cli.c"
        cli_c.write_text(self._CLI_C_SOURCE)

        # Compile encoder/decoder wrappers linking against libg722
        compiler = detect_compiler() or "gcc"
        lib_path = source_dir / "libg722.a"
        if not lib_path.is_file():
            lib_path = source_dir / "build" / "libg722.a"
        if not lib_path.is_file():
            raise BuildError(self.codec_name, f"libg722.a not found after build in {source_dir}")

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            run_build_command(
                [
                    compiler,
                    "-O2",
                    "-Wall",
                    f"-I{source_dir}",
                    str(cli_c),
                    str(lib_path),
                    "-lm",
                    "-o",
                    str(self._bin_dir / exe_name),
                ],
                codec_name=self.codec_name,
            )

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.722 Wideband Speech Codec\n"
            "Source: sippy/libg722 (MIT License)\n"
            "\n"
            "The G.722 standard is defined by ITU-T. This implementation\n"
            "is open source under the MIT License.\n"
            "\n"
            "See: https://github.com/sippy/libg722\n"
        )
