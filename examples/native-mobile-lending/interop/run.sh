#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
shared="$(cd ../shared && pwd)"
out="$(mktemp -d)"
arch="$(uname -m)"
case "$arch" in
    arm64) host=MacosArm64; output=macosArm64 ;;
    x86_64) host=MacosX64; output=macosX64 ;;
    *) echo "Unsupported host $arch"; exit 2 ;;
esac
git rev-parse HEAD
xcodebuild -version
java -version
gradle=(bash ../android/gradlew -p "$shared" --console=plain)
# Keep first and incremental invocations visible as distinct observations.
/usr/bin/time -p "${gradle[@]}" "linkDebugFramework$host" linkDebugFrameworkIosSimulatorArm64
/usr/bin/time -p "${gradle[@]}" "linkDebugFramework$host" linkDebugFrameworkIosSimulatorArm64
framework="$shared/build/bin/$output/debugFramework"
/usr/bin/time -p xcrun swiftc -parse-as-library Compare.swift -F "$framework" -framework LendingPolicy \
    -Xlinker -rpath -Xlinker "$framework" -o "$out/compare"
/usr/bin/time -p "$out/compare" "$shared/reservation-vectors.psv"
sim="$shared/build/bin/iosSimulatorArm64/debugFramework"
/usr/bin/time -p xcrun --sdk iphonesimulator swiftc -parse-as-library -target arm64-apple-ios15.0-simulator \
    -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" Compare.swift -F "$sim" -framework LendingPolicy -o "$out/compare-sim"
file "$out/compare-sim"
