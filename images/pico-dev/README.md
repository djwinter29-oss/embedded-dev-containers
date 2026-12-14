# pico-dev

Raspberry Pi Pico (RP2040 and RP2350) development image. It contains everything
needed to build, flash and test Pico firmware in one container.

| Component | Version |
| --- | --- |
| Pico SDK (with submodules) | 2.3.0 (`/opt/pico-sdk`, `PICO_SDK_PATH`) |
| Arm GNU Toolchain (`arm-none-eabi`) | 13.3.Rel1 |
| picotool | 2.3.1 (Raspberry Pi `pico-sdk-tools` release) |
| OpenOCD | Raspberry Pi fork 0.12.0+dev (`pico-sdk-tools` release) |
| Rust | 1.100.1 with `thumbv6m-none-eabi`, `thumbv8m.main-none-eabihf`, `riscv32imac-unknown-none-elf`, clippy, rustfmt, llvm-tools |
| Ceedling | 1.2.3 (Unity, CMock) |
| Python tools | pytest, pyserial, pytest-timeout, ruff (hash-locked in `/opt/venv`) |

Tool archives are checksum-verified; see `tools-sha256.sum`.

## Usage

```bash
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  ghcr.io/OWNER/pico-dev:VERSION

cmake -S . -B build -G Ninja -DPICO_BOARD=pico
cmake --build build
cmake -S . -B build-pico2 -G Ninja -DPICO_BOARD=pico2
```

Flashing needs USB access: add `--device /dev/bus/usb` (or the specific
`/dev/ttyACM*`) and install the Raspberry Pi udev rules on the host. Hardware
flashing is not exercised by the validation script.

## Validation

```bash
docker buildx build --load -f images/pico-dev/Dockerfile -t pico-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  pico-dev:local bash /repo/scripts/validate-pico.sh
```

The script builds a minimal C project for `pico` and `pico2`, builds Rust for
Cortex-M0+, Cortex-M33 and RISC-V, runs Ceedling and runs a pytest test.

Not included: `probe-rs`, `elf2uf2-rs`, SDK examples and proprietary tools.
