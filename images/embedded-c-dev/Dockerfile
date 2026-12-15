# syntax=docker/dockerfile:1.7
FROM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# OS tools receive security fixes on clean rebuilds; gem dependencies are locked.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential ca-certificates cmake cppcheck gcc-arm-none-eabi \
        gdb-multiarch git ninja-build pkg-config ruby ruby-dev \
    && rm -rf /var/lib/apt/lists/*

ARG BUNDLER_VERSION=2.6.9
ARG CEEDLING_VERSION=1.2.3
ARG GCC_MAJOR=15
ENV GEM_HOME=/opt/gems \
    BUNDLE_GEMFILE=/opt/ceedling/Gemfile \
    BUNDLE_FROZEN=true \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8
ENV PATH="${GEM_HOME}/bin:${PATH}"

COPY images/embedded-c-dev/Gemfile images/embedded-c-dev/Gemfile.lock /opt/ceedling/
# hadolint ignore=DL3028
RUN test "$(gcc -dumpversion)" = "${GCC_MAJOR}" \
    && gem install --no-document bundler --version "${BUNDLER_VERSION}" \
    && bundle install --jobs 2 --retry 3 \
    && bundle binstubs ceedling --path=/usr/local/bin \
    && test "$(bundle exec ruby -e 'puts Gem.loaded_specs["ceedling"].version')" = "${CEEDLING_VERSION}" \
    && bundle list > /opt/ruby-packages.txt \
    && dpkg-query -W > /opt/os-packages.txt \
    && userdel ubuntu \
    && groupadd --gid 1000 developer \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash developer \
    && mkdir -p /workspaces \
    && chown developer:developer /workspaces

USER 1000:1000
WORKDIR /workspaces

ARG IMAGE_VERSION=dev
ARG SOURCE_URL=https://github.com/djwinter29-oss/embedded-dev-containers
ARG VCS_REF=unknown
ARG DOCUMENTATION_REF=main
ARG BUILD_DATE
LABEL org.opencontainers.image.title="embedded-c-dev" \
      org.opencontainers.image.description="Portable embedded C/C++ development with Ceedling, Unity, CMock and GNU Arm tools. README: ${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-c-dev/README.md" \
      org.opencontainers.image.documentation="${SOURCE_URL}/blob/${DOCUMENTATION_REF}/images/embedded-c-dev/README.md" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.url="${SOURCE_URL}" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${IMAGE_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

CMD ["/bin/bash"]
