# CoreSync SPA image (plans/11 I-12.02): static Vite build served by nginx.
# Build-time settings are inlined by Vite, so pass them as build args:
#   docker build -t coresync-web \
#     --build-arg REACT_APP_CORESYNC_SERVER=http://localhost:8000 \
#     --build-arg REACT_APP_GOOGLE_CLIENT_ID=... frontend/coresync

FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG REACT_APP_CORESYNC_SERVER=""
# Optional: address of the events service for /events/* (B-012); empty = same as the API.
ARG REACT_APP_EVENTS_SERVER=""
ARG REACT_APP_GOOGLE_CLIENT_ID=""
# Release id sent with client error reports (I-12.12), e.g. the git sha.
ARG VITE_RELEASE=""
ENV REACT_APP_CORESYNC_SERVER=$REACT_APP_CORESYNC_SERVER \
    REACT_APP_EVENTS_SERVER=$REACT_APP_EVENTS_SERVER \
    REACT_APP_GOOGLE_CLIENT_ID=$REACT_APP_GOOGLE_CLIENT_ID \
    VITE_RELEASE=$VITE_RELEASE
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine AS runtime
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 8080
