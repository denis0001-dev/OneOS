#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SERIAL="${ANDROID_SERIAL:-$(adb devices | awk 'NR>1 && $2=="device" {print $1; exit}')}"
[ -n "$SERIAL" ] || { echo "no adb device"; exit 1; }
SVC="$ROOT/out/overlays_pixel_komodo_r20/services_patched.jar"
[ -f "$SVC" ] && adb -s "$SERIAL" push "$SVC" /data/local/tmp/services_patched.live.jar
for f in guest_bind_patched_jars.sh live-guest-lock-reload.sh guest_start.sh; do
  adb -s "$SERIAL" push "$ROOT/switcher/assets/$f" "/data/local/tmp/oneos_$f" 2>/dev/null ||
    adb -s "$SERIAL" push "$ROOT/switcher/assets/$f" "/data/local/tmp/$f"
done
adb -s "$SERIAL" push "$ROOT/out/tmp-live-fp-patch.sh" /data/local/tmp/tmp-live-fp-patch.sh 2>/dev/null || true
adb -s "$SERIAL" shell "su -M -c '
  ST=/data/local/tmp/oneos
  cp /data/local/tmp/guest_bind_patched_jars.sh \$ST/ 2>/dev/null || cp /data/local/tmp/oneos_guest_bind_patched_jars.sh \$ST/guest_bind_patched_jars.sh
  cp /data/local/tmp/guest_start.sh \$ST/guest_start.sh
  cp /data/local/tmp/guest_start.sh \$ST/data/guest_start.sh
  chmod 755 \$ST/guest_bind_patched_jars.sh \$ST/guest_start.sh \$ST/data/guest_start.sh
  if [ -f /data/local/tmp/tmp-live-fp-patch.sh ]; then
    chmod 755 /data/local/tmp/tmp-live-fp-patch.sh
    /system/bin/sh /data/local/tmp/tmp-live-fp-patch.sh
  else
    STAGE=\$ST sh /data/local/tmp/live-guest-lock-reload.sh || STAGE=\$ST sh \$ST/live-guest-lock-reload.sh
  fi
'"
