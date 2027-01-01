# Stage 1: Build static frontend bundles
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: Serve built app via Vite preview or run Mock Hardware Server
FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/package.json ./
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/scripts ./scripts
COPY --from=builder /app/assets/evidence/ai-sungai-skudai-elevated.jpg ./assets/evidence/ai-sungai-skudai-elevated.jpg
COPY --from=builder /app/vite.config.ts ./vite.config.ts
EXPOSE 4173 8080
CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "4173"]
