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
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command, math_lib_flag
from audio_codecs_suite.setup.providers._git import clone_at_tag

_G722_CLI_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "g722_encoder.h"
#include "g722_decoder.h"

int main(int argc, char *argv[]) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <encode|decode> <input> <output>\n", argv[0]);
        return 1;
    }
    int rate = 64000;
    FILE *fin = fopen(argv[2], "rb");
    if (!fin) { perror("input"); return 1; }
    FILE *fout = fopen(argv[3], "wb");
    if (!fout) { perror("output"); fclose(fin); return 1; }

    if (strcmp(argv[1], "encode") == 0) {
        G722_ENC_CTX *enc = g722_encoder_new(rate, 0);
        if (!enc) { fprintf(stderr, "encoder init failed\n"); return 1; }
        int16_t inbuf[320];
        uint8_t outbuf[640];
        size_t n;
        while ((n = fread(inbuf, sizeof(int16_t), 320, fin)) > 0) {
            int out_n = g722_encode(enc, inbuf, (int)n, outbuf);
            fwrite(outbuf, 1, out_n, fout);
        }
        g722_encoder_destroy(enc);
    } else if (strcmp(argv[1], "decode") == 0) {
        G722_DEC_CTX *dec = g722_decoder_new(rate, 0);
        if (!dec) { fprintf(stderr, "decoder init failed\n"); return 1; }
        uint8_t inbuf[320];
        int16_t outbuf[640];
        size_t n;
        while ((n = fread(inbuf, 1, 320, fin)) > 0) {
            int out_n = g722_decode(dec, inbuf, (int)n, outbuf);
            fwrite(outbuf, sizeof(int16_t), out_n, fout);
        }
        g722_decoder_destroy(dec);
    }
    fclose(fin);
    fclose(fout);
    return 0;
}
"""


@register_provider
class G722Provider(SetupProvider):
    """Download and build the ITU-T G.722 codec via sippy/libg722.

    Source: https://github.com/sippy/libg722

    Builds the libg722 library, then compiles a CLI wrapper
    to produce g722_encoder and g722_decoder executables.
    """

    codec_name = "g722"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.722 (11/1988, confirmed 2012)"
    source_version: ClassVar[str] = "sippy/libg722 v1.2.5"

    SOURCE_URL = "https://github.com/sippy/libg722.git"
    PINNED_TAG: ClassVar[str] = "v1.2.5"

    ENCODER_NAME = "g722_encoder"
    DECODER_NAME = "g722_decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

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

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libg722 and compile the CLI wrapper."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        run_build_command(
            [*make_command(), "-C", str(source_dir)],
            codec_name=self.codec_name,
        )

        cli_c_file = self.build_dir / "g722_cli.c"
        cli_c_file.write_text(_G722_CLI_C)

        compiler = detect_compiler() or "gcc"
        lib_file = source_dir / "libg722.a"
        if not lib_file.is_file():
            raise BuildError(self.codec_name, f"libg722.a not found after build in {source_dir}")

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            out_file = self._bin_dir / exe_name(bin_name)
            run_build_command(
                [
                    compiler,
                    "-O2",
                    "-Wall",
                    f"-I{source_dir}",
                    str(cli_c_file),
                    str(lib_file),
                    *math_lib_flag(),
                    "-o",
                    str(out_file),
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
