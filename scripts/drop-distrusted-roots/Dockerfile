# syntax=docker/dockerfile:1
FROM --platform=$BUILDPLATFORM docker.io/busybox:1.37.0@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028 AS filter
COPY filter.sh /filter.sh
RUN --mount=type=bind,from=app,target=/app sh /filter.sh /app /out

FROM app
COPY --from=filter /out/ /
