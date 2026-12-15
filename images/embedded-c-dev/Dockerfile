# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# OS tools receive security fixes on clean rebuilds; other inputs are pinned.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates clang-format clang-tidy cmake cppcheck \
        gcc-arm-none-eabi gdb-multiarch git lcov libudev1 libusb-1.0-0 \
        ninja-build nodejs pkg-config python3 python3-venv ruby ruby-dev \
    && rm -rf /var/lib/apt/lists/*

ARG BUNDLER_VERSION=2.6.9
ARG CEEDLING_VERSION=1.2.3
ARG GCC_MAJOR=15
ENV VIRTUAL_ENV=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    GEM_HOME=/opt/gems \
    BUNDLE_GEMFILE=/opt/ceedling/Gemfile \
    BUNDLE_FROZEN=true \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8
ENV PATH="${VIRTUAL_ENV}/bin:${GEM_HOME}/bin:${PATH}"

COPY images/embedded-c-dev/Gemfile images/embedded-c-dev/Gemfile.lock /opt/ceedling/
# hadolint ignore=DL3028
RUN test "$(gcc -dumpversion)" = "${GCC_MAJOR}" \
    && gem install --no-document bundler --version "${BUNDLER_VERSION}" \
    && bundle install --jobs 2 --retry 3 \
    && bundle binstubs ceedling --path=/usr/local/bin \
    && test "$(bundle exec ruby -e 'puts Gem.loaded_specs["ceedling"].version')" = "${CEEDLING_VERSION}" \
    && bundle list > /opt/ruby-packages.txt \
    && userdel ubuntu \
    && groupadd --gid 1000 developer \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash developer \
    && mkdir -p /workspaces \
    && chown developer:developer /workspaces

COPY images/embedded-c-dev/requirements.lock /tmp/requirements.lock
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
LABEL org.opencontainers.image.title="embedded-c-dev" \
      org.opencontainers.image.description="Portable embedded C/C++ development with Ceedling, Unity, CMock, GNU Arm tools and Python test tools. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-c-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-c-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
