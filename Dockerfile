# Etapa 1: compila el frontend React (Vite + Tailwind 4)
FROM node:22-alpine AS web
# Misma estructura que el repo: el frontend usa las fotos de ../samples y el tema de ../design/build
WORKDIR /src/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY samples /src/samples
COPY design /src/design
COPY frontend/ ./
RUN npm run build

# Etapa 2: backend Python que sirve la API y el frontend compilado
FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY samples ./samples
COPY --from=web /src/frontend/dist ./static
ENV EDP_STATIC=/app/static EDP_SAMPLES=/app/samples
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
