#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1
mkdir -p artifacts
status=0

dispatch_fixture_links() {
    local udid="$1" token="$2" request tool_id result
    local app_containers="$HOME/Library/Developer/CoreSimulator/Devices/$udid/data/Containers/Data/Application"
    while true; do
        for request in "$app_containers"/*/tmp/tool-library-link-"$token"-*.request; do
            [[ -f "$request" && ! -f "$request.receipt" ]] || continue
            tool_id="$(cat "$request")"
            case "$tool_id" in
                saw-02|missing)
                    printf 'Dispatching fixture link %s on %s\n' "$tool_id" "$udid"
                    if xcrun simctl openurl "$udid" "toollibrary://tool/$tool_id"; then
                        result=sent
                    else
                        result=failed
                    fi
                    ;;
                *) result=rejected ;;
            esac
            printf '%s' "$result" > "$request.receipt.tmp"
            mv "$request.receipt.tmp" "$request.receipt"
        done
        sleep 1
    done
}

trial() {
    local tag="$1" model="$2" udid token dispatcher result
    shift 2
    udid="$(xcrun simctl list devices available -j | python3 -c '
import json
import sys
devices = json.load(sys.stdin)["devices"]["com.apple.CoreSimulator.SimRuntime.iOS-18-5"]
print(next(device["udid"] for device in devices if device["name"] == sys.argv[1]))
' "$model")" || return 1
    xcrun simctl bootstatus "$udid" -b || return 1
    xcrun simctl status_bar "$udid" override --time 9:41 --dataNetwork wifi --wifiMode active \
        --wifiBars 3 --cellularMode active --cellularBars 4 --batteryState unplugged --batteryLevel 100

    token="$(uuidgen)" || return 1
    dispatch_fixture_links "$udid" "$token" > "artifacts/$tag-link-dispatch.log" 2>&1 &
    dispatcher=$!
    {
        printf 'Commit %s\nSimulator %s iOS 18.5 (%s)\n' "$(git rev-parse HEAD)" "$model" "$udid"
        TEST_RUNNER_LENDING_LINK_TOKEN="$token" /usr/bin/time -p xcodebuild -project ToolLibrary.xcodeproj \
            -scheme ToolLibrary -destination "platform=iOS Simulator,id=$udid" -parallel-testing-enabled NO \
            -derivedDataPath DerivedData -resultBundlePath "artifacts/$tag.xcresult" "$@" CODE_SIGNING_ALLOWED=NO test
    } 2>&1 | tee "artifacts/$tag.log"
    result=$?
    kill "$dispatcher" 2>/dev/null || true
    wait "$dispatcher" 2>/dev/null || true

    if [[ -d "artifacts/$tag.xcresult" ]]; then
        xcrun xcresulttool export attachments --path "artifacts/$tag.xcresult" \
            --output-path "artifacts/$tag-attachments" || result=1
    fi
    if [[ "$tag" != transfer || "$result" -ne 0 ]]; then
        xcrun simctl shutdown "$udid"
    fi
    return "$result"
}

case "${1:-all}" in
    links)
        trial transfer 'iPhone SE (3rd generation)' \
            -only-testing:ToolLibraryUITests/ToolLibraryUITests/testColdSystemLinks \
            -only-testing:ToolLibraryUITests/ToolLibraryUITests/testUnknownLinkInvokedWhileToolIsForegrounded || status=1
        ;;
    all)
        trial compact 'iPhone SE (3rd generation)' || status=1
        trial large 'iPhone 16 Plus' || status=1
        ;;
    *)
        printf 'Usage: %s [links|all]\n' "$0" >&2
        status=2
        ;;
esac
exit "$status"
