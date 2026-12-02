"""Pixel guest lock-screen UDFPS glyph on a Samsung ultrasonic host (komodo on Galaxy S25, 2026-11).

The phone's HAL reports SENSOR_TYPE_UDFPS_ULTRASONIC; Pixel SystemUI then draws the ultrasonic UDFPS overlay
(part of it clips with the round icon). Fingerprint auth still works; sensorTypeForUi forces UDFPS_OPTICAL when
guest_prepare.sh wrote /data/system/oneos_fp_ultrasonic (OneOSUdfps.smali from build-udfps-smali.sh).

Patches Sensor.getFingerprintSensorPropertiesInternal (sensor type at HAL bind) and getSensorProperties()
(cached props SystemUI reads on every lock).

Usage: guest_udfps_optical_ui.py <smali root dir>
Prints the smali_* directory it changed.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = "Lcom/android/server/biometrics/sensors/fingerprint/aidl/OneOSUdfps;"
REL = os.path.join(
    "com", "android", "server", "biometrics", "sensors", "fingerprint", "aidl", "Sensor.smali"
)
HEAD = re.compile(
    r"^\.method public static getFingerprintSensorPropertiesInternal\("
    r"Landroid/hardware/biometrics/fingerprint/SensorProps;Ljava/util/List;Z\)"
    r"Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;$"
)
GET_PROPS = re.compile(
    r"^\.method public getSensorProperties\(\)"
    r"Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;$"
)
SENSOR_TYPE = re.compile(
    r"^\s*iget-byte v5, p0, Landroid/hardware/biometrics/fingerprint/SensorProps;->sensorType:B\s*$"
)
MARK = "# OneOS: optical UDFPS glyph for Pixel SystemUI on a Samsung ultrasonic host."
MSENSOR = (
    "Lcom/android/server/biometrics/sensors/fingerprint/aidl/Sensor;->"
    "mSensorProperties:Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;"
)


def find_sensor(root):
    hits = [
        os.path.join(d, f)
        for d, _, fs in os.walk(root)
        for f in fs
        if os.path.join(d, f).endswith(os.sep + REL)
    ]
    if len(hits) != 1:
        sys.exit(f"expected one {REL}, found {len(hits)}")
    return hits[0]


def method_body(lines, start):
    for k in range(start + 1, len(lines)):
        if lines[k].startswith(".method "):
            return lines[start:k]
        if lines[k].strip() == ".end method" and k > start:
            return lines[start : k + 1]
    return lines[start:]


def patch_internal(lines):
    heads = [i for i, l in enumerate(lines) if HEAD.match(l)]
    if len(heads) != 1:
        sys.exit(f"getFingerprintSensorPropertiesInternal found {len(heads)} times, expected once")
    i = heads[0]
    body = method_body(lines, i)
    if any(f"{HELPER}->sensorTypeForUi()I" in l for l in body):
        return False
    sens = [j for j in range(i, len(lines)) if SENSOR_TYPE.match(lines[j])]
    if len(sens) != 1:
        sys.exit(f"SensorProps.sensorType read not found once (found {len(sens)})")
    j = sens[0]
    lines[j + 1 : j + 1] = [
        "",
        f"    {MARK}",
        f"    invoke-static {{}}, {HELPER}->sensorTypeForUi()I",
        "",
        "    move-result v7",
        "",
        "    const/4 v8, -0x1",
        "",
        "    if-eq v7, v8, :oneos_udfps_sensor_type",
        "",
        "    int-to-byte v5, v7",
        "",
        "    :oneos_udfps_sensor_type",
    ]
    return True


def patch_get_sensor_properties(lines):
    if any(f"{HELPER}->applySensorPropertiesForUi(" in l for l in lines):
        return False
    heads = [i for i, l in enumerate(lines) if GET_PROPS.match(l)]
    if len(heads) != 1:
        sys.exit(f"getSensorProperties() found {len(heads)} times, expected once")
    i = heads[0]
    # find return-object after mSensorProperties iget
    ret = None
    for j in range(i, min(i + 12, len(lines))):
        if "return-object" in lines[j] and MSENSOR in "".join(lines[i:j + 1]):
            ret = j
            break
    if ret is None:
        sys.exit("getSensorProperties: expected iget mSensorProperties then return-object")
    lines[ret:ret] = [
        f"    invoke-static {{p0}}, {HELPER}->applySensorPropertiesForUi(Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;)V",
        "",
    ]
    return True


def main(root):
    path = find_sensor(root)
    lines = open(path).read().split("\n")
    changed = patch_internal(lines) | patch_get_sensor_properties(lines)
    if changed:
        open(path, "w").write("\n".join(lines))
    udfps = os.path.join(HERE, "OneOSUdfps.smali")
    helper_dir = os.path.dirname(path)
    helper_dest = os.path.join(helper_dir, "OneOSUdfps.smali")
    helper_changed = False
    if os.path.isfile(udfps):
        if not os.path.isfile(helper_dest) or open(udfps, "rb").read() != open(helper_dest, "rb").read():
            shutil.copyfile(udfps, helper_dest)
            helper_changed = True
    if not changed and not helper_changed:
        print("guest_udfps_optical_ui: already in this jar", file=sys.stderr)
        return
    if changed:
        print(
            "Sensor: optical UDFPS type at HAL bind and on getSensorProperties() for SystemUI",
            file=sys.stderr,
        )
    elif helper_changed:
        print("OneOSUdfps.smali refreshed in jar decode tree", file=sys.stderr)
    print(os.path.relpath(path, root).split(os.sep)[0])


if __name__ == "__main__":
    main(sys.argv[1])