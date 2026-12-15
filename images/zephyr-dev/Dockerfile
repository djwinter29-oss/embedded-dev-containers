# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

ARG TARGETARCH

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Distro packages intentionally receive Ubuntu security fixes on clean rebuilds.
# Significant Python build tools and all Python dependencies are locked below.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash build-essential ca-certificates clang-format clang-tidy cppcheck curl \
        device-tree-compiler dfu-util file git gperf lcov less libgl1 libglib2.0-0 \
        libsdl2-dev libudev1 libusb-1.0-0 make nodejs patch pkg-config \
        python3-dev python3-tk python3-venv \
        unzip wget xz-utils \
    && if [ "${TARGETARCH}" = amd64 ]; then \
        apt-get install -y --no-install-recommends gcc-multilib g++-multilib; \
    fi \
    && rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}" \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

COPY images/zephyr-dev/requirements.lock /tmp/requirements.lock
RUN python3 -m venv "${VIRTUAL_ENV}" \
    && pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock \
    && pip check \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* \
    && rm /tmp/requirements.lock

ARG ZEPHYR_SDK_VERSION=1.0.1
COPY images/zephyr-dev/sdk-sha256.sum /tmp/sdk-sha256.sum
# The SDK installer must run in its final hosttools directory.
# hadolint ignore=DL3003
RUN case "${TARGETARCH}" in \
        amd64) sdk_arch=x86_64 ;; \
        arm64) sdk_arch=aarch64 ;; \
        *) echo "Unsupported image architecture: ${TARGETARCH}" >&2; exit 1 ;; \
    esac \
    && mkdir -p /tmp/sdk-download /opt/zephyr-sdk \
    && cd /tmp/sdk-download \
    && archive="zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-${sdk_arch}_minimal.tar.xz" \
    && curl --fail --location --retry 5 --output "${archive}" \
        "https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v${ZEPHYR_SDK_VERSION}/${archive}" \
    && grep "  ${archive}$" /tmp/sdk-sha256.sum | sha256sum --check --strict - \
    && tar -xJf "${archive}" -C /opt/zephyr-sdk --strip-components=1 \
    && mkdir -p /opt/zephyr-sdk/gnu \
    && for toolchain in arm-zephyr-eabi riscv64-zephyr-elf x86_64-zephyr-elf \
        xtensa-espressif_esp32_zephyr-elf xtensa-espressif_esp32s2_zephyr-elf \
        xtensa-espressif_esp32s3_zephyr-elf; do \
        archive="toolchain_gnu_linux-${sdk_arch}_${toolchain}.tar.xz"; \
        curl --fail --location --retry 5 --output "${archive}" \
            "https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v${ZEPHYR_SDK_VERSION}/${archive}" \
        && grep "  ${archive}$" /tmp/sdk-sha256.sum | sha256sum --check --strict - \
        && tar -xJf "${archive}" -C /opt/zephyr-sdk/gnu \
        && rm "${archive}" || exit 1; \
    done \
    && cd /opt/zephyr-sdk/hosttools \
    && "./zephyr-sdk-${sdk_arch}-hosttools-standalone-0.10.sh" -y -d . \
    && rm "./zephyr-sdk-${sdk_arch}-hosttools-standalone-0.10.sh" \
    && rm -rf /tmp/sdk-download /tmp/sdk-sha256.sum

ENV ZEPHYR_BASE=/opt/zephyrproject/zephyr \
    ZEPHYR_SDK_INSTALL_DIR=/opt/zephyr-sdk \
    ZEPHYR_TOOLCHAIN_VARIANT=zephyr

ARG ZEPHYR_VERSION=4.5.0
ARG ZEPHYR_REVISION=41d10b59730406bbab4ca9f1fbbe9e96aafb4966
# Keep a pinned, useful workspace rather than every vendor HAL and optional module.
# Set ownership in the same layer to avoid duplicating the source tree.
# Trust only bundled Git checkouts for arbitrary-UID, bind-mounted development.
# hadolint ignore=DL3003
RUN mkdir -p "${ZEPHYR_BASE}" \
    && git -C "${ZEPHYR_BASE}" init \
    && git -C "${ZEPHYR_BASE}" remote add origin https://github.com/zephyrproject-rtos/zephyr \
    && git -C "${ZEPHYR_BASE}" fetch --depth 1 origin "${ZEPHYR_REVISION}" \
    && git -C "${ZEPHYR_BASE}" checkout --detach FETCH_HEAD \
    && test "$(git -C "${ZEPHYR_BASE}" rev-parse HEAD)" = "${ZEPHYR_REVISION}" \
    && test "$(sed -n 's/^VERSION_MAJOR = //p' "${ZEPHYR_BASE}/VERSION").$(sed -n 's/^VERSION_MINOR = //p' "${ZEPHYR_BASE}/VERSION").$(sed -n 's/^PATCHLEVEL = //p' "${ZEPHYR_BASE}/VERSION")" = "${ZEPHYR_VERSION}" \
    && west init -l "${ZEPHYR_BASE}" \
    && cd /opt/zephyrproject \
    && west update --narrow -o=--depth=1 cmsis cmsis_6 hal_espressif hal_nordic hal_stm32 \
    && west manifest --resolve > /opt/zephyrproject/west-resolved.yml \
    && pip freeze --all > /opt/python-packages.txt \
    && dpkg-query -W > /opt/os-packages.txt \
    && for project in zephyr modules/hal/cmsis modules/hal/cmsis_6 modules/hal/espressif modules/hal/nordic modules/hal/stm32; do \
        git config --system --add safe.directory "/opt/zephyrproject/${project}" || exit 1; \
    done \
    && userdel ubuntu \
    && groupadd --gid 1000 developer \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash developer \
    && mkdir -p /workspaces /home/developer/.cache \
    && chown -R developer:developer /opt/zephyrproject /workspaces /home/developer

USER 1000:1000
WORKDIR /workspaces
# Avoid west's first-use config write when running later with a different UID.
RUN west config zephyr.base zephyr

# Volatile release metadata must not invalidate dependency/build cache layers.
ARG IMAGE_VERSION=dev
ARG SOURCE_URL=https://github.com/djwinter29-oss/embedded-dev-containers
ARG VCS_REF=unknown
ARG DOCUMENTATION_REF=main
ARG BUILD_DATE
LABEL org.opencontainers.image.title="zephyr-dev" \
      org.opencontainers.image.description="Zephyr development and Ztest/Twister testing with Arm, RISC-V, Xtensa (ESP32) and x86 toolchains. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/zephyr-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/zephyr-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
