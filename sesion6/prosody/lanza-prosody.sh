#!/bin/bash
set -e

BASE="$(cd "$(dirname "$0")" && pwd)"

if docker ps -a --format '{{.Names}}' | grep -qx prosody; then
    echo "Ya existe un contenedor llamado prosody."
    exit 1
fi

docker run --rm -d \
    --name prosody \
    --network pruebas \
    -p 5222:5222 \
    -v "$BASE/etc/prosody:/etc/prosody" \
    -v "$BASE/data:/var/lib/prosody" \
    unclev/prosody-docker-extended:0.10
