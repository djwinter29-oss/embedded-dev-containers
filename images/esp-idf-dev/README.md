# esp-idf-dev

ESP32-family development image (C with ESP-IDF, Rust with espup, pytest).

| Component | Version |
| --- | --- |
| ESP-IDF | 5.5.6 (`/opt/esp-idf`, `IDF_PATH`); targets esp32, esp32s2, esp32s3, esp32c3, esp32c6 |
| IDF tools | Xtensa and RISC-V GCC, GDB, OpenOCD (ESP32 fork), esptool; installed by IDF's `install.sh` into `/opt/esp-tools` |
| Rust | 1.100.1 (`riscv32imc`/`riscv32imac` targets) plus the Xtensa `esp` toolchain 1.100.0.0 for esp32/esp32s2/esp32s3 via espup 0.19.0 (checksum-verified) |
| Ceedling | 1.2.3 |
| Python tools | pytest, pyserial, pytest-timeout, ruff (hash-locked in `/opt/venv`) |

ESP-IDF's own Python environment is installed by `install.sh` from Espressif's
constraint files and is not hash-locked.

## Usage

```bash
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  ghcr.io/OWNER/esp-idf-dev:VERSION

. "$IDF_PATH/export.sh"
idf.py set-target esp32s3 && idf.py build
```

Rust on Xtensa: `cargo +esp build -Zbuild-std=core --target xtensa-esp32s3-none-elf`.
Do not source `/opt/export-esp.sh` before `export.sh`; keep IDF's compiler first
on `PATH` (espup's newer GCC fails IDF's version check).

Flashing needs `--device /dev/ttyUSB0` (or `/dev/ttyACM0`) and host serial
permissions; hardware access is not exercised by validation. Run as the default
`developer` user (UID 1000); other UIDs cannot write the Cargo cache.

## Validation

```bash
docker buildx build --load -f images/esp-idf-dev/Dockerfile -t esp-idf-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  esp-idf-dev:local bash /repo/scripts/validate-esp-idf.sh
```

The script builds a hello-world IDF app for esp32, esp32s3 and esp32c3, builds
Rust for two Xtensa targets and RISC-V, and runs Ceedling and pytest.
The image is large (about 7.6 GB on ARM64).
