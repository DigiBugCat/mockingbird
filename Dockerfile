FROM golang:1.26-bookworm@sha256:18aedc16aa19b3fd7ded7245fc14b109e054d65d22ed53c355c899582bbb2113 AS builder

ARG CLIPROXY_REPOSITORY=https://github.com/router-for-me/CLIProxyAPI.git
ARG CLIPROXY_COMMIT
ARG VERSION
ARG BUILD_DATE

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git init \
    && git remote add origin "${CLIPROXY_REPOSITORY}" \
    && git fetch --depth=1 origin "${CLIPROXY_COMMIT}" \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${CLIPROXY_COMMIT}"

COPY patches/custom-models.patch /tmp/custom-models.patch
COPY config/config.yaml.template /tmp/mockingbird-config.yaml.template
COPY tests/cliproxy_priority_test.go /src/internal/runtime/executor/helps/mockingbird_priority_test.go
RUN git apply --check /tmp/custom-models.patch \
    && git apply /tmp/custom-models.patch \
    && go test ./sdk/api/handlers/claude ./internal/registry ./internal/util ./internal/translator/codex/claude ./internal/runtime/executor/helps \
    && go test ./internal/runtime/executor -run 'TestXAIExecutor(Grok|Composer)ReusesClaudeCodeSession$'

RUN CGO_ENABLED=1 GOOS=linux go build -buildvcs=false \
    -ldflags="-s -w -X 'main.Version=${VERSION}' -X 'main.Commit=${CLIPROXY_COMMIT}' -X 'main.BuildDate=${BUILD_DATE}'" \
    -o /out/CLIProxyAPI ./cmd/server/

FROM debian:bookworm-slim@sha256:60eac759739651111db372c07be67863818726f754804b8707c90979bda511df

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 aviary \
    && useradd --uid 1000 --gid 1000 --no-create-home --shell /usr/sbin/nologin aviary \
    && mkdir -p /CLIProxyAPI /config /data/auth /licenses \
    && chown -R aviary:aviary /CLIProxyAPI /config /data

COPY --from=builder --chown=aviary:aviary /out/CLIProxyAPI /CLIProxyAPI/CLIProxyAPI
COPY --from=builder /src/LICENSE /licenses/CLIProxyAPI-LICENSE
COPY --chown=aviary:aviary docker-entrypoint.sh /CLIProxyAPI/docker-entrypoint.sh

USER aviary:aviary
WORKDIR /CLIProxyAPI
EXPOSE 8317

ENTRYPOINT ["/CLIProxyAPI/docker-entrypoint.sh"]
CMD ["--config", "/config/config.yaml", "--local-model"]
