# D03 · Installing two sample applications

[Issue #23](https://github.com/bsmokeee/ConcordNT/issues/23) asks for an ordinary way to install, find, run and remove supported applications. This is a two-package desktop experiment inside a disposable guest. The sample folder, search, confirmation prompts and Linux app run in the same local Tk session. No host file association, privileged helper or real desktop registration is involved.

## Try the interface

In a fresh guest prepared below, choose `demo`. Open **Files**, then double-click **Orbit Setup.msi** or **Sprout Setup.exe**. Review the name and scope. The first choice is **Cancel**. After installing, open **Start**, type part of the app name and press Enter. Close the sample window to finish. **Lab information** stays available alongside both apps. To remove a sample, select it in Start, choose **Uninstall** and confirm. Install it again to reuse the stored data. Tab, arrow keys, Space, Enter and Escape provide a keyboard path.

Only those two packages from the trusted local build are supported. Opening the loose `Orbit.exe` from Files is a refusal case. Running arbitrary downloads, parsing other installers and taking over file associations are outside this lab. #27 owns the desktop, #61 the general file-manager route and #83 and #88 the complete, accessible appearance and interaction work. This focused UI does not establish desktop fidelity or accessibility.

## What changes

| Step | Orbit · MSI | Sprout · EXE |
| --- | --- | --- |
| Build | Compile Orbit.exe, package it with wixl and check the file and product rows with msiinfo. | Compile a second edition of the program that can install and remove its own copy. |
| Install | Wine msiexec installs the embedded file per user. The separate [product-state check](https://learn.microsoft.com/en-us/windows/win32/api/msi/nf-msi-msiqueryproductstatew) must return 5 (installed). | The original setup executable copies itself to the local application folder. It refuses to overwrite a file. |
| Register and launch | Match the installed bytes to the original PE before writing a launch and uninstall record. Start runs the installed Orbit.exe. | Match Sprout.exe to the installer before registration. Start runs the installed copy without an install switch. |
| Uninstall | Wine msiexec removes the product. Require product state −1 and no executable. | Run the original setup with the removal switch and require no executable. |

The catalog chooses the pinned x64 runtime and an independent [B03 profile](../b03/README.md) for each sample. It checks file hashes again after the prompt. Metadata is checked against fixed records. A record cannot supply an arbitrary command. The Linux entry uses a native Tk window without a compatibility profile. Installer switches are internal. For these prompt-free packages, the desktop asks for permission and shows the result. MSI runs quietly with restarts disallowed. No administrator access is requested.

The desktop serializes operations and holds the B03 lock for each Wine client through server exit. The guest assumes one trusted user and one controller. An uninstall must remove the artifact before the catalog retires the record and moves the profile to `removed`. Reinstallation restores that profile and runs setup again. Failure can leave partial state and requires inspection or guest disposal. There is no automatic retry or transaction guarantee.

## Reproduce in isolation

Use a fresh disposable Ubuntu guest **without a NIC, shared folders or personal data**. Use the [B01 package and runtime checks](../../docs/experiments/b01-console-launch.md#reproduction-inputs), [B02 toolchain](../b02/README.md) and [Ubuntu snapshot](../../docs/experiments/a12-ubuntu-compiler-inputs.md). Stage `wixl`, `msitools`, `python3`, `python3-tk`, `xvfb`, `xauth`, `fonts-dejavu-core` and dependencies from that same snapshot. Verify the package hashes before boot. The apt install uses only local packages. Unpack the verified Wine archive separately from the test home. Copy this directory's six source files and executable [tools/app-state](../../tools/app-state) to `/lab/d03`.

I used Ubuntu Base 26.04.1 amd64 with QEMU TCG, one emulated CPU and 12 GiB of guest RAM. I pinned `msitools` and `wixl` 0.106+repack-2, Wine 11.0, MinGW-w64 GCC 13-posix, Ubuntu Python 3.14, Tk 8.6 and Xvfb 2:21.1.22-1ubuntu1.3. The stock Wine build and the distributor’s installer tools are separate inputs.

Use the unprivileged lab account `a04` with no supplementary groups and no new privileges, a fresh private home, a clean environment and `CONCORDNT_WINE_BIN` set to the verified Wine bin directory. The test checks the expected local application location for this account. Only use an isolated guest display. The automated run needs no user input.

```sh
bash -n /lab/d03/run.sh
timeout -k 8 560 xvfb-run -a -s "-screen 0 1024x768x24 -nolisten tcp" \
  /bin/bash /lab/d03/run.sh /lab/d03/app-state check
```

For manual evaluation use a separate fresh guest with a visible private display. Run `/bin/bash /lab/d03/run.sh /lab/d03/app-state demo` there. The launcher automatically prepares the files for the UI. A failed or timed-out run can leave processes and data behind in that guest. Discard it.

## Validation

I ran a preliminary backend check in a fresh guest. Both the guest test and VM exited 0. Orbit had product state 5 after installation and −1 after removal. Sprout reported a copy and removal. Both files matched their build inputs, both sample windows reported visible and both files were absent after removal. That preliminary check used explicit commands and did not test the desktop.

I then ran the integrated check in a second fresh guest. All seven staged inputs (including the B03 tool) matched the reviewed files. The expected installed package list matched all 232 rows. The test ran as UID 1208. The guest script and VM exited 0. All 22 recorded profile operations exited 0. The transport archive SHA-256 was `25f357aa8808f28f25b278da7b50bc751dbf46dcdecf03dc92638cba5854764a`.

The check generated double clicks and keystrokes inside Tk on Xvfb. Unsupported input, a missing runtime, both declined installs and a setup file changed after the prompt all stopped before profile creation. Both profiles were active together. The test opened the built-in Linux information window, searched for each sample, temporarily moved its setup file away and launched the installed program. The Win32 test mode requests a normal close after the window reports visible. It does not compare pixels or require input from a person.

The following lines come from the guest log. I omitted build traces and command lines.

```text
Orbit product state 5
Sprout copied
Orbit window visible
Orbit launched from search with setup absent
Sprout window visible
Sprout launched from search with setup absent
Orbit product state -1
Orbit removed with native entry and data preserved
Sprout removed
Sprout removed with native entry and data preserved
Orbit product state 5
Orbit product state -1
Orbit reinstalled with prior data and uninstalled again
Sprout copied
Sprout removed
Sprout reinstalled with prior data and uninstalled again
D03 desktop checks passed
```

I checked both declined removals, Sprout’s registration and data after removing Orbit, a sentinel outside both profiles and the absence of a default Wine prefix. The test compares installed bytes with the local build. It does not assume the MSI container repeats byte for byte. SHA-256 values for this run were `320fc78e8d4c3df9e3957098db6f424cf47e88463d0ebbde231b5315b950b34a` (Orbit.exe), `5bec8bf11ce19820e2c4109cad343f7de7f177a305d8a0661033abc93eadb4b5` (Orbit Setup.msi) and `cf52c28edc59fc462f008eb27ebb19e10a9cdd9aa17f82269555919b0ca49071` (Sprout Setup.exe). The separate manual session and broader shell integration remain untested.

## Provenance and limits

- I used stock Wine 11.0. The [Wine audit](../../docs/audits/wine-11.0/README.md) and the public mirror at `db11d0fe6a169c457e23d007e20404643d067aa8` cover [msiexec](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/programs/msiexec/msiexec.c) and the [install and remove actions](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/msi/action.c). License is LGPL-2.1-or-later with component exceptions.
- The [dependency ledger](../../docs/DEPENDENCY-LEDGER.md) scopes msitools separately. I reviewed [wixl package scope](https://github.com/GNOME/msitools/blob/c3a27719a83e138d31304078a3efcbd16d514f7d/tools/wixl/builder.vala) and [msiinfo export](https://github.com/GNOME/msitools/blob/c3a27719a83e138d31304078a3efcbd16d514f7d/tools/msiinfo.c) at `c3a27719a83e138d31304078a3efcbd16d514f7d`. The ledger records an LGPL-2.1-or-later default with exceptions. The guest uses the Ubuntu packages as separate tools. The upstream review pins identify design references, not exact distro build inputs or redistribution approval.
- Microsoft documents the [installer options](https://learn.microsoft.com/en-us/windows/win32/msi/standard-installer-command-line-options) and [installation contexts](https://learn.microsoft.com/en-us/windows/win32/msi/installation-context). No upstream source or binaries are included. The new fixture sources are MIT licensed.
- Separate state alone cannot confine a process. Wine can access guest user files. Checks assume trusted builds, stable inputs, intact parent directories and no concurrent substitution. Neither native Windows behavior, untrusted installers, crash recovery, persistent shell registration across logins nor production policy enforcement is qualified.
