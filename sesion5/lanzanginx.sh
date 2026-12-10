#!/bin/bash
set -e

BASE="$(cd "$(dirname "$0")" && pwd)"

if docker ps -a --format '{{.Names}}' | grep -qx nginx; then
    echo "Ya existe un contenedor llamado nginx."
    echo "Comprueba su estado con: docker ps -a"
    exit 1
fi

docker run --rm -d \
    --name nginx \
    -p 80:80 \
    -v "$BASE/html:/usr/share/nginx/html:ro" \
    nginx:latest

echo "Nginx iniciado."
echo "Abre: http://192.168.1.45"
