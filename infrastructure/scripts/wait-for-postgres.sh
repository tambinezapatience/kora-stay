#!/bin/sh
set -eu

host="${1:-postgres}"
port="${2:-5432}"
until pg_isready -h "$host" -p "$port" >/dev/null 2>&1; do
  echo "Waiting for PostgreSQL at ${host}:${port}..."
  sleep 2
done
