#!/bin/bash
set -e

BASE="$(cd "$(dirname "$0")" && pwd)"

if [ ! -f "$BASE/.wowza.env" ]; then
    echo "Falta el archivo .wowza.env con las credenciales."
    exit 1
fi

if docker ps -a --format '{{.Names}}' | grep -qx wowza; then
    echo "Ya existe un contenedor llamado wowza."
    echo "Comprueba su estado con: docker ps -a"
    exit 1
fi

set -a
source "$BASE/.wowza.env"
set +a

docker run -it --rm -d --name wowza \
    -p 1935:1935 -p 8086:8086 -p 8087:8087 -p 8088:8088 \
    -p 5004-5008:5004-5008/udp \
    -e WSE_MGR_USER \
    -e WSE_MGR_PASS \
    -v "$BASE/applications:/usr/local/WowzaStreamingEngine/applications" \
    -v "$BASE/conf:/usr/local/WowzaStreamingEngine/conf" \
    -v "$BASE/content:/usr/local/WowzaStreamingEngine/content" \
    --entrypoint /sbin/entrypoint.sh \
    wowzamedia/wowza-streaming-engine-linux:4.8.17

echo "Wowza iniciado."
