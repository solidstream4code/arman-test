# Production image for the Vue storefront + admin (used by Kubernetes).
# Multi-stage: Node builds the static files, then only nginx + the files ship.

# ---- Stage 1: build ----
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Vite bakes VITE_* values into the JavaScript AT BUILD TIME (public, never secrets).
ARG VITE_API_BASE
ARG VITE_ASSISTANT_URL=""
ENV VITE_API_BASE=${VITE_API_BASE} \
    VITE_ASSISTANT_URL=${VITE_ASSISTANT_URL}
RUN npm run build

# ---- Stage 2: serve ----
# The official nginx image gets security patches days before nginx-unprivileged,
# so we start from it and make it non-root ourselves (what nginx-unprivileged does):
#   - apk upgrade: pick up Alpine fixes released after this base image was built
#   - no "user" line, pid + temp files in /tmp: user 101 can't write /run or /var/cache
FROM nginx:1.30-alpine
RUN apk upgrade --no-cache \
 && sed -i -e '/^user /d' -e 's#^pid .*#pid /tmp/nginx.pid;#' /etc/nginx/nginx.conf \
 && printf '%s\n' \
      'client_body_temp_path /tmp/client_temp;' \
      'proxy_temp_path       /tmp/proxy_temp;' \
      'fastcgi_temp_path     /tmp/fastcgi_temp;' \
      'uwsgi_temp_path       /tmp/uwsgi_temp;' \
      'scgi_temp_path        /tmp/scgi_temp;' \
      > /etc/nginx/conf.d/00-temp-paths.conf \
 && chown -R 101:0 /var/cache/nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
# 101 = the "nginx" user in this image (frontend.yaml also sets runAsUser: 101).
USER 101
EXPOSE 8080
