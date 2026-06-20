#!/bin/sh
set -e

echo "Applying database migrations..."
until alembic upgrade head; do
  echo "Database not ready yet, retrying in 2s..."
  sleep 2
done

echo "Starting application..."
exec "$@"
