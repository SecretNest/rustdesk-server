# Image of the SecretNest fork: hbbs and hbbr, used like upstream's classic image
# (rustdesk/rustdesk-server). Build from the repository root, with submodules checked out:
#   docker build -f docker-secretnest/Dockerfile .
# The binaries link to glibc and OpenSSL, so the runtime stage is Debian, not an empty image.
FROM rust:1-bookworm AS build
RUN apt-get update \
 && apt-get install -y --no-install-recommends pkg-config libssl-dev \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY . .
RUN cargo build --release --locked --bin hbbs --bin hbbr

FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates libssl3 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/target/release/hbbs /src/target/release/hbbr /usr/bin/
WORKDIR /root
ENV HOME=/root
