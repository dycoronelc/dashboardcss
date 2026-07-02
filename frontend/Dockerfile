# Frontend React + Vite para Railway (raiz del servicio = frontend/)
# Etapa 1: build estatico con pnpm
FROM node:20-alpine AS build

WORKDIR /app
RUN corepack enable

# VITE_API_URL debe apuntar a la URL publica del backend en Railway.
# Railway pasa las variables del servicio como build args automaticamente.
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL

COPY package.json pnpm-lock.yaml .npmrc ./
# Usa el lockfile si esta en sync; si no, resuelve con el package.json.
RUN pnpm install --frozen-lockfile || pnpm install --no-frozen-lockfile

COPY . .
RUN pnpm run build

# Etapa 2: servir estatico con nginx (SPA fallback a index.html)
FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
# nginx:alpine aplica envsubst sobre los .template y sustituye ${PORT} de Railway.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

ENV PORT=8080
EXPOSE 8080
