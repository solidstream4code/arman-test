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
# nginx-unprivileged runs as a non-root user (101) and listens on 8080.
FROM nginxinc/nginx-unprivileged:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
