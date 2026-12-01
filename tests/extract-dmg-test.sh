#!/bin/sh
# platform: host-agnostic
# spec: build/extract-dmg.sh -- consume the shared filesystem reader, expand the pinned inner Core payload,
#       preserve paths containing spaces and payload metadata, and reject a reader failure without extracting a pkg.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/extract-dmg-test.XXXXXX")
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/scripts" "$T/core/Library/Filesystems" "$T/bin"
printf 'fixture payload\n' > "$T/core/Library/Filesystems/marker"
(cd "$T/core" && find . -print | cpio -o -H odc 2>/dev/null) | gzip > "$T/Payload"
printf 'image fixture\n' > "$T/input image.dmg"
cat > "$T/scripts/extract_dmg.sh" <<'EOF'
set -eu
[ "$1" = "$FIXTURE/input image.dmg" ]
[ ! -f "$FIXTURE/fail-reader" ] || exit 9
mkdir -p "$2/Extras"
printf 'pkg fixture\n' > "$2/Extras/macFUSE $UP.pkg"
EOF
cat > "$T/scripts/fetch_stevedore.sh" <<'EOF'
printf '%s\n' "$FIXTURE/bin/stevedore"
EOF
cat > "$T/bin/stevedore" <<'EOF'
#!/bin/sh
set -eu
[ "$1" = expand ]
[ "$(cat "$2")" = 'pkg fixture' ]
mkdir -p "$3/Core.pkg"
cp "$FIXTURE/Payload" "$3/Core.pkg/Payload"
EOF
# platform: emulate the Linux consumer boundary on native macOS too; no image is mounted.
printf '#!/bin/sh\necho Linux\n' > "$T/bin/uname"
chmod +x "$T/bin/stevedore" "$T/bin/uname"
PATH="$T/bin:$PATH"; export PATH
FIXTURE=$T; UP=$(cat "$ROOT/UPSTREAM_VERSION"); export FIXTURE UP
SHIPYARD_SCRIPTS="$T/scripts" sh "$ROOT/build/extract-dmg.sh" "$T/input image.dmg" "$T/output tree"
cmp "$T/core/Library/Filesystems/marker" "$T/output tree/Library/Filesystems/marker"
grep -q 'Library/Filesystems/marker' "$T/output tree/_pkg-meta/core.bom.txt"
touch "$T/fail-reader"
if SHIPYARD_SCRIPTS="$T/scripts" sh "$ROOT/build/extract-dmg.sh" "$T/input image.dmg" "$T/failed output" > "$T/fail.log" 2>&1; then
  echo 'FAIL: accepted failed filesystem reader' >&2; exit 1
fi
[ ! -e "$T/failed output/Library/Filesystems/marker" ]
echo 'extract-dmg-test: ok'
