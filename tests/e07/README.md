# E07 · One DXGI for Direct3D 11 and 12

For [#45](https://github.com/bsmokeee/ConcordNT/issues/45) I tested a single x64 process with one DXGI factory, both devices live and a separate swapchain for each. [D01](../d01/README.md) supplied the private display setup. I reused the [E01](../e01/README.md) DXVK and [E02](../e02/README.md) VKD3D-Proton bytes. The experiment uses a software Vulkan device and virtual displays in an isolated Linux guest.

## Observed in the guest

| Probe | Result |
| --- | --- |
| Adapter | llvmpipe (LLVM 22.1.2, 256 bits), IDs `10005:0000`, DXGI flags 0. Vulkan explicitly identified a CPU device. Index 1 returned DXGI_ERROR_NOT_FOUND. |
| Driver | Mesa `26.2.4-1ubuntu1~26.04.1`, Lavapipe, Vulkan API 1.4.354. |
| API identity | DXGI LUID `00000000.000003f4` matched on both paths. Wine 11.0 loaded DXVK 2.6.0 and VKD3D-Proton 3.2.0 build `16ff748bd71a866`. |
| Format support | D3D11 returned feature level `b000` (11.0) and RGBA8 flags `32fef3f3`. D3D12 creation at minimum 11.0 succeeded with RGBA8 Support1 `03fcd3f3`. These are the reported values, without a search for maximum levels. |
| Each swapchain | Windowed 160 × 112, resized 240 × 152, fullscreen 320 × 200, restored windowed 192 × 128. These are buffer dimensions. Present returned zero at every step, with counts 0 → 1 → 2 → 3 → 4 on each path. |
| Negative controls | Both invalid calls on each chain returned `887a0001`. The four subsequent presents per chain succeeded. |
| Virtual outputs | Sway and Xwayland reported one, two, then one active output. DXGI reported the same counts and desktop rectangles. Windows monitor counts after the two transitions were 2 and 1. |

**Display metadata gap.** DXVK logged absent EDID information on the virtual displays and used blank colorimetry data. This run supplies no basis for presenting HDR or VRR as available. Even the zero DXGI adapter flags do not establish a hardware GPU here. Use the driver evidence when reporting the software path.

## How I checked the path

1. [display.c](display.c) asks for IDXGIFactory4 and enumerates adapters until the first missing index. This specific guest must expose exactly one llvmpipe adapter. A lookup [by LUID](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_4/nf-dxgi1_4-idxgifactory4-enumadapterbyluid) must reproduce its name, vendor, device and flags. I check the adapter returned by D3D11 and the D3D12 device LUID against that selection. I also require RGBA8 render-target support from each device. A LUID identifies the adapter during this run only.
2. The [runner](run.sh) checks all four DLL hashes and the loader trace. I check the module containing the factory enumeration and both live Present methods, plus the D3D11 context and D3D12 command-list clear methods. The two [swapchain calls](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_2/nf-dxgi1_2-idxgifactory2-createswapchainforhwnd) supply the D3D11 device and D3D12 direct queue respectively.
3. Each flip-discard chain begins with two 160 × 112 RGBA8 buffers. I request an invalid [sync interval](https://learn.microsoft.com/en-us/windows/win32/api/dxgi/nf-dxgi-idxgiswapchain-present) of 5 and attempt to add the frame-latency waitable flag during [resize](https://learn.microsoft.com/en-us/windows/win32/api/dxgi/nf-dxgi-idxgiswapchain-resizebuffers). Both must return DXGI_ERROR_INVALID_CALL and leave the original dimensions usable.
4. I check the swapchain and actual buffer dimensions before every clear and [fullscreen state](https://learn.microsoft.com/en-us/windows/win32/api/dxgi/nf-dxgi-idxgiswapchain-setfullscreenstate) before every present. D3D11 recreates its render view and flushes the context. D3D12 uses the current back buffer, transitions it from present to render target and back, submits a command list and waits for its fence. I release buffer references before resizing. Each valid Present must return S_OK and increment its counter once.
5. Sway 1.11 starts one 960 × 640 headless output at (0, 0). Its private Xwayland server runs Wine’s X11 driver. After the D3D11 chain is destroyed, the program requests a second output. Sway creates one at (960, 0) sized 800 × 600. I run the D3D12 chain with both active, then disable the second after destroying that chain. For each change the shell checks Sway’s active names and RandR’s monitor count before acknowledging. The program pumps messages, checks the Windows count, and enumerates outputs on the original adapter. I observed matching rectangles in the logs. This covers re-enumeration across virtual topology changes. It does not test moving a live swapchain to another display, unplugging its active output or physical cables.

A successful call and counter increment establish application-visible progress. They do not measure scanout, frame cadence, latency or physical colors. The fullscreen state belongs to the API. No exclusive ownership of display hardware was demonstrated.

## Reproduce offline

Use the [D01 guest](../d01/README.md) and [E01 reproduction inputs](../e01/README.md#reproduction) with the same archived Ubuntu snapshot `20261228T000000Z`. I combined the 167 [D01 package rows](../d01/ubuntu-extra.tsv) and 107 [E01 rows](../e01/ubuntu-extra.tsv) by package name. All 87 common rows matched on version, architecture and the authenticated archive SHA-256. This gives 187 additions to the 122-package base. Verify the archive indexes and packages as in D01 and E01, install the union offline without recommends, compare every installed tuple and require empty audits. The final sorted TSV digest was `93d3057481aabdce5d3f9248975e1695dfea16025c42eddfe6da7f7c484efadc`.

I used QEMU TCG with one vCPU, 12 GiB RAM, Ubuntu Base 26.04.1 amd64 and B01’s unprivileged user. The VM had no NIC, host display, shared directories or physical GPU, audio or input devices. Use only a fresh disposable guest. The environment checks help prevent mistakes. The VM supplies isolation.

Stage LF copies of the two sources at `/lab/e07`, the [verified Wine package](../../docs/experiments/b01-console-launch.md#reproduction-inputs) at `/lab/wine.deb` and [E02’s x64 pair](../e02/README.md) at `/lab/vkd3d/d3d12.dll` and `/lab/vkd3d/d3d12core.dll`. Keep these administrator-owned. Run inside the guest as UID 1208, no supplementary groups or new privileges, in an empty private home with a clean environment.

```bash
set -eu
export PATH=/usr/bin:/bin HOME=/home/a04 LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0 E07_GUEST=isolated
sha256sum /lab/e07/*
bash -n /lab/e07/run.sh
uname -r
timeout -k 8 560 /bin/bash /lab/e07/run.sh
```

Discard the guest after the run, even on failure. I checked matching builds with GCC 13-posix, both empty package audits, loopback-only networking, source hashes and exit zero. The final SHA-256 below identifies my local run archive. That file may differ on repetition.

```text
79081afe2f511ee129e068d693d158f8ff0e896fbb813f9d2599d38b69324530  display.c
2cf414a06a93221c27a70788b2e76e94ba47c98f3381044bb0014bab16aa2a60  run.sh
c386ba60ce36c237b1fdf5652198f277c0f8909266a016d51d0dea662a90374a  display.exe
ed5105605beb9ada95c3e20d789189ea0af602dfb11a0443674c7d897e583174  evidence.tar.gz
```

## Upstream boundary

- I checked [Microsoft’s DXGI overview](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/dx-graphics-dxgi) and the linked contracts. I used DXVK 2.6.0 as packaged by Ubuntu. At [the upstream factory](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/dxgi/dxgi_factory.cpp), a device or queue supplies a compatible swapchain factory. I reviewed [adapter lookup](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/dxgi/dxgi_adapter.cpp), [output descriptors](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/dxgi/dxgi_output.cpp), [DXGI state and error handling](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/dxgi/dxgi_swapchain.cpp) and the [D3D11 presenter](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d11/d3d11_swapchain.cpp). The [E01 audit](../e01/README.md#upstream-evidence-and-limits) covers zlib and component-specific licenses, Wine, Mesa and Vulkan.
- VKD3D-Proton 3.2 documents a [shared DXGI](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/README.md). I checked the [swapchain implementation](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/swapchain.c), including the application-facing present count. See [E02](../e02/README.md) for the exact release asset, LGPL-2.1-or-later terms and dependency limits. The MIT fixtures are original. No upstream code, binaries or game assets are included.
- #44 retains package selection and redistribution review. Keep this DXGI paired with the tested modules. Recheck both paths before changing any pin. #50 should keep advertised flags separate from exercised features. No PE32, native Wine Wayland driver, physical hotplug, multi-GPU choice, HDR, VRR, Windows parity, hardware performance or game results are inferred.
