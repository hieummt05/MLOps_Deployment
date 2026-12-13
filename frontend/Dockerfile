# Keep node_modules within the build stage, not in a cross-stage COPY.
FROM docker.io/library/node:18-alpine AS builder
WORKDIR /app
RUN --mount=type=bind,target=/source \
    cd /source && cp -R package.json package-lock.json src public next.config.js \
    tsconfig.json tailwind.config.ts postcss.config.js .eslintrc.json /app/ && \
    cd /app && npm ci --no-audit --no-fund && npm run build

# Production server
FROM docker.io/library/node:18-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production

RUN --mount=type=bind,from=builder,source=/app,target=/built \
    cp -R /built/.next/standalone/. /app/ && cp -R /built/public /app/ && \
    mkdir -p /app/.next && cp -R /built/.next/static /app/.next/ && test -f /app/server.js

EXPOSE 3000
ENV PORT=3000

CMD ["node", "server.js"]
