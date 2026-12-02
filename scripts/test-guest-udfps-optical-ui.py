#!/usr/bin/env python3
"""guest_udfps_optical_ui.py: optical UDFPS glyph when the host HAL reports ultrasonic."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCHER = ROOT / "switcher/patches/guest_udfps_optical_ui.py"
UDFPS = ROOT / "switcher/patches/OneOSUdfps.smali"
REL = Path(
    "smali/com/android/server/biometrics/sensors/fingerprint/aidl/Sensor.smali"
)
MARK = "# OneOS: optical UDFPS glyph for Pixel SystemUI on a Samsung ultrasonic host."


class GuestUdfpsOpticalUiTest(unittest.TestCase):
    @staticmethod
    def fixture():
        msensor = (
            "Lcom/android/server/biometrics/sensors/fingerprint/aidl/Sensor;->"
            "mSensorProperties:Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;"
        )
        return (
            ".class public Lcom/android/server/biometrics/sensors/fingerprint/aidl/Sensor;\n"
            ".method public static getFingerprintSensorPropertiesInternal("
            "Landroid/hardware/biometrics/fingerprint/SensorProps;Ljava/util/List;Z)"
            "Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;\n"
            "    .locals 8\n"
            "    iget-byte v5, p0, Landroid/hardware/biometrics/fingerprint/SensorProps;->sensorType:B\n"
            "    return-object p0\n"
            ".end method\n"
            ".method public getSensorProperties()Landroid/hardware/fingerprint/FingerprintSensorPropertiesInternal;\n"
            "    .locals 0\n"
            f"    iget-object p0, p0, {msensor}\n"
            "    return-object p0\n"
            ".end method\n"
        )

    @staticmethod
    def run_patcher(root):
        return subprocess.run(
            [sys.executable, "-I", str(PATCHER), str(root)],
            capture_output=True,
            text=True,
        )

    def test_patcher_hooks_sensor_type_and_copies_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / REL
            path.parent.mkdir(parents=True)
            path.write_text(self.fixture())
            result = self.run_patcher(root)
            self.assertEqual(0, result.returncode, result.stderr)
            patched = path.read_text()
            self.assertIn(MARK, patched)
            self.assertIn("sensorTypeForUi()I", patched)
            self.assertIn("applySensorPropertiesForUi(", patched)
            helper = root / REL.parent / "OneOSUdfps.smali"
            self.assertTrue(helper.is_file())
            self.assertEqual(UDFPS.read_text(), helper.read_text())

    def test_patcher_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / REL
            path.parent.mkdir(parents=True)
            path.write_text(self.fixture())
            self.assertEqual(0, self.run_patcher(root).returncode)
            second = self.run_patcher(root)
            self.assertEqual(0, second.returncode)
            self.assertIn("already in this jar", second.stderr)


if __name__ == "__main__":
    unittest.main()