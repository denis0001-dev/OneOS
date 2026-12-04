#!/system/bin/sh
# One UI: KernelSU manager, OneOS, shell and Termux get full root on the host.
# Restores individual grants from the switch baseline, then core profiles.
# Run at switch preflight (after restore-host-grants) and after every return.
set -eu
S=${STAGE:-/data/local/tmp/oneos}
if [ "$(id -u)" != 0 ]; then
    exec su 0 sh "$0" "$@"
fi
GR="$S/guest_root"
[ -x "$GR" ] || { echo "host_ksu_grants: no $GR" >&2; exit 1; }
# Restore individual package grants recorded at the last switch baseline.
B="$S/tmp/guest_runtime_baseline"
if [ -f "$B/root" ]; then
    while read -r kind uid _; do
        case "$kind" in
            allow)
                case "$uid" in ''|*[!0-9]*) continue ;; esac
                pkg=$(awk -v u="$uid" '$2==u {print $1; exit}' /data/system/packages.list)
                [ -n "$pkg" ] && "$GR" --host-grant "$pkg" 2>/dev/null || true
                ;;
        esac
    done < "$B/root"
    echo "host_ksu_grants: individual grants restored from switch baseline"
elif [ -f "$B/grant-packages.txt" ]; then
    while read -r pkg; do
        [ -n "$pkg" ] || continue
        "$GR" --host-grant "$pkg" 2>/dev/null || true
    done < "$B/grant-packages.txt"
    echo "host_ksu_grants: package grants restored from switch baseline"
fi
if ! "$GR" --host-grant-core; then
    echo "host_ksu_grants: one or more core grants failed" >&2
    exit 1
fi
echo "host_ksu_grants: core KernelSU profiles granted on One UI"
