#!/usr/bin/env bash
# One-time setup for the Manim environment, kept entirely inside this folder.
#
# pycairo (a manim dependency) publishes no macOS wheels, so it is compiled locally and
# needs Cairo. Rather than use Homebrew or any other system library, this script builds
# Cairo and its dependencies (pixman, libpng, zlib) from source as static libraries into
# .deps/. meson and ninja are dev dependencies of this uv project, so they are installed
# into this folder's .venv first. pycairo then links Cairo in statically, so the finished
# .venv does not need .deps/ at runtime.
#
# Only uv and Apple's command line compiler (clang) are used from outside this folder.
#
# Usage:  ./setup.sh          (safe to re-run; it skips steps that are already done)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEPS="$HERE/.deps"
PREFIX="$DEPS/prefix"
CAIRO_VERSION="1.18.4"
CAIRO_SHA256="445ed8208a6e4823de1226a74ca319d3600e83f6369f99b14265006599c32ccb"

export UV_PYTHON_PREFERENCE=only-managed
cd "$HERE"
# Step 1: only the build tools (the dev group), not manim, which needs Cairo first.
uv sync --only-group dev
export PATH="$HERE/.venv/bin:$PATH"
MESON=("$HERE/.venv/bin/meson")

if [ ! -f "$PREFIX/lib/pkgconfig/cairo.pc" ]; then
  mkdir -p "$DEPS/empty"
  export PKG_CONFIG_LIBDIR="$DEPS/empty" PKG_CONFIG_PATH="$DEPS/empty"
  cd "$DEPS"
  tarball="cairo-$CAIRO_VERSION.tar.xz"
  [ -f "$tarball" ] || curl -fL -o "$tarball" "https://cairographics.org/releases/$tarball"
  echo "$CAIRO_SHA256  $tarball" | shasum -a 256 -c -
  rm -rf "cairo-$CAIRO_VERSION" build
  tar xf "$tarball"

  # The three libraries Cairo needs (pixman, libpng, zlib) are built from the wrap files
  # shipped with Cairo; every other lookup is switched off (nofallback, and pkg-config
  # pointed at an empty folder), so nothing is taken from the system. Fonts, X11, Quartz
  # and GLib backends are off: Manim only draws vector paths with Cairo; its text goes
  # through manimpango, which bundles its own libraries.
  "${MESON[@]}" setup build "cairo-$CAIRO_VERSION" \
    --prefix="$PREFIX" --libdir=lib \
    --buildtype=release --default-library=static \
    --wrap-mode=nofallback --force-fallback-for=pixman-1,libpng,zlib \
    -Dfontconfig=disabled -Dfreetype=disabled -Dquartz=disabled \
    -Dxlib=disabled -Dxcb=disabled -Dglib=disabled \
    -Dspectre=disabled -Dlzo=disabled -Dtests=disabled \
    -Dpng=enabled -Dzlib=enabled \
    -Dpixman:gtk=disabled -Dpixman:tests=disabled -Dpixman:demos=disabled \
    -Dpixman:openmp=disabled
  "${MESON[@]}" install -C build
fi

# Build the environment against the local Cairo only. pkg-config (from PyPI, see
# pyproject.toml) is pointed at .deps/ and nowhere else.
cd "$HERE"
export PKG_CONFIG_LIBDIR="$PREFIX/lib/pkgconfig"
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig"
uv sync --reinstall-package pycairo   # step 2: everything, dev group included
uv run python -c "import cairo, manim; print('cairo', cairo.cairo_version_string(), '| manim', manim.__version__)"
