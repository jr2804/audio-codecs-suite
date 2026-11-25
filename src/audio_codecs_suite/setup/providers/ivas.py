"""Per-codec download and build recipes — IVAS (Immersive Voice and Audio Services).

Downloads and builds the 3GPP TS 26.258 floating-point C reference implementation.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._itu_helpers import patch_typedef_gcc


@register_provider
class IVASProvider(SetupProvider):
    """Download and build the 3GPP IVAS floating-point reference codec.

    Source: 3GPP TS 26.258 (floating-point C code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.258/

    The IVAS codec is an extension of EVS supporting immersive audio formats:
    mono, stereo, multi-channel (5.1, 7.1, 5.1.2, 5.1.4, 7.1.4),
    Ambisonics/SBA (FOA, HOA2, HOA3), MASA, ISM, and combined formats.

    Encoders: IVAS_cod, IVAS_cod_fmtsw
    Decoders: IVAS_dec
    Renderers: IVAS_rend, ISAR_post_rend
    Utilities: ambi_converter
    """

    codec_name = "ivas"
    standard_version: ClassVar[str] = "3GPP TS 26.258 Rel-18 v18.2.0"
    source_version: ClassVar[str] = "IVAS-FL-3.0 (26258-j20.zip)"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://www.3gpp.org/ftp/Specs/archive/26_series/26.258/26258-j20.zip"

    ENCODER_NAME = "IVAS_cod"
    DECODER_NAME = "IVAS_dec"
    RENDERER_NAME = "IVAS_rend"
    POST_REND_NAME = "ISAR_post_rend"
    ENCODER_FMTSW_NAME = "IVAS_cod_fmtsw"
    AMBI_CONVERTER_NAME = "ambi_converter"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download the IVAS source from 3GPP FTP.

        The outer ZIP contains a DOCX spec + inner ZIP with the C source.
        We extract only the inner ZIP.

        Returns:
            Path to the extracted c-code directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            outer_zip = tmp_dir / "26258-j20.zip"

            download_file(self.SOURCE_URL, outer_zip)

            with zipfile.ZipFile(outer_zip) as zf:
                # Find inner ZIP (e.g. 26258_IVAS-FL-3_0.zip)
                inner_candidates = [n for n in zf.namelist() if n.endswith(".zip") and "IVAS" in n.upper()]
                if not inner_candidates:
                    raise BuildError(
                        self.codec_name,
                        "IVAS source zip not found in archive",
                    )
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_dir)
                inner_zip = tmp_dir / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                safe_extract_zip(zf, source_dir)

        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(
                self.codec_name,
                f"Expected c-code/ dir not found in {source_dir}",
            )

        return c_code_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the IVAS encoder, decoder, and renderer."""
        self._ensure_bin_dir()

        makefile = source_dir / "Makefile"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"Makefile not found in {source_dir}")

        compiler = detect_compiler()

        # Patch typedef.h for GCC/MinGW — the ITU typedef.h has no
        # __GNUC__ branch, so Word16/Word32/Flag types are undefined.
        patch_typedef_gcc(source_dir / "lib_com")

        # Patch renderer.c to define min/max on Windows — the upstream
        # code gates min/max behind #ifndef _WIN32, assuming Windows
        # has them from <windows.h>.  MinGW builds don't include
        # <windows.h>, so we remove the #ifndef guard entirely.
        renderer_c = source_dir / "apps" / "renderer.c"
        if renderer_c.is_file():
            text = renderer_c.read_text()
            old_block = (
                "#ifndef _WIN32\n#define max( a, b ) ( ( ( a ) > ( b ) ) ? ( a ) : ( b ) )\n#define min( a, b ) ( ( ( a ) < ( b ) ) ? ( a ) : ( b ) )\n#endif"
            )
            new_block = "#define max( a, b ) ( ( ( a ) > ( b ) ) ? ( a ) : ( b ) )\n#define min( a, b ) ( ( ( a ) < ( b ) ) ? ( a ) : ( b ) )"
            if old_block in text:
                text = text.replace(old_block, new_block)
                renderer_c.write_text(text)

        # Patch the dependency-file rule for MSYS2/MinGW on Windows.
        # The upstream Makefile uses `cp ... .d .P; sed ... < .d >> .P; rm .d`
        # which races with the Windows filesystem: GCC writes .d, then
        # MSYS2 /usr/bin/cp (from coreutils) cannot find it reliably.
        # Replace with `mv` (atomic) so the dependency conversion works.
        makefile_path = source_dir / "Makefile"
        if makefile_path.is_file() and sys.platform == "win32":
            mf_text = makefile_path.read_text()
            old_rule = "\t@cp $(OBJDIR)/$*.d $(OBJDIR)/$*.P; \\"
            new_rule = "\t@mv $(OBJDIR)/$*.d $(OBJDIR)/$*.P; \\"
            if old_rule in mf_text:
                mf_text = mf_text.replace(old_rule, new_rule)
                makefile_path.write_text(mf_text)

        make_args = [*make_command(), f"CC={compiler}", "OPTIM=2"]
        if sys.platform == "win32":
            # htons/htonl used by g192.c are in ws2_32 (Winsock).
            # Must include -lm too since command-line LDLIBS overrides
            # the Makefile's LDLIBS += -lm.
            make_args.append("LDLIBS=-lm -lws2_32")

        run_build_command(
            make_args,
            codec_name=self.codec_name,
            cwd=source_dir,
            timeout=1800,  # IVAS is very large: 200+ source files
        )

        # Copy all built executables
        exe_names = [
            self.ENCODER_NAME,
            self.DECODER_NAME,
            self.RENDERER_NAME,
            self.POST_REND_NAME,
            self.ENCODER_FMTSW_NAME,
            self.AMBI_CONVERTER_NAME,
        ]
        for bin_name in exe_names:
            src_file = source_dir / exe_name(bin_name)
            if src_file.is_file():
                shutil.move(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        # Verify at least encoder and decoder exist
        for required in (self.ENCODER_NAME, self.DECODER_NAME):
            if not (self._bin_dir / exe_name(required)).is_file():
                raise BuildError(
                    self.codec_name,
                    f"Built executable '{required}' not found",
                )

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "3GPP IVAS Floating-point Reference Implementation\n"
            "Source: TS 26.258\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The IVAS codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )
