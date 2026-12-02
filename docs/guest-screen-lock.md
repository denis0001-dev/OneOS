# The guest's own screen lock

A guest system shares the phone's gatekeeper, weaver and keystore daemon with One UI, so its
framework refuses to set a screen lock: a lock set there would be enrolled for user 0 on the
phone itself (`switcher/patches/guest_no_gatekeeper.py`, `guest_no_weaver.py`). Until now a guest
therefore had no lock screen credential at all.

`switcher/patches/guest_local_lock.py` gives the guest a lock of its own: a PIN, pattern or
password set in the guest's Settings as usual, kept and checked inside the guest. The idea came
from pull request #152 by @vdcoolok.

## What it is

- **A privacy lock for the guest's lock screen.** Somebody who picks up the phone while the guest
  is running cannot get past its lock screen without the PIN.
- The record is one line in the guest's `/data/system/oneos_guest_lock` (on the phone:
  `/data/local/tmp/oneos/data/system/`): a salted PBKDF2-HMAC-SHA256 hash (100,000 rounds), never
  the credential. It belongs to that guest system's data and goes away with it.
- Wrong tries are counted on disk before the credential is looked at: 30 s after the 5th and 10th
  wrong try, 30 s after every try from the 11th, from the 40th twice as long every ten tries
  (1 min, 2 min, ... about 8.5 hours), one day from the 140th. Count and wait survive a restart
  of the guest.
- Changing or removing the lock needs the current one.

## What it is not

- **Not protection for the data.** A restart of the phone always lands in One UI, which has no
  screen lock while OneOS is in use; with root there, the guest's files and the lock record are
  within reach. The guest's storage is not encrypted with this lock.
- **Fingerprint unlock (host enrollments only).** On Pixel- and ColorOS-in-Samsung sets built with
  `guest_force_aidl_fingerprint.py`, prints enrolled in One UI can unlock the guest: templates stay in
  the host TEE; `guest_prepare.sh` mirrors enrollment metadata. **New fingerprint or face enroll in
  the guest** still needs a gatekeeper token the guest does not use.
- **Not a keystore device credential.** Keys or passkeys that need the phone's gatekeeper auth
  token still behave as on an unsecured guest. When a guest lock is set, apps that use
  BiometricPrompt with device credential (e.g. adding a second Google account) can ask for that
  guest PIN; verification stays in the guest lock record, not the gatekeeper.
- Nothing of it reaches the phone: no gatekeeper enrolment, no weaver slot, no auth token, no
  keystore call. One UI's lock state is exactly what it was before the session.

## Forgotten

From One UI, with root:

```
su -c 'rm -f /data/local/tmp/oneos/data/system/oneos_guest_lock /data/local/tmp/oneos/data/system/oneos_guest_lock.tries'
```

The guest starts without a lock the next time.

## Which systems have it

| System | Set | From |
| --- | --- | --- |
| ColorOS on the Z Folds (Find N6) | `n6-f8u`, n6g r16 | 0.4.94 |
| ColorOS IN (Find X9 Ultra) | `x9u-in-sultra`, x9u_in r71 | 0.4.95 |
| HyperOS | `hyper-f8u`, hyperos r26 | 0.4.95 |
| Nothing OS | `nothing-f8u`, nothing r33 | 0.4.95 |
| OriginOS | `originos`, originos_cn r18 | 0.4.95 |
| Infinity-X | `infinityx` | after 0.4.96 (`2edec71`) |
| Pixel 9 Pro XL (komodo) | `pixel9-sultra` | 0.5.34 guest lock; host fingerprint unlock with the biometric patch chain (`guest_force_aidl_fingerprint.py` et al., 2026-11-22). In-display **glyph** uses `guest_udfps_location.py` + `oneos_udfps` / `oneos_udfps_phys`: sysfs geometry is in the panel's physical pixels, then scaled to One UI's width **and height** (`host_display`) and again after boot to guest `wm size` (UI activator). `Sensor.getSensorProperties()` re-applies those locations when SystemUI reads cached props (blank first lock, clipped overlay when coords were wrong). Optional `guest_udfps_optical_ui.py` on ultrasonic hosts. |

The 0.4.95 sets were made with `scripts/patch-built-jar.sh` from the jars of the revision before
(only `services_patched.jar` and the hash list differ) and had not run on a phone when they were
uploaded. Infinity-X was added after 0.4.96: its public verification and credential-type wrappers
use no local registers and reuse `p0` for the result, shapes the patcher now supports. Not yet: the other Pixel images (Fold / Pixel 11) and OxygenOS 16 unless rebuilt the same way.

## How it is built

`guest_local_lock.py` runs in `scripts/make-overlays.sh` after the gatekeeper guard and makes six
changes to `services.jar`, all or none; a framework of another shape is left as it is (no guest
lock there):

| Where | Change |
| --- | --- |
| `LockSettingsService.setLockCredentialInternal` | the guest lock is asked first, in front of the gatekeeper guard; with no guest lock and nothing to set, the guard answers as before |
| `LockSettingsService.doVerifyCredential` | with a guest lock set, its record answers: match, wrong (with the wait), or "try again in" |
| `LockSettingsService.getCredentialType` | the guest lock's type for the lock screen and Settings; the service's own state stays "none", so storage and keys are handled as without a lock |
| `LockSettingsService.enforceFrpNotActive` | off: in a guest "FRP active" only says that One UI's FRP secret could not be read (`guest_pdb_init_survives.py`), and the only lock behind the check is the guest's own record |
| `TrustManagerService.notifyKeystoreOfDeviceLockState` | a locked guest is not reported to the phone's keystore daemon (it would drop user 0's unlocked-device keys until the phone itself is unlocked) |
| `biometrics.PreAuthInfo` | with a guest lock, apps' credential prompts see device credential available (`OneOSGuestLock.deviceCredentialAvailable`); with no guest lock, none (gatekeeper token path) |

The checks themselves are in `OneOSGuestLock` (`switcher/patches/OneOSGuestLock.java`, one class,
only `java.*` and `javax.crypto`); `scripts/build-guest-lock-smali.sh` turns it into the smali the
patcher adds. Every call into it from the framework is inside a try range, so a class that cannot
be loaded leaves the framework as it was.

Tests: `python3 scripts/test-guest-local-lock.py` (the patcher on a small smali tree, the class on
the JVM, the wiring).
