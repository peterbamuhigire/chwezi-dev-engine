"""Run against an installed debug APK on a dedicated Android emulator."""
import argparse
import json
import re
import shlex
import statistics
import subprocess
import time
from pathlib import Path
from xml.etree import ElementTree as ET


PACKAGE = "org.chwezi.toollibrary"
COMPONENT = f"{PACKAGE}/.LibraryActivity"
TRIAL_TAG = "ToolLibraryTrial"
REMOTE_XML = "/data/local/tmp/tool-library-trial.xml"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial", help="adb serial for the test emulator")
    parser.add_argument("output", type=Path, help="directory for screenshots and UI trees")
    parser.add_argument("--wave-one", action="store_true", help="run the original recovery case")
    parser.add_argument("--skip-performance", action="store_true", help="run the UI and integrity checks only")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"serial": args.serial, "observations": [], "measurements_ms": {}}
    device = None
    try:
        device = Device(args.serial, args.output)
        run_trials(device, args.wave_one, args.skip_performance, report)
        report["status"] = "passed"
    except Exception as error:
        report["status"] = "failed"
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if device is not None:
            try:
                device.adb("shell", "rm", "-f", REMOTE_XML)
            except (subprocess.SubprocessError, OSError) as error:
                print(f"Could not remove the trial XML from the emulator: {error}")


class Device:
    def __init__(self, serial, output):
        self.serial = serial
        self.output = output
        self.density = int(self.adb("shell", "wm", "density").split()[-1])
        self.width, self.height = map(int, self.adb("shell", "wm", "size").split()[-1].split("x"))

    def adb(self, *arguments, binary=False):
        raw = subprocess.check_output(["adb", "-s", self.serial, *arguments], timeout=60)
        return raw if binary else raw.decode().strip()

    def start(self, **extras):
        flags = [part for key, value in extras.items() for part in ("--ez", key, str(value).lower())]
        result = self.adb("shell", "am", "start", "-W", "-n", COMPONENT, *flags)
        assert "Status: ok" in result, result
        return result

    def stop(self):
        self.adb("shell", "am", "force-stop", PACKAGE)

    def clear_fixture(self):
        assert self.adb("shell", "pm", "clear", PACKAGE) == "Success"

    def tree(self, label=None):
        self.adb("shell", "rm", "-f", REMOTE_XML)
        result = self.adb("shell", "uiautomator", "dump", REMOTE_XML)
        assert "UI hierchary dumped" in result or "UI hierarchy dumped" in result, result
        xml = self.adb("exec-out", "cat", REMOTE_XML)
        if label:
            (self.output / f"{label}.xml").write_text(xml, encoding="utf-8")
        return list(ET.fromstring(xml).iter("node"))

    def screenshot(self, label):
        image = self.adb("exec-out", "screencap", "-p", binary=True)
        (self.output / f"{label}.png").write_bytes(image)

    def tap(self, label, nodes=None):
        node = find(nodes or self.tree(), label)
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.attrib["bounds"]))
        if node.attrib["clickable"] == "true":
            assert min(x2 - x1, y2 - y1) >= 48 * self.density / 160, node.attrib
        self.adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))

    def key(self, event):
        self.adb("shell", "input", "keyevent", event)

    def keyboard(self, *events):
        self.adb("shell", "input", "keyboard", "keyevent", "--async", *events)

    def background(self):
        self.key("KEYCODE_HOME")
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            activities = self.adb("shell", "dumpsys", "activity", "activities")
            resumed = [line for line in activities.splitlines() if "topResumedActivity=" in line]
            if resumed and all(PACKAGE not in line for line in resumed):
                return
            time.sleep(0.25)
        raise AssertionError("Home did not move the application out of the resumed activity")

    def kill_in_background(self):
        self.background()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            self.adb("shell", "am", "kill", PACKAGE)
            if device_stopped(self):
                return
            time.sleep(0.25)
        raise AssertionError("am kill did not remove the background process")

    def record(self, name):
        return self.adb("shell", "run-as", PACKAGE, "cat", f"files/{name}")

    def set_pending_attempt(self, attempt, tool):
        record = f"pending|{attempt}|{tool}|"
        write = shlex.quote(f"printf %s {shlex.quote(record)} > files/attempt.txt")
        command = f"run-as {PACKAGE} sh -c {write}"
        self.adb("shell", command)

    def service_records(self):
        result = self.adb("shell", "run-as", PACKAGE, "ls", "files/fixture-service")
        return result.splitlines()

    def logs(self):
        return self.adb("logcat", "-d", "-s", f"{TRIAL_TAG}:I", "*:S")


def find(nodes, label):
    for node in nodes:
        if node.attrib["text"].startswith(label):
            return node
    raise AssertionError(f"Missing {label!r} in {[node.attrib['text'] for node in nodes if node.attrib['text']]}")


def search_field(nodes):
    fields = [node for node in nodes if node.get("package") == PACKAGE and
              node.get("class") == "android.widget.EditText" and node.get("hint") == "Search tools"]
    assert len(fields) == 1, "Expected the app's editable search field"
    return fields[0]


def search_text(node):
    return "" if node.get("text") == node.get("hint") else node.attrib["text"]


def focus_search(device, nodes=None):
    device.tap("Search tools", nodes)
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        field = search_field(device.tree())
        if field.get("focused") == "true":
            assert search_text(field) == "", "Expected an empty search field before typing"
            return
    raise AssertionError("Search field did not receive input focus")


def letter_keys(query):
    return tuple(f"KEYCODE_{letter.upper()}" for letter in query)


def enter_drill_query(device, report):
    query = "drill"
    device.keyboard(*letter_keys(query))
    observed = search_text(search_field(device.tree("drill-input")))
    attempt = {"expected": query, "first": observed}
    report["drill_input"] = attempt
    if observed != query:
        print(f"Search input was {observed!r}, expected {query!r}. Replacing the field once.")
        device.keyboard("KEYCODE_MOVE_END", *("KEYCODE_DEL",) * len(observed), *letter_keys(query))
        observed = search_text(search_field(device.tree("drill-input-correction")))
        attempt["after_correction"] = observed
    assert observed == query, f"Search field still has {observed!r}, expected {query!r}"


def await_search_events(device, offset, report, *expected):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        events = [line.rsplit(": ", 1)[-1] for line in device.logs().splitlines()[offset:]]
        report["stale_search_events"] = events
        if all(event in events for event in expected):
            return events
        time.sleep(0.25)
    raise AssertionError(f"Waiting for {expected!r}, observed {report.get('stale_search_events')!r}")


def summary(label, observations, budget):
    assert len(observations) > 0
    print(f"{label} raw (ms) {observations}; median {statistics.median(observations):.2f}; "
          f"range {min(observations):.2f}–{max(observations):.2f}; budget {budget} ms")
    return max(observations) <= budget


def run_trials(device, wave_one, skip_performance, report):
    report["api"] = int(device.adb("shell", "getprop", "ro.build.version.sdk"))
    report["display"] = {"width_px": device.width, "height_px": device.height, "density_dpi": device.density}
    report["performance_run"] = not skip_performance
    print(f'API {report["api"]}, {device.width}x{device.height}, {device.density} dpi')
    device.clear_fixture()
    launch_in_budget = True
    if skip_performance:
        device.start(drop_reply=True, repeat_reply=not wave_one)
    else:
        launches = []
        for _ in range(3):
            device.stop()
            launch = device.start(drop_reply=True, repeat_reply=not wave_one)
            reported_time = re.search(r"TotalTime:\s*(\d+)", launch)
            assert reported_time, launch
            launches.append(int(reported_time.group(1)))
            report["measurements_ms"]["cold_catalog_first_display"] = launches
        launch_in_budget = summary("Cold catalog first display", launches, 2500)

    catalog = device.tree("catalog")
    device.screenshot("catalog")
    focus_search(device, catalog)
    enter_drill_query(device, report)
    device.key("KEYCODE_BACK")
    filtered = device.tree("drill-results")
    assert search_text(search_field(filtered)) == "drill"
    device.tap("Cordless drill", filtered)
    find(device.tree("detail"), "Back to tools")
    device.screenshot("detail")
    device.key("KEYCODE_BACK")
    find(device.tree(), "Borrow a tool")
    report["observations"].append("native_search_detail_back")
    device.tap("Cordless drill")
    device.tap("Reserve for collection")
    pending = device.tree("pending")
    find(pending, "Reservation pending")
    find(pending, "Check reservation")
    device.screenshot("pending")
    phase, attempt, tool, reference = device.record("attempt.txt").split("|")
    assert (phase, tool, reference) == ("pending", "drill-01", "")
    server_tool, expected_reference = device.record(f"fixture-service/{attempt}").split("|")
    assert server_tool == tool and expected_reference.startswith("TL-")

    before_pid = device.adb("shell", "pidof", PACKAGE)
    device.background()
    device.start(drop_reply=True, repeat_reply=not wave_one)
    find(device.tree(), "Reservation pending")
    assert device.adb("shell", "pidof", PACKAGE) == before_pid
    device.kill_in_background()
    before_replay = device.logs().count(f"service_replayed {attempt}")
    before_wrong = device.logs().count("wrong_tool_ignored")
    before_duplicate = device.logs().count("duplicate_reply_ignored")
    device.start(repeat_reply=not wave_one)
    assert device.adb("shell", "pidof", PACKAGE) != before_pid
    find(device.tree("reopened-pending"), "Reservation pending")
    assert device.service_records() == [attempt]
    assert device.logs().count(f"service_replayed {attempt}") == before_replay
    device.tap("Check reservation")
    rendered = device.tree("receipt")
    find(rendered, "Ready for collection")
    find(rendered, expected_reference)
    device.screenshot("receipt")
    assert device.record("attempt.txt") == f"confirmed|{attempt}|{tool}|{expected_reference}"
    assert device.service_records() == [attempt]
    report["observations"].append("original_receipt_after_home_and_process_replacement")
    report["attempt"] = {"id": attempt, "tool": tool, "reference": expected_reference}
    if not wave_one:
        assert device.logs().count(f"service_replayed {attempt}") == before_replay + 1
        assert device.logs().count("wrong_tool_ignored") == before_wrong + 1
        assert device.logs().count("duplicate_reply_ignored") == before_duplicate + 1
        report["observations"].append("one_service_record_after_wrong_and_duplicate_replies")
    print(f"Lost acknowledgement recovered after Home and background am kill. "
          f"Original PID {before_pid}, stable receipt {expected_reference}, one record for {tool}.")

    receipt_in_budget = True
    if not skip_performance:
        mark = len(re.findall(r"receipt_frame_ms=", device.logs()))
        metrics = []
        for sample in range(10):
            device.stop()
            device.start()
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                metrics = re.findall(r"receipt_frame_ms=(\d+\.\d+)", device.logs())[mark:]
                if len(metrics) > sample:
                    break
                time.sleep(0.25)
            assert len(metrics) == sample + 1, metrics
            report["measurements_ms"]["local_receipt_frame"] = list(map(float, metrics))
        receipt_in_budget = summary("Local confirmed read to rendered receipt area",
                                    report["measurements_ms"]["local_receipt_frame"], 500)
        find(device.tree(), expected_reference)

    if wave_one:
        print("Functional checks passed")
        assert launch_in_budget and receipt_in_budget, "Performance budget missed"
        return

    # A different pending attempt represents a second borrower on the same fixture service.
    device.stop()
    competing = "552dab48-431f-4a82-a1ac-9e864cea5ac1"
    device.set_pending_attempt(competing, tool)
    device.start()
    device.tap("Check reservation")
    find(device.tree("competing-attempt"), "Tool unavailable")
    assert device.record("attempt.txt") == f"unavailable|{competing}|{tool}|"
    assert sorted(device.service_records()) == sorted([attempt, competing])
    assert device.record(f"fixture-service/{attempt}") == f"{tool}|{expected_reference}"
    assert device.record(f"fixture-service/{competing}") == f"{tool}|"
    device.stop()
    device.set_pending_attempt(attempt, tool)
    device.start()
    device.tap("Check reservation")
    find(device.tree(), expected_reference)
    assert sorted(device.service_records()) == sorted([attempt, competing])
    report["observations"].append("distinct_attempt_refused_original_receipt_retained")
    print("A distinct attempt for the already-reserved drill was rejected; the original receipt still reconciled.")

    device.clear_fixture()
    device.start(late_search=True)
    focus_search(device)
    log_offset = len(device.logs().splitlines())
    device.keyboard(*letter_keys("drill"))
    initial = device.tree("race-drill-input")
    report["stale_search_first_input"] = search_text(search_field(initial))
    assert report["stale_search_first_input"] == "drill"
    find(initial, "Searching tools")
    assert all("Cordless drill" not in node.attrib["text"] for node in initial)
    held = "search_held query=drill"
    initial_events = await_search_events(device, log_offset, report, held)
    stale = "search_stale_ignored query=drill"
    assert "search_applied query=drill" not in initial_events and stale not in initial_events, initial_events

    device.keyboard("KEYCODE_MOVE_END", *("KEYCODE_DEL",) * len("drill"), *letter_keys("saw"))
    applied = "search_applied query=saw"
    events = await_search_events(device, log_offset, report, applied, stale)
    device.key("KEYCODE_BACK")
    newest = device.tree("latest-search")
    report["stale_search_input"] = search_text(search_field(newest))
    assert report["stale_search_input"] == "saw"
    find(newest, "Hand saw")
    assert all("Cordless drill" not in node.attrib["text"] for node in newest)
    assert events.count(held) == 1 and events.count(stale) == 1, events
    assert "search_cancelled" in events, events
    assert events.index(held) < events.index(applied) < events.index(stale), events
    report["observations"].append("cancelled_search_late_reply_latest_only")
    print("A delayed drill callback arrived after saw. Saw was the only displayed result.")
    device.tap("Hand saw", newest)
    details = device.tree()
    find(details, "On loan")
    assert all("Reserve for collection" not in node.attrib["text"] for node in details)

    device.clear_fixture()
    device.start(allow_unavailable=True)
    device.tap("Hand saw")
    device.tap("Reserve for collection")
    find(device.tree(), "Tool unavailable")
    phase, attempt, tool, reference = device.record("attempt.txt").split("|")
    assert (phase, tool, reference) == ("unavailable", "saw-02", "")
    assert device.record(f"fixture-service/{attempt}") == "saw-02|"
    device.stop()
    device.start()
    find(device.tree(), "Tool unavailable")
    device.tap("Browse tools")
    device.tap("Cordless drill")
    device.tap("Reserve for collection")
    find(device.tree(), "Ready for collection")
    assert device.record(f"fixture-service/{attempt}") == "saw-02|"
    report["observations"].append("rejected_attempt_dismissed_after_restart_fresh_intent_completed")
    print("The no-effect refusal survived restart. Browse tools cleared the rejection and the drill could be reserved.")

    original = device.adb("shell", "settings", "get", "system", "font_scale")
    try:
        device.clear_fixture()
        device.start(long_label=True)
        label = "Cordless drill with rechargeable battery"
        device.tap(label)
        find(device.tree(), label)
        current_pid = device.adb("shell", "pidof", PACKAGE)
        before_recreation = device.logs().count("activity_recreated")
        device.adb("shell", "settings", "put", "system", "font_scale", "2.0")
        time.sleep(0.5)
        assert device.adb("shell", "pidof", PACKAGE) == current_pid
        recreate_logs = [line for line in device.logs().splitlines() if "activity_recreated" in line]
        assert len(recreate_logs) > before_recreation, recreate_logs
        assert "font_scale=2.0" in recreate_logs[-1], recreate_logs[-1]
        nodes = device.tree("large-detail")
        find(nodes, label)
        device.screenshot("large-detail")
        device.adb("shell", "dumpsys", "gfxinfo", PACKAGE, "reset")
        center = str(device.width // 2)
        device.adb("shell", "input", "swipe", center, str(device.height * 3 // 4),
                   center, str(device.height // 3), "450")
        profile = device.adb("shell", "dumpsys", "gfxinfo", PACKAGE, "framestats")
        (device.output / "large-text-framestats.txt").write_text(profile, encoding="utf-8")
        times = scroll_frames(profile)
        if times:
            report["measurements_ms"]["large_text_scroll_frames"] = times
            print(f"Large-text scroll frames (ms): n={len(times)}, median {statistics.median(times):.2f}, "
                  f"range {min(times):.2f}–{max(times):.2f}, over 16.67ms {sum(t > 16.67 for t in times)}.")
        find(device.tree("large-detail-action"), "Reserve for collection")
        device.screenshot("large-detail-action")
        report["observations"].append("same_process_activity_recreation_large_text_action")
        print("Font scale 2.0 preserved the long name and a scroll-reachable reservation button.")
    finally:
        if original == "null":
            device.adb("shell", "settings", "delete", "system", "font_scale")
        else:
            device.adb("shell", "settings", "put", "system", "font_scale", original)
    print("Functional checks passed")
    assert launch_in_budget and receipt_in_budget, "Performance budget missed"


def scroll_frames(profile):
    blocks = profile.split("---PROFILEDATA---")
    if len(blocks) < 2 or not blocks[1].strip():
        return []
    columns = blocks[1].strip().splitlines()
    headers = columns[0].split(",")
    intended = headers.index("IntendedVsync")
    completed = headers.index("FrameCompleted")
    times = []
    for row in columns[1:]:
        fields = row.split(",")
        if fields[0] == "0":
            duration = (int(fields[completed]) - int(fields[intended])) / 1_000_000
            if 0 < duration < 1000:
                times.append(duration)
    return times


def device_stopped(device):
    try:
        return not device.adb("shell", "pidof", PACKAGE)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            return True
        raise


if __name__ == "__main__":
    main()
