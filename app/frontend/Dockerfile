# Carve frontend — build the SvelteKit app, then serve it with the Node adapter.
FROM node:22-alpine AS build
WORKDIR /app

# Install dependencies against the lockfile for reproducible builds.
COPY package.json package-lock.json* ./
RUN npm ci

COPY . .
RUN npm run build && npm prune --omit=dev

# --- Runtime -------------------------------------------------------------
FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
# adapter-node reads HOST/PORT at runtime; PUBLIC_API_URL via $env/dynamic/public.
ENV HOST=0.0.0.0
ENV PORT=5173

COPY --from=build /app/build ./build
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/package.json ./package.json

EXPOSE 5173
CMD ["node", "build/index.js"]
