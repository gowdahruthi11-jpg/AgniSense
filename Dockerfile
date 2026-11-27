# ===================================================================
# AgniSense AI — Frontend Single Page Application Dockerfile
# Multi-stage production build (Node.js Build Stage -> Nginx Alpine)
# ===================================================================

# Stage 1: Build the Vite production bundle using Debian glibc for 100% Rollup/esbuild compatibility
FROM node:20-slim AS builder

WORKDIR /app

# Copy dependency manifests
COPY package.json package-lock.json* ./

# Install npm dependencies
RUN npm install

# Copy frontend source code and configs
COPY index.html vite.config.ts tsconfig*.json ./
COPY public/ ./public/
COPY src/ ./src/

# Build static production distribution
RUN npm run build || npx vite build

# Stage 2: Serve with lightweight Nginx Alpine
FROM nginx:alpine

# Remove default Nginx welcome site
RUN rm -rf /usr/share/nginx/html/*

# Copy built static artifacts from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom reverse-proxy and routing configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
