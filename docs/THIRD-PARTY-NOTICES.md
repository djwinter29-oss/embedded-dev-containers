# Third-party components

The repository's [MIT licence](../LICENSE) covers repository-authored material only.
It does not replace the terms of software installed in a container.

| Component | Upstream source / licence information |
| --- | --- |
| Pico SDK, picotool, Raspberry Pi OpenOCD | [pico-sdk](https://github.com/raspberrypi/pico-sdk) (BSD-3-Clause, with submodules such as TinyUSB and mbedtls under their own licences); [pico-sdk-tools binaries](https://github.com/raspberrypi/pico-sdk-tools) (picotool BSD-3-Clause; OpenOCD GPL-2.0-or-later, unmodified upstream release) |
| OpenOCD, stlink-tools (Ubuntu packages) | OpenOCD GPL-2.0-or-later; [stlink](https://github.com/stlink-org/stlink) BSD-3-Clause; see `/usr/share/doc/*/copyright` |
| ESP-IDF, Espressif toolchains, esp-rs (espup) | [ESP-IDF](https://github.com/espressif/esp-idf) (Apache-2.0, with submodules under their own licences); Espressif crosstool-NG/OpenOCD/clang builds downloaded by `install.sh` and `espup` (GPL/LLVM licences; see tool directories in `/opt/esp-tools` and `/opt/rustup`); [espup](https://github.com/esp-rs/espup) (MIT/Apache-2.0) |
| Arm GNU Toolchain, Rust (rustup) | [Arm GNU Toolchain licences](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) (GPL with runtime exceptions); [Rust licensing](https://www.rust-lang.org/policies/licenses) (MIT/Apache-2.0) |
| Ubuntu packages | [Ubuntu licensing](https://ubuntu.com/legal/intellectual-property-policy); package-specific `/usr/share/doc/*/copyright` inside the image |
| Debian packages and official Rust base | [Debian licensing](https://www.debian.org/legal/licenses/) and [official image build sources](https://github.com/rust-lang/docker-rust); retain package copyright files |
| Rust, Cargo, Clippy, rustfmt and LLVM tools | [Rust source and licensing](https://github.com/rust-lang/rust); component licences include MIT, Apache-2.0 and LLVM exceptions |
| Ceedling, Unity, CMock and Ruby dependencies | [Ceedling](https://github.com/ThrowTheSwitch/Ceedling) and [locked gem inventory](../images/embedded-c-dev/Gemfile.lock); retain the bundled frameworks' and each gem's licences |
| Zephyr, Ztest and its FFF integration | [Zephyr source](https://github.com/zephyrproject-rtos/zephyr), including its `LICENSE`, `LICENSES` and source SPDX notices |
| Zephyr modules | Pinned upstream repositories in `/opt/zephyrproject/zephyr/west.yml`; retain each fetched project's licence and notices |
| Zephyr SDK, GNU toolchains, QEMU, OpenOCD and libraries | [SDK source and release](https://github.com/zephyrproject-rtos/sdk-ng/tree/v1.0.1); component-specific licences, including GPL/LGPL and runtime exceptions where applicable |
| Python packages | Per-image [requirements locks](../images/); package metadata and licence files under `/opt/venv/lib/python*/site-packages`. `esptool` is GPL-2.0-or-later and is installed unmodified from PyPI |
| GCC/gcov, LCOV and gcovr | [GCC copying conditions](https://gcc.gnu.org/onlinedocs/gcc/Copying.html), [LCOV](https://github.com/linux-test-project/lcov) and [gcovr](https://github.com/gcovr/gcovr); retain package licences and corresponding-source information |
| clang-format, clang-tidy and cppcheck | [LLVM licensing](https://llvm.org/docs/DeveloperPolicy.html#license) and [cppcheck source/licence](https://github.com/danmar/cppcheck); distribution copyright files are under `/usr/share/doc/*/copyright` |
| Node.js | [Node.js source and third-party licences](https://github.com/nodejs/node/blob/main/LICENSE); distribution package notices apply |
| Playwright, Chromium headless shell and FFmpeg | [Playwright](https://github.com/microsoft/playwright) (Apache-2.0); [Chromium licensing](https://chromium.googlesource.com/chromium/src/+/main/LICENSE); [FFmpeg legal information](https://ffmpeg.org/legal.html). Retain bundled notices under `/opt/ms-playwright` and Playwright's installed driver package; review the actual downloaded builds' redistribution terms |
| Espressif HAL (`hal_espressif`) | Pinned in the Zephyr manifest; includes Apache-2.0 and other component licences. Proprietary Wi-Fi/Bluetooth blobs are not bundled |

Upstream packages have different redistribution obligations. In particular,
retaining notices alone is not necessarily sufficient for GPL/LGPL binaries.
Before distributing a release, review the actual included versions and provide
complete corresponding source and any required build scripts/offers through a
compliant distribution mechanism. For SDK components, start from the matching
sdk-ng tag and its pinned component sources/submodules; a link alone is not a
substitute for satisfying applicable source-distribution obligations.

Do not remove upstream licence files to reduce image size. Include a release
note identifying the source commit, SDK release, image digest and the source
availability mechanism used for that release. The package inventories in
`/opt/os-packages.txt`, `/opt/python-packages.txt` and
`/opt/zephyrproject/west-resolved.yml` (Zephyr), `/opt/ruby-packages.txt` (C/C++)
and `/opt/rust-toolchain.txt` (Rust) assist this review; they are not a legal
compliance certification or a complete SBOM.
