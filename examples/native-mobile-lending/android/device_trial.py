"""Run against an installed debug APK on a dedicated Android emulator."""
import argparse
import re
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
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    device = Device(args.serial, args.output)
    try:
        run_trials(device, args.wave_one)
    finally:
        device.adb("shell", "rm", "-f", REMOTE_XML)


class Device:
    def __init__(self, serial, output):
        self.serial = serial
        self.output = output
        self.density = int(self.adb("shell", "wm", "density").split()[-1])

    def adb(self, *arguments, binary=False):
        raw = subprocess.check_output(["adb", "-s", self.serial, *arguments], timeout=30)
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
        self.adb("shell", "uiautomator", "dump", REMOTE_XML)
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
            assert y2 - y1 >= 48 * self.density / 160, node.attrib
        self.adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))

    def key(self, event):
        self.adb("shell", "input", "keyevent", event)

    def record(self, name):
        return self.adb("shell", "run-as", PACKAGE, "cat", f"files/{name}")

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


def summary(label, observations, budget):
    assert len(observations) > 0
    print(f"{label} raw (ms) {observations}; median {statistics.median(observations):.2f}; "
          f"range {min(observations):.2f}–{max(observations):.2f}; budget {budget} ms")
    return max(observations) <= budget


def run_trials(device, wave_one):
    print(device.adb("shell", "getprop", "ro.build.version.sdk"))
    print(device.adb("shell", "wm", "size"))
    print(device.adb("shell", "wm", "density"))
    device.clear_fixture()
    launches = []
    for _ in range(3):
        device.stop()
        launch = device.start(drop_reply=True)
        reported_time = re.search(r"TotalTime:\s*(\d+)", launch)
        assert reported_time, launch
        launches.append(int(reported_time.group(1)))
    launch_in_budget = summary("Cold catalog first display", launches, 2500)

    catalog = device.tree("catalog")
    device.screenshot("catalog")
    device.tap("Search tools", catalog)
    device.adb("shell", "input", "text", "drill")
    device.key("KEYCODE_BACK")
    device.tap("Cordless drill")
    find(device.tree("detail"), "Back to tools")
    device.screenshot("detail")
    device.key("KEYCODE_BACK")
    find(device.tree(), "Borrow a tool")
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
    device.key("KEYCODE_HOME")
    device.start(drop_reply=True)
    find(device.tree(), "Reservation pending")
    assert device.adb("shell", "pidof", PACKAGE) == before_pid
    device.key("KEYCODE_HOME")
    device.adb("shell", "am", "kill", PACKAGE)
    assert device_stopped(device), "am kill did not remove the background process"
    device.start(repeat_reply=not wave_one)
    assert device.adb("shell", "pidof", PACKAGE) != before_pid
    find(device.tree("reopened-pending"), "Reservation pending")
    assert device.service_records() == [attempt]
    device.tap("Check reservation")
    rendered = device.tree("receipt")
    find(rendered, "Ready for collection")
    find(rendered, expected_reference)
    device.screenshot("receipt")
    assert device.record("attempt.txt") == f"confirmed|{attempt}|{tool}|{expected_reference}"
    assert device.service_records() == [attempt]
    if not wave_one:
        assert "wrong_tool_ignored" in device.logs()
        assert "duplicate_reply_ignored" in device.logs()
    print(f"Lost acknowledgement recovered after Home and background am kill. "
          f"Original PID {before_pid}, stable receipt {expected_reference}, one record for {tool}.")

    mark = len(re.findall(r"receipt_frame_ms=", device.logs()))
    for _ in range(10):
        device.stop()
        device.start()
        time.sleep(0.25)
    metrics = re.findall(r"receipt_frame_ms=(\d+\.\d+)", device.logs())[mark:]
    assert len(metrics) == 10, metrics
    receipt_in_budget = summary("Local confirmed read to rendered receipt area", list(map(float, metrics)), 500)
    find(device.tree(), expected_reference)

    if wave_one:
        print("Functional checks passed")
        assert launch_in_budget and receipt_in_budget, "Performance budget missed"
        return

    device.clear_fixture()
    device.start(late_search=True)
    device.tap("Search tools")
    earlier_stale = device.logs().count("search_stale_ignored query=drill")
    earlier_cancelled = device.logs().count("search_cancelled")
    device.adb("shell", "input text drill; input keyevent 67 67 67 67 67; input text saw")
    device.key("KEYCODE_BACK")
    time.sleep(2.7)
    newest = device.tree("latest-search")
    find(newest, "Hand saw")
    assert all("Cordless drill" not in node.attrib["text"] for node in newest)
    assert device.logs().count("search_stale_ignored query=drill") == earlier_stale + 1
    assert device.logs().count("search_cancelled") > earlier_cancelled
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
    print("The no-effect rejection was durable after a restart.")

    original = device.adb("shell", "settings", "get", "system", "font_scale")
    try:
        device.clear_fixture()
        device.adb("shell", "settings", "put", "system", "font_scale", "2.0")
        device.start(long_label=True)
        label = "Cordless drill with rechargeable battery"
        device.tap(label, device.tree("large-catalog"))
        nodes = device.tree("large-detail")
        find(nodes, label)
        device.screenshot("large-detail")
        device.adb("shell", "input", "swipe", "500", "2100", "500", "850", "450")
        find(device.tree("large-detail-action"), "Reserve for collection")
        device.screenshot("large-detail-action")
        print("Font scale 2.0 preserved the long name and a scroll-reachable reservation button.")
    finally:
        if original == "null":
            device.adb("shell", "settings", "delete", "system", "font_scale")
        else:
            device.adb("shell", "settings", "put", "system", "font_scale", original)
    print("Functional checks passed")
    assert launch_in_budget and receipt_in_budget, "Performance budget missed"


def device_stopped(device):
    try:
        return not device.adb("shell", "pidof", PACKAGE)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            return True
        raise


if __name__ == "__main__":
    main()
