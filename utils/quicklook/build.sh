#!/bin/bash
# Build QLSpec.app (host app + Quick Look preview extension) without an Xcode project.
#
#   ./build.sh            build into ./build
#   ./build.sh install    build, copy to ~/Applications and register the extension
#
# Env overrides:
#   BUNDLE_ID      (default: local.qlspec)
#   SIGN_IDENTITY  (default: first "Apple Development" identity, else ad-hoc "-")
#   ARCHS          (default: "arm64 x86_64")
set -euo pipefail
cd "$(dirname "$0")"

BUNDLE_ID="${BUNDLE_ID:-local.qlspec}"
VERSION="1.0"
BUILD_NUM="$(date +%Y%m%d%H%M)"
MIN_OS="12.0"
ARCHS="${ARCHS:-arm64 x86_64}"

if [[ -z "${SIGN_IDENTITY:-}" ]]; then
    SIGN_IDENTITY="$(security find-identity -v -p codesigning 2>/dev/null \
        | awk -F'"' '/Apple Development/ {print $2; exit}')"
    SIGN_IDENTITY="${SIGN_IDENTITY:--}"
fi

# The default SDK may belong to a missing Command Line Tools install.
export SDKROOT="${SDKROOT:-$(xcrun --sdk macosx --show-sdk-path)}"

OUT="build"
APP="$OUT/QLSpec.app"
APPEX="$APP/Contents/PlugIns/SpecPreview.appex"
OBJ="$OUT/obj"

rm -rf "$APP" "$OBJ"
mkdir -p "$APP/Contents/MacOS" "$APPEX/Contents/MacOS" "$APPEX/Contents/Resources" "$OBJ"

# The grammar is shared with the VS Code extension.
cp ../vscode/syntaxes/qspec.tmLanguage.json "$APPEX/Contents/Resources/"

fill_plist() { sed -e "s/__BUNDLE_ID__/$BUNDLE_ID/g" -e "s/__VERSION__/$VERSION/g" -e "s/__BUILD__/$BUILD_NUM/g" "$1" > "$2"; }
fill_plist Resources/App-Info.plist "$APP/Contents/Info.plist"
fill_plist Resources/Extension-Info.plist "$APPEX/Contents/Info.plist"
printf 'APPL????' > "$APP/Contents/PkgInfo"

SWIFTFLAGS=(-O -swift-version 5 -framework Cocoa)
ext_bins=(); app_bins=()
for arch in $ARCHS; do
    echo "==> Compiling ($arch)"
    swiftc "${SWIFTFLAGS[@]}" -target "$arch-apple-macos$MIN_OS" \
        -module-name SpecPreview -parse-as-library -application-extension \
        -framework QuickLookUI \
        -Xlinker -e -Xlinker _NSExtensionMain \
        Sources/Extension/*.swift -o "$OBJ/SpecPreview-$arch"
    swiftc "${SWIFTFLAGS[@]}" -target "$arch-apple-macos$MIN_OS" \
        -module-name QLSpec Sources/App/*.swift -o "$OBJ/QLSpec-$arch"
    ext_bins+=("$OBJ/SpecPreview-$arch"); app_bins+=("$OBJ/QLSpec-$arch")
done
lipo -create "${ext_bins[@]}" -output "$APPEX/Contents/MacOS/SpecPreview"
lipo -create "${app_bins[@]}" -output "$APP/Contents/MacOS/QLSpec"

echo "==> Signing with: $SIGN_IDENTITY"
codesign --force --options runtime --timestamp=none --sign "$SIGN_IDENTITY" \
    --entitlements Resources/Extension.entitlements "$APPEX"
codesign --force --options runtime --timestamp=none --sign "$SIGN_IDENTITY" \
    --entitlements Resources/App.entitlements "$APP"
codesign --verify --deep --strict "$APP"
echo "==> Built $APP"

if [[ "${1:-}" == "install" ]]; then
    DEST="$HOME/Applications/QLSpec.app"
    mkdir -p "$HOME/Applications"
    rm -rf "$DEST"
    cp -R "$APP" "$DEST"
    LSREGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
    "$LSREGISTER" -f -R -trusted "$DEST"
    pluginkit -a "$DEST/Contents/PlugIns/SpecPreview.appex"
    pluginkit -e use -i "$BUNDLE_ID.Preview" || true
    qlmanage -r >/dev/null 2>&1 || true
    qlmanage -r cache >/dev/null 2>&1 || true
    echo "==> Installed to $DEST"
    pluginkit -m -v -i "$BUNDLE_ID.Preview" || true
fi
