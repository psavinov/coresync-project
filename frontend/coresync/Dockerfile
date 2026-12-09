# CoreSync SPA image (plans/11 I-12.02): static Vite build served by nginx.
# Build-time settings are inlined by Vite, so pass them as build args:
#   docker build -t coresync-web \
#     --build-arg REACT_APP_CORESYNC_SERVER=http://localhost:8000 \
#     --build-arg REACT_APP_GOOGLE_CLIENT_ID=... frontend/coresync

FROM node:24-alpine@sha256:0b019592717d952c939500c73f855a8441f7b6d0b9ad4b4cdcaf086c7de477c4 AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG REACT_APP_CORESYNC_SERVER=""
# Optional: address of the events service for /events/* (B-012); empty = same as the API.
ARG REACT_APP_EVENTS_SERVER=""
ARG REACT_APP_GOOGLE_CLIENT_ID=""
# Only with STORAGE_BACKEND=s3: the bucket's public endpoint (avatars, I-05.12), allowed by the CSP.
ARG REACT_APP_STORAGE_SERVER=""
# Release id sent with client error reports (I-12.12), e.g. the git sha.
ARG VITE_RELEASE=""
# CSP mode (I-13.02): "true" enforces; "false" sends Content-Security-Policy-Report-Only.
ARG CSP_ENFORCE="true"
ENV REACT_APP_CORESYNC_SERVER=$REACT_APP_CORESYNC_SERVER \
    REACT_APP_EVENTS_SERVER=$REACT_APP_EVENTS_SERVER \
    REACT_APP_GOOGLE_CLIENT_ID=$REACT_APP_GOOGLE_CLIENT_ID \
    REACT_APP_STORAGE_SERVER=$REACT_APP_STORAGE_SERVER \
    VITE_RELEASE=$VITE_RELEASE \
    CSP_ENFORCE=$CSP_ENFORCE
RUN npm run build && node scripts/write-nginx-headers.mjs /app/security-headers.inc

# Mainline nginx, pinned to a minor release, plus Alpine security updates at build time: the image scan
# (scripts/image-scan.sh, I-12.17) fails on fixable CRITICAL CVEs, and stable 1.30.6 had several (2026-12-02).
FROM nginxinc/nginx-unprivileged:1.31-alpine@sha256:b5047b9b76845eac124358373c6852377c52e4b05834a47647e955dd91cb8f1e AS runtime
USER root
RUN apk upgrade --no-cache
USER 101
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/security-headers.inc /etc/nginx/snippets/security-headers.inc
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 8080
