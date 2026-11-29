FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates python3 curl \
    && rm -rf /var/lib/apt/lists/*

RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app
RUN git clone https://github.com/colinhacks/zod.git /app \
    && git checkout 02f6fcf57ef68dc562f1a7dbf966361b6f9a1921

RUN pnpm install --frozen-lockfile && pnpm build
