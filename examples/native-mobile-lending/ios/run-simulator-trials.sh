#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
mkdir -p artifacts
status=0
trial() {
    local tag="$1" model="$2" udid
    udid="$(xcrun simctl list devices available -j | python3 -c '
import json
import sys
devices = json.load(sys.stdin)["devices"]["com.apple.CoreSimulator.SimRuntime.iOS-18-5"]
print(next(device["udid"] for device in devices if device["name"] == sys.argv[1]))
' "$model")" || return 1
    xcrun simctl bootstatus "$udid" -b || return 1
    xcrun simctl status_bar "$udid" override --time 9:41 --dataNetwork wifi --wifiMode active \
        --wifiBars 3 --cellularMode active --cellularBars 4 --batteryState unplugged --batteryLevel 100
    {
        printf 'Commit %s\nSimulator %s iOS 18.5 (%s)\n' "$(git rev-parse HEAD)" "$model" "$udid"
        /usr/bin/time -p xcodebuild -project ToolLibrary.xcodeproj -scheme ToolLibrary \
            -destination "platform=iOS Simulator,id=$udid" -parallel-testing-enabled NO \
            -derivedDataPath DerivedData -resultBundlePath "artifacts/$tag.xcresult" CODE_SIGNING_ALLOWED=NO test
    } 2>&1 | tee "artifacts/$tag.log"
    local result=$?
    if [[ -d "artifacts/$tag.xcresult" ]]; then
        xcrun xcresulttool export attachments --path "artifacts/$tag.xcresult" \
            --output-path "artifacts/$tag-attachments" || result=1
    fi
    xcrun simctl shutdown "$udid"
    return "$result"
}
trial compact 'iPhone SE (3rd generation)' || status=1
trial large 'iPhone 16 Plus' || status=1
exit "$status"
