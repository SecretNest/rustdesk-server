# Image of the SecretNest fork: hbbs and hbbr on an empty base, like upstream's classic image.
# The build context holds one directory of binaries per platform: amd64/ and arm64/.
FROM scratch
ARG TARGETARCH
COPY ${TARGETARCH}/hbbs /usr/bin/hbbs
COPY ${TARGETARCH}/hbbr /usr/bin/hbbr
WORKDIR /root
ENV HOME=/root
