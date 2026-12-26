#!/usr/bin/env bash
# Build the two tools that make the HOME Menu version of the program (a
# .cia), from source, at fixed versions:
#
#   bash tools/port/build_cia_tools.sh DEST
#   bash tools/port/build_cia_tools.sh --versions   (what DEST/versions should say)
#
# makerom (3DSGuy/Project_CTR, makerom-v0.18.4): the .cia itself. Patched by
# makerom-fast-blz.patch, which compresses the program to the same bytes
# without testing every offset (a minute per .cia).
# bannertool (diasurgical/bannertool, 1.2.0): the HOME Menu's banner.
# Both into DEST/bin; done once (DEST/versions says which), then reused.
# Needs git, gcc, g++ and make, and on MSYS2 libiconv-devel (the build
# script installs them on Windows).
set -euo pipefail

DEST="${1:?usage: build_cia_tools.sh DEST}"
MAKEROM_PATCH="$(cd "$(dirname "$0")" && pwd)/makerom-fast-blz.patch"
MAKEROM_REPO=https://github.com/3DSGuy/Project_CTR.git
MAKEROM_TAG=makerom-v0.18.4
BANNERTOOL_REPO=https://github.com/diasurgical/bannertool.git
BANNERTOOL_TAG=1.2.0
VERSIONS="$MAKEROM_TAG+fast-blz1 $BANNERTOOL_TAG"

if [ "$DEST" = --versions ]; then
    echo "$VERSIONS"
    exit 0
fi

mkdir -p "$DEST/bin"
DEST="$(cd "$DEST" && pwd)"
if [ -f "$DEST/versions" ] && [ "$(cat "$DEST/versions")" = "$VERSIONS" ] &&
   { [ -x "$DEST/bin/makerom" ] || [ -x "$DEST/bin/makerom.exe" ]; } &&
   { [ -x "$DEST/bin/bannertool" ] || [ -x "$DEST/bin/bannertool.exe" ]; }; then
    echo "makerom and bannertool: already built ($VERSIONS)"
    exit 0
fi

fetch() {   # fetch REPO TAG DIR: just that tag's files
    rm -rf "$3"
    git init -q "$3"
    git -C "$3" fetch -q --depth 1 "$1" "refs/tags/$2"
    git -C "$3" checkout -q FETCH_HEAD
}

SRC="$DEST/src"
mkdir -p "$SRC"

echo "Building makerom ($MAKEROM_TAG)"
fetch "$MAKEROM_REPO" "$MAKEROM_TAG" "$SRC/Project_CTR"
git -C "$SRC/Project_CTR" apply "$MAKEROM_PATCH"
# PROJECT_PLATFORM=GNU: the plain gcc (its WIN32 setting wants MinGW's
# cross-compilers, which MSYS2's own gcc isn't). On MSYS2, iconv is a
# library of its own (libiconv-devel): linked in. macOS needs MACOS, for its ar.
# The makefiles set no optimization level of their own.
platform=GNU
[ "$(uname -s)" = Darwin ] && platform=MACOS
make_makerom() {
    make -C "$SRC/Project_CTR/makerom" PROJECT_PLATFORM="$platform" CC="gcc -O2" CXX="g++ -O2" "$@" >/dev/null
}
if [ "$(uname -o 2>/dev/null)" = "Msys" ]; then
    sed -i 's/^\tLIB +=$/\tLIB += -liconv/' "$SRC/Project_CTR/makerom/makefile"
fi
make_makerom deps
jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)
make_makerom -j"$jobs"
cp "$SRC/Project_CTR/makerom/bin/"makerom* "$DEST/bin/"

echo "Building bannertool ($BANNERTOOL_TAG)"
fetch "$BANNERTOOL_REPO" "$BANNERTOOL_TAG" "$SRC/bannertool"
(
    cd "$SRC/bannertool"
    # Its own Makefile needs a submodule (buildtools); the sources alone
    # build with one command.
    gcc -O2 -c source/pc/stb_image.c -o stb_image.o
    gcc -O2 -c source/pc/stb_vorbis.c -o stb_vorbis.o
    g++ -O2 -DVERSION_MAJOR=1 -DVERSION_MINOR=2 -DVERSION_MICRO=0 -Wno-unused-function \
        -o "$DEST/bin/bannertool" source/*.cpp source/3ds/*.cpp source/pc/*.cpp stb_image.o stb_vorbis.o
)

echo "$VERSIONS" > "$DEST/versions"
echo "makerom and bannertool built in $DEST/bin"
