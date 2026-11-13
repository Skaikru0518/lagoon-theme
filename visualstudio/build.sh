#!/usr/bin/env bash
# Packages the Lagoon Visual Studio theme into dist/lagoon-theme-<version>.vsix.
# A theme VSIX is only a zip of pkgdefs plus manifests, so no VS SDK is needed:
# this writes the VSIX v3 manifest.json/catalog.json by hand and zips with the JDK's `jar`.
# The pkgdefs come from https://github.com/microsoft/theme-converter (run with -o on themes/*.json),
# then `python vs2026.py` adds the VS 2026 shell and C# colors the converter does not know.
set -euo pipefail

cd "$(dirname "$0")"

id=$(sed -n 's:.*<Identity Id="\([^"]*\)".*:\1:p' extension.vsixmanifest)
version=$(sed -n 's:.*<Identity [^>]*Version="\([^"]*\)".*:\1:p' extension.vsixmanifest)
out="dist/lagoon-theme-${version}.vsix"
ext_dir='[installdir]\\Common7\\IDE\\Extensions\\Skaikru0518\\Lagoon Theme'

jar_tool=$(command -v jar || true)
if [ -z "$jar_tool" ] && [ -n "${JAVA_HOME:-}" ]; then
  for candidate in "$JAVA_HOME/bin/jar" "$JAVA_HOME/jar" "$JAVA_HOME/bin/jar.exe" "$JAVA_HOME/jar.exe"; do
    if [ -x "$candidate" ]; then jar_tool=$candidate; break; fi
  done
fi
if [ -z "$jar_tool" ]; then
  echo "error: JDK 'jar' tool not found; add it to PATH or set JAVA_HOME" >&2
  exit 1
fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp extension.vsixmanifest lagoon-dark.pkgdef lagoon-light.pkgdef "$stage/"
cp ../icon.png "$stage/"

cat > "$stage/[Content_Types].xml" <<'EOF'
<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="vsixmanifest" ContentType="text/xml" /><Default Extension="pkgdef" ContentType="text/plain" /><Default Extension="png" ContentType="application/octet-stream" /><Default Extension="json" ContentType="application/json" /></Types>
EOF

manifest_sha=$(sha256sum "$stage/extension.vsixmanifest" | cut -d' ' -f1 | tr a-f A-F)
install_size=$(cat "$stage"/extension.vsixmanifest "$stage"/*.pkgdef "$stage"/icon.png | wc -c | tr -d ' ')

cat > "$stage/manifest.json" <<EOF
{"id":"${id}","version":"${version}","type":"Vsix","vsixId":"${id}","extensionDir":"${ext_dir}","files":[{"fileName":"/extension.vsixmanifest","sha256":"${manifest_sha}"},{"fileName":"/lagoon-dark.pkgdef","sha256":null},{"fileName":"/lagoon-light.pkgdef","sha256":null},{"fileName":"/icon.png","sha256":null}],"installSizes":{"targetDrive":${install_size}},"dependencies":{"Microsoft.VisualStudio.Component.CoreEditor":"[17.0,)"}}
EOF

write_catalog() {
  cat > "$stage/catalog.json" <<EOF
{"manifestVersion":"1.1","info":{"id":"${id},version=${version}","manifestType":"Extension"},"packages":[{"id":"Component.${id}","version":"${version}","type":"Component","extension":true,"dependencies":{"${id}":"${version}","Microsoft.VisualStudio.Component.CoreEditor":"[17.0,)"},"localizedResources":[{"language":"en-US","title":"Lagoon Theme","description":"Aesthetic teal-to-lavender theme with Dark and Light variants."}]},{"id":"${id}","version":"${version}","type":"Vsix","payloads":[{"fileName":"lagoon-theme-${version}.vsix","size":$1}],"vsixId":"${id}","extensionDir":"${ext_dir}","installSizes":{"targetDrive":${install_size}}}]}
EOF
}

mkdir -p dist
# catalog.json records the VSIX's own size, so pack until that size is stable.
size=0
for _ in $(seq 10); do
  write_catalog "$(printf %10d "$size")"  # fixed width keeps the zip size from oscillating
  rm -f "$out"
  "$jar_tool" --create --no-manifest --file "$out" -C "$stage" .
  new_size=$(wc -c < "$out" | tr -d ' ')
  [ "$new_size" = "$size" ] && break
  size=$new_size
done

echo "Built $out"
