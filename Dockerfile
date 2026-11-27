# ===================================================================
# AgniSense AI — Frontend Single Page Application Dockerfile
# Multi-stage production build (Node.js Build Stage -> Nginx Alpine)
# ===================================================================

# Stage 1: Build the Vite production bundle
FROM node:20-slim AS builder

WORKDIR /app

# Copy dependency manifests
COPY package.json package-lock.json* ./

# Clean install all dependencies
RUN npm install

# Copy all source files and configurations
COPY . .

# Build static production bundle using Vite directly
RUN npm run build

# Stage 2: Serve with lightweight Nginx Alpine
FROM nginx:alpine

# Remove default Nginx welcome site
RUN rm -rf /usr/share/nginx/html/*

# Copy built static artifacts from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom reverse-proxy and routing configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80 10000

CMD ["sh", "-c", "if [ -n \"$PORT\" ] && [ \"$PORT\" != \"80\" ]; then sed -i \"s/listen 80;/listen ${PORT};/g\" /etc/nginx/conf.d/default.conf; fi && nginx -g 'daemon off;'"]
