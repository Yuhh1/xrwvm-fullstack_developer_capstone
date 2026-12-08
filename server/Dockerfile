FROM node:20-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=frontend /build/build ./frontend/build
RUN python manage.py collectstatic --noinput && mkdir -p /data && chmod g+rwx /data
ENV DJANGO_DEBUG=0 DATABASE_PATH=/data/db.sqlite3
EXPOSE 8000
CMD ["sh", "-ec", "python manage.py migrate --noinput && python manage.py shell -c 'from djangoapp.populate import initiate; initiate()' && exec gunicorn djangoproj.wsgi:application --bind 0.0.0.0:${PORT:-8000}"]
