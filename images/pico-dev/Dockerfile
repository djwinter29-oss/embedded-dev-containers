# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# OS tools receive security fixes on clean rebuilds; other inputs are pinned.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates clang-format clang-tidy cmake cppcheck curl \
        gdb-multiarch git lcov \
        libcap2 libftdi1-2 libhidapi-hidraw0 libusb-1.0-0 libudev1 \
        ninja-build nodejs pkg-config python3 python3-venv ruby ruby-dev xz-utils \
    && rm -rf /var/lib/apt/lists/*

COPY images/pico-dev/tools-sha256.sum /tmp/tools-sha256.sum

# Arm GNU Toolchain, picotool and the Raspberry Pi OpenOCD fork (RP2040/RP2350 support).
ARG ARM_GNU_VERSION=13.3.rel1
ARG PICOTOOL_VERSION=2.3.1
ARG SDK_TOOLS_TAG=v2.3.1-0
ARG OPENOCD_ARCHIVE_VERSION=0.12.0+dev
# hadolint ignore=DL3003
RUN set -eu; \
    case "$(uname -m)" in \
        x86_64) arm_arch=x86_64; tool_arch=x86_64-lin ;; \
        aarch64) arm_arch=aarch64; tool_arch=aarch64-lin ;; \
        *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;; \
    esac; \
    arm_file="arm-gnu-toolchain-${ARM_GNU_VERSION}-${arm_arch}-arm-none-eabi.tar.xz"; \
    picotool_file="picotool-${PICOTOOL_VERSION}-${tool_arch}.tar.gz"; \
    openocd_file="openocd-${OPENOCD_ARCHIVE_VERSION}-${tool_arch}.tar.gz"; \
    cd /tmp; \
    curl -fsSL --retry 3 -o "${arm_file}" \
        "https://developer.arm.com/-/media/Files/downloads/gnu/${ARM_GNU_VERSION}/binrel/${arm_file}"; \
    for f in "${picotool_file}" "${openocd_file}"; do \
        curl -fsSL --retry 3 -o "${f}" \
            "https://github.com/raspberrypi/pico-sdk-tools/releases/download/${SDK_TOOLS_TAG}/${f//+/%2B}"; \
    done; \
    grep -F -e "  ${arm_file}" -e "  ${picotool_file}" -e "  ${openocd_file}" tools-sha256.sum | sha256sum -c -; \
    mkdir -p /opt/arm-gnu-toolchain /opt/picotool /opt/openocd; \
    tar -xJf "${arm_file}" -C /opt/arm-gnu-toolchain --strip-components=1; \
    tar -xzf "${picotool_file}" -C /opt/picotool; \
    tar -xzf "${openocd_file}" -C /opt/openocd; \
    rm -rf /tmp/*.tar.* /tmp/tools-sha256.sum \
        /opt/arm-gnu-toolchain/share/doc /opt/arm-gnu-toolchain/share/info /opt/arm-gnu-toolchain/share/man

# The SDK revision is the commit behind the release tag; submodules are shallow.
ARG PICO_SDK_VERSION=2.3.0
ARG PICO_SDK_REVISION=98a542c1a62fb549ffb5d66a3e5892b06276b670
RUN git init -q /opt/pico-sdk \
    && git -C /opt/pico-sdk remote add origin https://github.com/raspberrypi/pico-sdk.git \
    && git -C /opt/pico-sdk fetch -q --depth 1 origin "${PICO_SDK_REVISION}" \
    && git -C /opt/pico-sdk checkout -q FETCH_HEAD \
    && git -C /opt/pico-sdk submodule update -q --init --depth 1 \
    && grep -q "PICO_SDK_VERSION_MAJOR 2" /opt/pico-sdk/pico_sdk_version.cmake \
    && find /opt/pico-sdk -name .git -prune -exec rm -rf {} + \
    && git config --system --add safe.directory /opt/pico-sdk

# Rust toolchain for RP2040 (Cortex-M0+) and RP2350 (Cortex-M33 and Hazard3 RISC-V).
ARG RUSTUP_VERSION=1.29.3
ARG RUST_VERSION=1.100.1
ENV RUSTUP_HOME=/opt/rustup \
    CARGO_HOME=/home/developer/.cargo \
    RUSTUP_AUTO_INSTALL=0
RUN set -eu; \
    case "$(uname -m)" in \
        x86_64) triple=x86_64-unknown-linux-gnu; sum=b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55 ;; \
        aarch64) triple=aarch64-unknown-linux-gnu; sum=9f608c142e0e38a78957d0661ba1dfaf0b6fb37184cfaa4b9a0aa57af6184282 ;; \
    esac; \
    curl -fsSL --retry 3 -o /tmp/rustup-init \
        "https://static.rust-lang.org/rustup/archive/${RUSTUP_VERSION}/${triple}/rustup-init"; \
    echo "${sum}  /tmp/rustup-init" | sha256sum -c -; \
    chmod +x /tmp/rustup-init; \
    CARGO_HOME=/opt/cargo /tmp/rustup-init -y --no-modify-path --profile minimal \
        --default-toolchain "${RUST_VERSION}" \
        -c clippy -c rustfmt -c llvm-tools \
        -t thumbv6m-none-eabi -t thumbv8m.main-none-eabihf -t riscv32imac-unknown-none-elf; \
    rm /tmp/rustup-init; \
    /opt/cargo/bin/rustup show > /opt/rust-toolchain.txt

ARG BUNDLER_VERSION=2.6.9
ARG CEEDLING_VERSION=1.2.3
ENV VIRTUAL_ENV=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    GEM_HOME=/opt/gems \
    BUNDLE_GEMFILE=/opt/ceedling/Gemfile \
    BUNDLE_FROZEN=true \
    PICO_SDK_PATH=/opt/pico-sdk \
    PICO_TOOLCHAIN_PATH=/opt/arm-gnu-toolchain \
    picotool_DIR=/opt/picotool/picotool \
    OPENOCD_SCRIPTS=/opt/openocd/scripts \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8
ENV PATH="/opt/cargo/bin:/opt/venv/bin:/opt/gems/bin:/opt/arm-gnu-toolchain/bin:/opt/picotool/picotool:/opt/openocd:${PATH}"

COPY images/pico-dev/Gemfile images/pico-dev/Gemfile.lock /opt/ceedling/
COPY images/pico-dev/requirements.lock /tmp/requirements.lock
# hadolint ignore=DL3028
RUN gem install --no-document bundler --version "${BUNDLER_VERSION}" \
    && bundle install --jobs 2 --retry 3 \
    && bundle binstubs ceedling --path=/usr/local/bin \
    && test "$(bundle exec ruby -e 'puts Gem.loaded_specs["ceedling"].version')" = "${CEEDLING_VERSION}" \
    && bundle list > /opt/ruby-packages.txt \
    && python3 -m venv "${VIRTUAL_ENV}" \
    && pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* \
    && pip freeze > /opt/python-packages.txt \
    && rm /tmp/requirements.lock \
    && dpkg-query -W > /opt/os-packages.txt \
    && userdel ubuntu \
    && groupadd --gid 1000 developer \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash developer \
    && mkdir -p /workspaces /home/developer/.cargo \
    && chown developer:developer /workspaces /home/developer/.cargo

USER 1000:1000
WORKDIR /workspaces

ARG IMAGE_VERSION=dev
ARG SOURCE_URL=https://github.com/djwinter29-oss/embedded-dev-containers
ARG VCS_REF=unknown
ARG DOCUMENTATION_REF=main
ARG BUILD_DATE
LABEL org.opencontainers.image.title="pico-dev" \
      org.opencontainers.image.description="Raspberry Pi Pico (RP2040/RP2350) development with Pico SDK, Arm GNU, picotool, OpenOCD, Rust, Ceedling and pytest. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/pico-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/pico-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
