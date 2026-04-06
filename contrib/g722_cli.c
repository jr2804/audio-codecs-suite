/*
 * g722_cli.c — Simple CLI wrapper for libg722 encode/decode.
 *
 * Usage:
 *   g722_encoder <mode> <input.raw> <output.g722>
 *   g722_decoder <mode> <input.g722> <output.raw>
 *
 * Mode: 0 = 48 kbps, 1 = 56 kbps, 2 = 64 kbps
 *
 * Input/output are raw 16-bit signed PCM at 16000 Hz (mono).
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#include "g722_encoder.h"
#include "g722_decoder.h"

#define FRAME_SAMPLES 160  /* 10 ms at 16000 Hz */
#define MAX_G722_BYTES (FRAME_SAMPLES)  /* worst case: 1 byte per sample at 64kbps */

static int do_encode(int mode, const char *infile, const char *outfile) {
    FILE *fin = fopen(infile, "rb");
    if (!fin) {
        fprintf(stderr, "Error: cannot open input file '%s'\n", infile);
        return 1;
    }
    FILE *fout = fopen(outfile, "wb");
    if (!fout) {
        fprintf(stderr, "Error: cannot open output file '%s'\n", outfile);
        fclose(fin);
        return 1;
    }

    /* Map mode to rate: 0=48000, 1=56000, 2=64000 */
    int rates[] = {48000, 56000, 64000};
    int rate = rates[mode];

    G722_ENC_CTX *enc = g722_encoder_new(rate, 0);
    if (!enc) {
        fprintf(stderr, "Error: failed to create G.722 encoder\n");
        fclose(fin);
        fclose(fout);
        return 1;
    }

    int16_t pcm[FRAME_SAMPLES];
    uint8_t g722_data[MAX_G722_BYTES];

    size_t n;
    while ((n = fread(pcm, sizeof(int16_t), FRAME_SAMPLES, fin)) > 0) {
        int out_bytes = g722_encode(enc, pcm, (int)n, g722_data);
        if (out_bytes > 0) {
            fwrite(g722_data, 1, (size_t)out_bytes, fout);
        }
    }

    g722_encoder_destroy(enc);
    fclose(fin);
    fclose(fout);
    return 0;
}

static int do_decode(int mode, const char *infile, const char *outfile) {
    FILE *fin = fopen(infile, "rb");
    if (!fin) {
        fprintf(stderr, "Error: cannot open input file '%s'\n", infile);
        return 1;
    }
    FILE *fout = fopen(outfile, "wb");
    if (!fout) {
        fprintf(stderr, "Error: cannot open output file '%s'\n", outfile);
        fclose(fin);
        return 1;
    }

    /* Map mode to rate: 0=48000, 1=56000, 2=64000 */
    int rates[] = {48000, 56000, 64000};
    int rate = rates[mode];

    G722_DEC_CTX *dec = g722_decoder_new(rate, 0);
    if (!dec) {
        fprintf(stderr, "Error: failed to create G.722 decoder\n");
        fclose(fin);
        fclose(fout);
        return 1;
    }

    /* G.722 produces 2 bits per sample at 64kbps, so bytes_in = samples_out * bits_per_sample / 8 */
    int bytes_per_frame;
    switch (rate) {
        case 48000: bytes_per_frame = FRAME_SAMPLES * 6 / 8; break;  /* 120 bytes */
        case 56000: bytes_per_frame = FRAME_SAMPLES * 7 / 8; break;  /* 140 bytes */
        case 64000: bytes_per_frame = FRAME_SAMPLES * 8 / 8; break;  /* 160 bytes */
        default: bytes_per_frame = FRAME_SAMPLES; break;
    }

    uint8_t g722_data[MAX_G722_BYTES];
    int16_t pcm[FRAME_SAMPLES];

    size_t n;
    while ((n = fread(g722_data, 1, (size_t)bytes_per_frame, fin)) > 0) {
        int out_samples = g722_decode(dec, g722_data, (int)n, pcm);
        if (out_samples > 0) {
            fwrite(pcm, sizeof(int16_t), (size_t)out_samples, fout);
        }
    }

    g722_decoder_destroy(dec);
    fclose(fin);
    fclose(fout);
    return 0;
}

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage:\n");
        fprintf(stderr, "  g722_encoder <mode> <input.raw> <output.g722>\n");
        fprintf(stderr, "  g722_decoder <mode> <input.g722> <output.raw>\n");
        fprintf(stderr, "Mode: 0=48kbps, 1=56kbps, 2=64kbps\n");
        return 1;
    }

    /* Detect encoder vs decoder from executable name */
    const char *progname = argv[0];
    int is_encoder = (strstr(progname, "g722_encoder") != NULL);
    int is_decoder = (strstr(progname, "g722_decoder") != NULL);

    if (!is_encoder && !is_decoder) {
        /* Fallback: use first arg as subcommand */
        if (strcmp(argv[1], "encode") == 0) {
            is_encoder = 1;
            argv++;
            argc--;
        } else if (strcmp(argv[1], "decode") == 0) {
            is_decoder = 1;
            argv++;
            argc--;
        }
    }

    if (argc < 4) {
        fprintf(stderr, "Error: need <mode> <input> <output>\n");
        return 1;
    }

    int mode = atoi(argv[1]);
    if (mode < 0 || mode > 2) {
        fprintf(stderr, "Error: mode must be 0, 1, or 2\n");
        return 1;
    }

    if (is_encoder) {
        return do_encode(mode, argv[2], argv[3]);
    } else if (is_decoder) {
        return do_decode(mode, argv[2], argv[3]);
    } else {
        fprintf(stderr, "Error: rename executable to g722_encoder or g722_decoder\n");
        return 1;
    }
}
