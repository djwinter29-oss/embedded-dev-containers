# Third-party components

The repository's [MIT licence](LICENSE) covers repository-authored material only.
It does not replace the terms of software installed in a container.

| Component | Upstream source / licence information |
| --- | --- |
| Ubuntu packages | [Ubuntu licensing](https://ubuntu.com/legal/intellectual-property-policy); package-specific `/usr/share/doc/*/copyright` inside the image |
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
`/opt/zephyrproject/west-resolved.yml` assist this review; they are not a legal
compliance certification or a complete SBOM.
