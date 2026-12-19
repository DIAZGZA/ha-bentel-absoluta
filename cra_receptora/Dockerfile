FROM ghcr.io/home-assistant/base:3.23

RUN apk add --no-cache python3 py3-aiohttp py3-cryptography tzdata

COPY app /opt/cra/app
COPY run.sh /run.sh
RUN chmod a+x /run.sh

ARG BUILD_VERSION=dev
ARG BUILD_ARCH=amd64
LABEL \
    io.hass.version="${BUILD_VERSION}" \
    io.hass.type="app" \
    io.hass.arch="${BUILD_ARCH}"

CMD [ "/run.sh" ]
