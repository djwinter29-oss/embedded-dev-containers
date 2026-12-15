# syntax=docker/dockerfile:1.7
FROM rust:1.100.1-slim-bookworm@sha256:e7e97f5b70b6b2ddad4aa07a235d2cf56863618ea254483aebf9e93fbac6f3bc

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates gdb-multiarch git libssl-dev libudev1 \
        libusb-1.0-0 nodejs pkg-config python3 python3-venv \
    && rm -rf /var/lib/apt/lists/*

ARG RUST_VERSION=1.100.1
RUN test "$(rustc --version | cut -d ' ' -f 2)" = "${RUST_VERSION}" \
    && rustup component add clippy rustfmt llvm-tools \
    && rustup target add \
        thumbv6m-none-eabi thumbv7m-none-eabi thumbv7em-none-eabihf \
        riscv32imac-unknown-none-elf \
    && rustup show > /opt/rust-toolchain.txt \
    && groupadd --gid 1000 developer \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash developer \
    && mkdir -p /workspaces /home/developer/.cargo \
    && chown developer:developer /workspaces /home/developer/.cargo

# Toolchains stay shared and read-only; dependency caches belong to the user.
ENV CARGO_HOME=/home/developer/.cargo \
    RUSTUP_AUTO_INSTALL=0 \
    VIRTUAL_ENV=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

COPY images/embedded-rust-dev/requirements.lock /tmp/requirements.lock
RUN python3 -m venv "${VIRTUAL_ENV}" \
    && pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* \
    && pip freeze > /opt/python-packages.txt \
    && dpkg-query -W > /opt/os-packages.txt \
    && rm /tmp/requirements.lock

USER 1000:1000
WORKDIR /workspaces

ARG IMAGE_VERSION=dev
ARG SOURCE_URL=https://github.com/djwinter29-oss/embedded-dev-containers
ARG VCS_REF=unknown
ARG DOCUMENTATION_REF=main
ARG BUILD_DATE
LABEL org.opencontainers.image.title="embedded-rust-dev" \
      org.opencontainers.image.description="Embedded Rust development with Cortex-M/RISC-V targets, Clippy, rustfmt, LLVM tools and Python test tools. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-rust-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-rust-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
