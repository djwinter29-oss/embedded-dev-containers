# Third-party components

The repository's [MIT licence](LICENSE) covers repository-authored material only.
It does not replace the terms of software installed in a container.

| Component | Upstream source / licence information |
| --- | --- |
| Ubuntu packages | [Ubuntu licensing](https://ubuntu.com/legal/intellectual-property-policy); package-specific `/usr/share/doc/*/copyright` inside the image |
| Debian packages and official Rust base | [Debian licensing](https://www.debian.org/legal/licenses/) and [official image build sources](https://github.com/rust-lang/docker-rust); retain package copyright files |
| Rust, Cargo, Clippy, rustfmt and LLVM tools | [Rust source and licensing](https://github.com/rust-lang/rust); component licences include MIT, Apache-2.0 and LLVM exceptions |
| Ceedling, Unity, CMock and Ruby dependencies | [Ceedling](https://github.com/ThrowTheSwitch/Ceedling) and [locked gem inventory](images/embedded-c-dev/Gemfile.lock); retain the bundled frameworks' and each gem's licences |
| Zephyr, Ztest and its FFF integration | [Zephyr source](https://github.com/zephyrproject-rtos/zephyr), including its `LICENSE`, `LICENSES` and source SPDX notices |
| Zephyr modules | Pinned upstream repositories in `/opt/zephyrproject/zephyr/west.yml`; retain each fetched project's licence and notices |
| Zephyr SDK, GNU toolchains, QEMU, OpenOCD and libraries | [SDK source and release](https://github.com/zephyrproject-rtos/sdk-ng/tree/v1.0.1); component-specific licences, including GPL/LGPL and runtime exceptions where applicable |
| Python packages | [Hash-locked package inventory](images/zephyr-dev/requirements.lock); package metadata and licence files under `/opt/venv/lib/python3.12/site-packages` |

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
