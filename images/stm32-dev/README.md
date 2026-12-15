# stm32-dev

STM32 development tools for building, testing and flashing firmware.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Build your firmware](#build-firmware).
4. [Flash a binary on Linux](#flash-on-linux).
5. [Debug with OpenOCD and GDB](#debug-with-openocd-and-gdb).
6. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

After a stable release has been published, pull its versioned tag:

```sh
OWNER=djwinter29-oss
VERSION=1.2.3  # Example: choose an available repository release.
IMAGE="ghcr.io/$OWNER/stm32-dev:$VERSION"
docker pull "$IMAGE"
```

The package may not have a stable tag yet. Check the [GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/stm32-dev)
for available tags; forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/stm32-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag stm32-dev:local .
IMAGE=stm32-dev:local
```

## Environment

### Versions and reproducibility

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 26.04, multi-platform base digest pinned in the Dockerfile |
| Arm GNU Toolchain | 13.3.Rel1, checksum-verified |
| Rust | 1.100.1 with Cortex-M0+, M3, M4F/M7 and M33 targets |
| OpenOCD, ST-LINK tools, `gdb-multiarch` | Ubuntu packages; exact versions recorded in `/opt/os-packages.txt` |
| Python runtime | Ubuntu 26.04 package; exact version recorded in `/opt/os-packages.txt` |
| Ruby and Bundler | Ubuntu Ruby packages; Bundler 2.6.9 |
| Ceedling | 1.2.3 |
| Python tools | pytest, pyserial, pytest-timeout and ruff; version- and hash-locked |

Python package pins are in [requirements.lock](requirements.lock). Installed
Rust toolchains, Ruby gems, Python packages and OS packages are recorded in
`/opt/rust-toolchain.txt`, `/opt/ruby-packages.txt`,
`/opt/python-packages.txt` and `/opt/os-packages.txt`. Ubuntu packages receive
security updates on clean rebuilds, so use a published image digest when exact
reuse matters.

Native container platforms are **linux/amd64** and **linux/arm64**. CI validates
each architecture on its own runner. Examples use a POSIX shell; on Windows,
run them in WSL2. Hardware access instructions below assume Linux Docker Engine.

### Included tools

- Arm GNU cross-compiler, CMake, Ninja and `gdb-multiarch`.
- OpenOCD and ST-LINK utilities: `st-flash`, `st-info` and `st-util`.
- Rust, with `thumbv6m-none-eabi`, `thumbv7m-none-eabi`,
  `thumbv7em-none-eabihf` and `thumbv8m.main-none-eabihf`, plus clippy,
  rustfmt and llvm-tools.
- Ceedling and the hash-locked Python test tools.

## Limitations

CMSIS, STM32 HALs and TinyUSB are project dependencies and must be fetched by
each project. The image does not include physical boards, ST-LINK udev rules,
or the proprietary STM32CubeProgrammer, CubeMX and CubeIDE tools. Hardware
flashing is not exercised by image validation.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your project directory:

```sh
IMAGE=ghcr.io/OWNER/stm32-dev:VERSION

docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

The project is mounted at `/workspaces/project`; changes and build output stay
on the host. The container runs as the non-root `developer` user (UID/GID
`1000:1000`), so on Linux ensure it can write to the mounted project directory.

## Build firmware

Build commands depend on the project. Run its documented Make, CMake, Cargo or
other build command inside the container. A complete STM32 build also needs
the project's startup code, linker script, CMSIS/HAL dependencies and
board-specific configuration; these are not bundled in the image.

If your build produces an ELF file, convert it to the raw binary expected by
the flashing example:

```sh
arm-none-eabi-objcopy -O binary build/firmware.elf build/firmware.bin
```

Replace the input and output paths with your project's build artifacts. The
repository's [C smoke source](../../tests/stm32-smoke/main.c) and
[linker script](../../tests/stm32-smoke/link.ld) show the compiler/linker
flags used by the [validation script](../../scripts/validate-stm32.sh) for
Cortex-M4F and Cortex-M7. This smoke test is not a bootable application: it
does not provide startup code or a vector table. Validation also builds Rust
for the supported Cortex-M targets.

For a complete CMake/GNU Arm example with startup files, linker script and
build/flash targets, see this
[community STM32F4 Discovery template](https://github.com/ahessling/STM32F4Template).
It targets that specific board; adapt its MCU and probe configuration for your
hardware.

## Flash on Linux

Pass the connected ST-LINK USB device node to Docker. Use `lsusb` to find its
bus/device numbers and replace `001/004`. Install ST-LINK udev rules on the
host, and ensure the container user can access the node. This example assumes
your project produced `build/firmware.bin` and the MCU's flash starts at
`0x08000000`; confirm the address for your target.

```sh
IMAGE=ghcr.io/OWNER/stm32-dev:VERSION
DEVICE=/dev/bus/usb/001/004

docker run --rm --init \
  --device "$DEVICE" \
  --group-add "$(stat -c '%g' "$DEVICE")" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE" st-flash write build/firmware.bin 0x08000000
```

Docker Desktop may need additional USB passthrough tooling.

## Debug with OpenOCD and GDB

Start an interactive container with the ST-LINK device passed through. Replace
the image tag and USB path with your values:

```sh
IMAGE=ghcr.io/OWNER/stm32-dev:VERSION
DEVICE=/dev/bus/usb/001/004

docker run --rm -it --init \
  --device "$DEVICE" \
  --group-add "$(stat -c '%g' "$DEVICE")" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

OpenOCD needs one configuration for the debug probe and another for the MCU.
To keep board-specific settings with your project, create an `openocd.cfg` in
the project root. This example is for an STM32F4 target with an ST-LINK probe:

```text
source [find interface/stlink.cfg]
transport select swd
source [find target/stm32f4x.cfg]
```

For a non-F4 example, an STM32F1 board using ST-LINK would use
`target/stm32f1x.cfg` instead:

```text
source [find interface/stlink.cfg]
transport select swd
source [find target/stm32f1x.cfg]
```

Choose the interface file for your probe and the target file for your MCU;
the target configuration is based on the MCU family, not the board name. Keep
the selected configuration in the project's `openocd.cfg` so it is reviewed
and maintained alongside the firmware. List the configurations installed in
the image with:

```sh
find /usr/share/openocd/scripts/interface \
  /usr/share/openocd/scripts/target \
  -maxdepth 1 -type f -name '*.cfg' -print
```

Inside the container, start OpenOCD and GDB:

```sh
openocd -f openocd.cfg &
gdb-multiarch build/firmware.elf
```

At the GDB prompt, connect to OpenOCD and control the target:

```text
target extended-remote localhost:3333
monitor reset halt
load
monitor reset run
```

`load` programs the ELF through OpenOCD. The server's GDB port is 3333 by
default; see the [OpenOCD User's Guide](https://openocd.org/doc/html/) for
other targets and probe configurations.

### Troubleshooting hardware access

- If `st-info --probe` cannot see the probe, confirm it appears in host `lsusb`
  output, update `DEVICE` if its bus/device number changed, and start a new
  container. The host must also have suitable ST-LINK udev rules and
  permissions for the device node.
- If OpenOCD cannot connect to the target, check its output for configuration
  errors, confirm the selected interface and target match your probe and MCU,
  and verify that the board is powered.
- If GDB cannot connect to `localhost:3333`, confirm OpenOCD is still running
  and that its output reports the GDB server listening on port 3333.

## Validation

From the repository root, build the image and run the same validation script
used by CI:

```sh
docker buildx build --load \
  --file images/stm32-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag stm32-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  stm32-dev:local bash /repo/scripts/validate-stm32.sh
```

Validation checks the tool versions, compiles C and Rust smoke targets, runs
Ceedling and pytest, and confirms the ST-LINK/OpenOCD tools launch. It does not
flash a board or test USB access.

## Versioning and references

This image shares the repository release version: `v1.2.3` publishes it as
`stm32-dev:1.2.3` alongside all other images. See the root
[README](../../README.md) for shared release policy,
[CONTRIBUTING](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution
details.

- [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads)
- [OpenOCD User's Guide](https://openocd.org/doc/html/)
- [ST-LINK tools](https://github.com/stlink-org/stlink)
