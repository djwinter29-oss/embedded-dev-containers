# stm32-dev

STM32 development image: build, flash and test firmware in one container.

| Component | Version |
| --- | --- |
| Arm GNU Toolchain (`arm-none-eabi`) | 13.3.Rel1 (checksum-verified, `tools-sha256.sum`) |
| OpenOCD, `stlink-tools` (`st-flash`, `st-info`, `st-util`), `gdb-multiarch` | Ubuntu 24.04 packages (see `/opt/os-packages.txt`) |
| Rust | 1.100.1 with `thumbv6m-none-eabi`, `thumbv7m-none-eabi`, `thumbv7em-none-eabihf`, `thumbv8m.main-none-eabihf`, clippy, rustfmt, llvm-tools |
| Ceedling | 1.2.3 |
| Python tools | pytest, pyserial, pytest-timeout, ruff (hash-locked in `/opt/venv`) |

CMSIS, HAL and TinyUSB are fetched by each project. STM32CubeProgrammer, CubeMX
and CubeIDE are proprietary and not included.

## Usage

```bash
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  ghcr.io/OWNER/stm32-dev:VERSION
```

Flashing needs USB access: add `--device /dev/bus/usb` and install ST-LINK udev
rules on the host. Hardware access is not exercised by the validation script,
which only checks that the tools run.

## Validation

```bash
docker buildx build --load -f images/stm32-dev/Dockerfile -t stm32-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  stm32-dev:local bash /repo/scripts/validate-stm32.sh
```
