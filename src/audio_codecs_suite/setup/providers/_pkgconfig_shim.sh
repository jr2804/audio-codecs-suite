#!/bin/bash
# Minimal pkg-config shim for building opus-tools.
# Returns correct compiler/linker flags for packages we built in staging.
STAGING="${OPUS_STAGING_DIR:-/nonexistent}"

case "$1" in
  --version)
    echo "0.29.2"
    exit 0
    ;;
  --help)
    echo "pkg-config shim for Opus build"
    exit 0
    ;;
esac

# Parse args
pkg_name=""
cflags=false
libs=false
static=false
modversion=false

for arg in "$@"; do
  case "$arg" in
    --cflags) cflags=true ;;
    --libs) libs=true ;;
    --static) static=true ;;
    --modversion) modversion=true ;;
    --*) ;;
    *) pkg_name="$arg" ;;
  esac
done

case "$pkg_name" in
  opus)
    if $cflags; then echo "-I${STAGING}/include/opus"; fi
    if $libs; then
      if $static; then echo "-L${STAGING}/lib -lopus"; else echo "-L${STAGING}/lib -lopus"; fi
    fi
    if $modversion; then echo "1.6.1"; fi
    [ -d "$STAGING/lib" ]
    exit $?
    ;;
  ogg)
    if $cflags; then echo "-I${STAGING}/include"; fi
    if $libs; then echo "-L${STAGING}/lib -logg"; fi
    if $modversion; then echo "1.3.5"; fi
    exit 0
    ;;
  opusfile)
    if $cflags; then echo "-I${STAGING}/include/opus"; fi
    if $libs; then echo "-L${STAGING}/lib -lopusfile"; fi
    if $modversion; then echo "0.12"; fi
    if [ -f "${STAGING}/lib/libopusfile.so" ] || [ -f "${STAGING}/lib/libopusfile.a" ]; then
      exit 0
    else
      # If not built, just skip - opus-tools can work without opusfile
      exit 1
    fi
    ;;
  libopusenc)
    if $cflags; then echo "-I${STAGING}/include/opus"; fi
    if $libs; then echo "-L${STAGING}/lib -lopusenc"; fi
    if $modversion; then echo "0.2"; fi
    if [ -f "${STAGING}/lib/libopusenc.so" ] || [ -f "${STAGING}/lib/libopusenc.a" ]; then
      exit 0
    else
      exit 1
    fi
    ;;
  *)
    echo "Package '$pkg_name' not found" >&2
    exit 1
    ;;
esac
