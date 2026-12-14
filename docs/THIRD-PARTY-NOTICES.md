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
| Python packages | [Hash-locked package inventory](../images/zephyr-dev/requirements.lock); package metadata and licence files under `/opt/venv/lib/python3.12/site-packages`. `esptool` is GPL-2.0-or-later and is installed unmodified from PyPI |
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
