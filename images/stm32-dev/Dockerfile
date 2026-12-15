# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# OS tools receive security fixes on clean rebuilds; other inputs are pinned.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates clang-format clang-tidy cmake cppcheck curl \
        gdb-multiarch git lcov libudev1 libusb-1.0-0 ninja-build nodejs \
        openocd pkg-config python3 python3-venv \
        ruby ruby-dev stlink-tools xz-utils \
    && rm -rf /var/lib/apt/lists/*

COPY images/stm32-dev/tools-sha256.sum /tmp/tools-sha256.sum

# Arm GNU Toolchain (checksum-verified).
ARG ARM_GNU_VERSION=13.3.rel1
# hadolint ignore=DL3003
RUN set -eu; \
    case "$(uname -m)" in \
        x86_64|aarch64) arm_arch="$(uname -m)" ;; \
        *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;; \
    esac; \
    arm_file="arm-gnu-toolchain-${ARM_GNU_VERSION}-${arm_arch}-arm-none-eabi.tar.xz"; \
    cd /tmp; \
    curl -fsSL --retry 3 -o "${arm_file}" \
        "https://developer.arm.com/-/media/Files/downloads/gnu/${ARM_GNU_VERSION}/binrel/${arm_file}"; \
    grep -F "  ${arm_file}" tools-sha256.sum | sha256sum -c -; \
    mkdir -p /opt/arm-gnu-toolchain; \
    tar -xJf "${arm_file}" -C /opt/arm-gnu-toolchain --strip-components=1; \
    rm -rf /tmp/*.tar.* /tmp/tools-sha256.sum \
        /opt/arm-gnu-toolchain/share/doc /opt/arm-gnu-toolchain/share/info /opt/arm-gnu-toolchain/share/man

# Rust toolchain for Cortex-M0/M3/M4F/M33 targets.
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
        -t thumbv6m-none-eabi -t thumbv7m-none-eabi -t thumbv7em-none-eabihf \
        -t thumbv8m.main-none-eabihf; \
    rm /tmp/rustup-init; \
    /opt/cargo/bin/rustup show > /opt/rust-toolchain.txt

ARG BUNDLER_VERSION=2.6.9
ARG CEEDLING_VERSION=1.2.3
ENV VIRTUAL_ENV=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    GEM_HOME=/opt/gems \
    BUNDLE_GEMFILE=/opt/ceedling/Gemfile \
    BUNDLE_FROZEN=true \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8
ENV PATH="/opt/cargo/bin:/opt/venv/bin:/opt/gems/bin:/opt/arm-gnu-toolchain/bin:${PATH}"

COPY images/stm32-dev/Gemfile images/stm32-dev/Gemfile.lock /opt/ceedling/
COPY images/stm32-dev/requirements.lock /tmp/requirements.lock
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
LABEL org.opencontainers.image.title="stm32-dev" \
      org.opencontainers.image.description="STM32 development with Arm GNU, OpenOCD, ST-LINK tools, gdb-multiarch, Rust, Ceedling and pytest. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/stm32-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/stm32-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
