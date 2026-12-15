# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# OS tools receive security fixes on clean rebuilds; other inputs are pinned.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates clang-format clang-tidy cmake cppcheck curl git \
        dfu-util flex bison gperf ccache lcov libffi-dev libssl-dev libudev1 libusb-1.0-0 \
        ninja-build nodejs pkg-config python3 python3-venv python3-dev ruby ruby-dev xz-utils \
    && rm -rf /var/lib/apt/lists/*

COPY images/esp-idf-dev/tools-sha256.sum /tmp/tools-sha256.sum

# The commit is what the release tag dereferences to; submodules are shallow.
ARG IDF_VERSION=5.5.6
ARG IDF_REVISION=880a203ae603d08a94d06aa01e0d6761958e5e9e
ARG IDF_TARGETS=esp32,esp32s2,esp32s3,esp32c3,esp32c6
ENV IDF_PATH=/opt/esp-idf \
    IDF_TOOLS_PATH=/opt/esp-tools \
    IDF_COMPONENT_CACHE_PATH=/tmp/idf-component-cache
RUN git init -q "${IDF_PATH}" \
    && git -C "${IDF_PATH}" remote add origin https://github.com/espressif/esp-idf.git \
    && git -C "${IDF_PATH}" fetch -q --depth 1 origin "${IDF_REVISION}" \
    && git -C "${IDF_PATH}" checkout -q FETCH_HEAD \
    && git -C "${IDF_PATH}" submodule update -q --init --recursive --depth 1 \
    && git config --system --add safe.directory '*' \
    && "${IDF_PATH}/install.sh" "${IDF_TARGETS}" \
    && rm -rf "${IDF_TOOLS_PATH}/dist" \
    && chmod -R a+rX "${IDF_PATH}" "${IDF_TOOLS_PATH}"

# Rust: stable RISC-V targets, plus the Xtensa fork installed by espup.
ARG RUSTUP_VERSION=1.29.3
ARG RUST_VERSION=1.100.1
ARG ESPUP_VERSION=0.19.0
ARG ESP_RUST_VERSION=1.100.0.0
ENV RUSTUP_HOME=/opt/rustup \
    CARGO_HOME=/home/developer/.cargo \
    RUSTUP_AUTO_INSTALL=0
# espup queries the GitHub API; CI passes a short-lived token to avoid anonymous rate limits.
# hadolint ignore=DL3003,SC2100
RUN --mount=type=secret,id=github_token \
    set -eu; \
    if [ -s /run/secrets/github_token ]; then GITHUB_TOKEN=$(cat /run/secrets/github_token); export GITHUB_TOKEN; fi; \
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
        -t riscv32imc-unknown-none-elf -t riscv32imac-unknown-none-elf; \
    rm /tmp/rustup-init; \
    case "$(uname -m)" in \
        x86_64) espup=espup-x86_64-unknown-linux-gnu ;; \
        aarch64) espup=espup-aarch64-unknown-linux-gnu ;; \
    esac; \
    curl -fsSL --retry 3 -o "/tmp/${espup}" \
        "https://github.com/esp-rs/espup/releases/download/v${ESPUP_VERSION}/${espup}"; \
    (cd /tmp && grep -F "  ${espup}" tools-sha256.sum | sha256sum -c -); \
    chmod +x "/tmp/${espup}"; \
    CARGO_HOME=/opt/cargo PATH="/opt/cargo/bin:${PATH}" "/tmp/${espup}" install --targets esp32,esp32s2,esp32s3 \
        --toolchain-version "${ESP_RUST_VERSION}" --export-file /opt/export-esp.sh --name esp; \
    rm -f "/tmp/${espup}" /tmp/tools-sha256.sum; \
    chmod -R a+rX /opt/rustup /opt/export-esp.sh; \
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
ENV PATH="/opt/cargo/bin:/opt/venv/bin:/opt/gems/bin:${PATH}"

COPY images/esp-idf-dev/Gemfile images/esp-idf-dev/Gemfile.lock /opt/ceedling/
COPY images/esp-idf-dev/requirements.lock /tmp/requirements.lock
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
    && mkdir -m 1777 "${IDF_TOOLS_PATH}/root_managed_components" \
    && chown developer:developer /workspaces /home/developer/.cargo

USER 1000:1000
WORKDIR /workspaces

ARG IMAGE_VERSION=dev
ARG SOURCE_URL=https://github.com/djwinter29-oss/embedded-dev-containers
ARG VCS_REF=unknown
ARG DOCUMENTATION_REF=main
ARG BUILD_DATE
LABEL org.opencontainers.image.title="esp-idf-dev" \
      org.opencontainers.image.description="ESP32 family development with ESP-IDF, Xtensa and RISC-V toolchains, esptool, Rust (espup), Ceedling and pytest. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/esp-idf-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/esp-idf-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
