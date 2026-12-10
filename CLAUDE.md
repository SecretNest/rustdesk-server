# SecretNest fork of rustdesk-server

This repository is a fork of https://github.com/rustdesk/rustdesk-server. The goal is to stay as close to upstream as possible and carry one behavior change. Upstream's rules for Rust code and editing hygiene are in `AGENTS.md`; follow them.

## Why the fork exists

A RustDesk client that has both a server key and an API access token waits for `hbbs` to start a key exchange on the TCP connection to the rendezvous port before it sends a connection request. Upstream `hbbs` never sends it, so every connection from a logged-in client fails after 18 seconds with `Failed to secure tcp: deadline has elapsed`. This fork makes `hbbs` send it.

## What differs from upstream

| Path | Change |
|---|---|
| `src/rendezvous_server.rs`, `src/peer.rs` | The key exchange, merged from upstream pull request #706 (https://github.com/rustdesk/rustdesk-server/pull/706), with its tests. |
| `.github/workflows/build.yaml` | Edited down to the Linux binary build. The Windows, release, Docker Hub, and deb jobs are removed because their secrets do not exist here. |
| `.github/workflows/docker-publish.yml` | New. Publishes this fork's image to GHCR and Alibaba Cloud Container Registry. |
| `docker-secretnest/Dockerfile`, `.dockerignore` | New. Builds `hbbs` and `hbbr` from source into a Debian image. |
| `scripts/check-key-exchange.py` | New. Black-box check of a running `hbbs`. |
| `README.md` | A notice at the top. The rest is upstream's. |
| `CLAUDE.md` | This file. |

Do not change anything else unless the user asks. Every extra difference makes the next upstream merge harder.

## Catching up with upstream

Remotes: `origin` is this fork, `upstream` is rustdesk/rustdesk-server. Work on a branch and open a pull request against `master` of this fork.

1. `git fetch upstream` and check whether upstream now has the key exchange: `git grep -n "KeyExchange" upstream/master -- src/rendezvous_server.rs`. Also check whether pull request #706 (or #734, #744, #745, which solve the same problem) was merged.
2. If upstream has it, prefer upstream's implementation: resolve conflicts in `src/` in favor of upstream, then check that the fork still passes the verification below. Tell the user the fork may no longer be needed.
3. If upstream does not have it, `git merge upstream/master` (merge, do not rebase: the fork's history is published). Expect conflicts in `src/rendezvous_server.rs` around `handle_tcp`, `send_to_sink`, `tcp_punch`, and `handle_listener_inner`, and in `.github/workflows/build.yaml`.
   - In `src/`, keep upstream's new code and re-apply the exchange on top of it: every send on an accepted TCP connection must go through the connection's cipher once it is set, including replies sent later through a sink stored in `tcp_punch`.
   - In `build.yaml`, keep only the Linux build job.
4. Update the submodule: `git submodule update --init --recursive`.
5. Verify, then publish with a new version.

## Verifying

Build needs a Rust toolchain, a C compiler, `pkg-config`, and OpenSSL headers.

```sh
cargo test --release
```

Then run the built `hbbs` on a spare port in an empty directory and check it from outside:

```sh
dir=$(mktemp -d) && cd "$dir"
/path/to/target/release/hbbs -p 31116 &
sleep 3
python3 /path/to/scripts/check-key-exchange.py 31116 "$dir/id_ed25519.pub"
kill %1
```

The script must print four lines and exit 0. It does not cover the encrypted path after the exchange; the tests in `src/rendezvous_server.rs` do. The final proof is a real client: log in to an API server, connect to another device, and look for `Connection secured` in the client log.

## Publishing images

Run the `Build and publish Docker image` workflow by hand on the branch to publish (`gh workflow run docker-publish.yml -f version=<version>`). The version is upstream's version from `Cargo.toml` plus a fork revision, for example `1.1.17-1`; raise the revision for a second build of the same upstream version. The workflow runs the tests, builds `docker-secretnest/Dockerfile` natively on an amd64 and an arm64 runner, pushes `<version>-amd64` and `<version>-arm64`, and joins them under `<version>` (and `latest`) on `ghcr.io/secretnest/rustdesk-server` and on the same path of the registry named by the `ACR_REGISTRY` secret. The three `ACR_*` secrets are organization secrets shared with SecretNest/RustDesk-API-Server.

## Notes

- Upstream's `cross` build for musl targets (the job left in `build.yaml`) fails on 1.1.17: `hbb_common` needs OpenSSL, which the `cross` images do not have. That is why the image is built natively and links to the system OpenSSL. If upstream fixes its static build, the image can go back to an empty base.
- License is AGPL-3.0, as upstream. Keep it, keep the copyright notices, and keep the source public.
- Do not describe the fork as official. Do not copy code from RustDesk Server Pro.
- Documentation in this repository is written in English.
