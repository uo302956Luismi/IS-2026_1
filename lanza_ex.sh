
#!/usr/bin/env bash

set -u

# ======================================================
# 0. LOCALIZAR REPOSITORIO AUTOMATICAMENTE
# ======================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -d "$SCRIPT_DIR/sesion5" ] && [ -d "$SCRIPT_DIR/sesion6" ]; then
    REPO="$SCRIPT_DIR"
elif [ -d "$SCRIPT_DIR/IS-2026/sesion5" ]; then
    REPO="$SCRIPT_DIR/IS-2026"
else
    echo "ERROR: No encuentro las carpetas sesion5 y sesion6."
    exit 1
fi

S5="$REPO/sesion5"
S6="$REPO/sesion6"
PROSODY="$S6/prosody"
WOWZA="$S5/wowza"

echo
echo "======================================================"
echo "       ARRANQUE IS-2026 | SESIONES 5 Y 6"
echo "======================================================"
echo
echo "Repositorio: $REPO"

# ======================================================
# FUNCIONES
# ======================================================

contenedor_existe() {
    docker container inspect "$1" >/dev/null 2>&1
}

contenedor_activo() {
    [ "$(docker inspect -f '{{.State.Running}}' "$1" 2>/dev/null)" = "true" ]
}

iniciar_servicio() {
    local nombre="$1"
    local carpeta="$2"
    local lanzador="$3"

    if contenedor_existe "$nombre"; then
        if contenedor_activo "$nombre"; then
            echo "[OK] $nombre ya está funcionando."
        else
            echo "Arrancando contenedor existente: $nombre"
            docker start "$nombre" || echo "[ERROR] No se pudo arrancar $nombre."
        fi
    elif [ -f "$carpeta/$lanzador" ]; then
        echo "Creando $nombre..."
        (cd "$carpeta" && bash "$lanzador") || echo "[ERROR] Falló el lanzamiento de $nombre."
    else
        echo "[ERROR] No encuentro $carpeta/$lanzador"
    fi
}

# ======================================================
# 1. DOCKER
# ======================================================

echo
echo "========== 1. DOCKER =========="

if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: Docker no está instalado."
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo "Iniciando servicio Docker..."
    sudo systemctl start docker
fi

if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker no está disponible."
    exit 1
fi

docker --version

if ! docker network inspect pruebas >/dev/null 2>&1; then
    docker network create pruebas
fi

# ======================================================
# 2. SESION 5: NGINX
# ======================================================

echo
echo "========== 2. NGINX =========="

iniciar_servicio nginx "$S5" lanzanginx.sh

# ======================================================
# 3. SESION 5: WOWZA
# ======================================================

echo
echo "========== 3. WOWZA =========="

WOWZA_ENV="$WOWZA/.wowza.env"

# Comprobar archivos ABR
echo
echo "Comprobando vídeos ABR..."

for video in conejo_300.mp4 conejo_450.mp4 conejo_750.mp4 conejo_1100.mp4; do
    if [ -f "$WOWZA/content/$video" ]; then
        echo "[OK] $video"
    else
        echo "[FALTA] $video"
    fi
done

if [ -f "$WOWZA/content/conejo.smil" ]; then
    echo "[OK] conejo.smil"
else
    echo "[FALTA] conejo.smil"
fi

# Comprobar credenciales
if contenedor_existe wowza; then
    if contenedor_activo wowza; then
        echo "[OK] Wowza ya está funcionando."
    else
        echo "El contenedor Wowza existe pero está detenido."
        echo "El lanzador original usa --rm, por lo que puede haber desaparecido."
    fi
elif [ -f "$WOWZA_ENV" ]; then
    echo "Credenciales encontradas. Lanzando Wowza..."
    (cd "$WOWZA" && bash lanzar-wowza.sh) || echo "[ERROR] No se pudo lanzar Wowza."
else
    echo
    echo "No existen credenciales locales de Wowza."
    echo "Introduce las credenciales de la instalación de clase."
    echo "La contraseña no se mostrará mientras la escribes."
    echo

    read -r -p "Usuario de Wowza: " W_USER
    read -r -s -p "Contraseña de Wowza: " W_PASS
    echo

    if [ -n "$W_USER" ] && [ -n "$W_PASS" ]; then
        umask 077
        printf 'WSE_MGR_USER=%q\nWSE_MGR_PASS=%q\n' \
            "$W_USER" "$W_PASS" > "$WOWZA_ENV"
        chmod 600 "$WOWZA_ENV"

        echo "Credenciales guardadas localmente."

        (cd "$WOWZA" && bash lanzar-wowza.sh) || echo "[ERROR] No se pudo lanzar Wowza."
    else
        echo "[AVISO] No se han introducido credenciales. Se omite Wowza."
    fi

    unset W_USER W_PASS
fi

# ======================================================
# 4. SESION 5: OTROS ARCHIVOS MULTIMEDIA
# ======================================================

echo
echo "========== 4. CONTENIDO MULTIMEDIA =========="

for carpeta in "$S5/html/videos5" "$WOWZA/content" "$S5/directo"; do
    echo
    echo "--- $carpeta ---"

    if [ -d "$carpeta" ]; then
        find "$carpeta" -maxdepth 1 -type f \
            \( -name '*.mp4' -o -name '*.ogv' -o -name '*.webm' \
            -o -name '*.png' -o -name '*.zip' \) \
            -printf '%f (%s bytes)\n'
    else
        echo "Carpeta no encontrada."
    fi
done

# ======================================================
# 5. SESION 6: PROSODY
# ======================================================

echo
echo "========== 5. PROSODY =========="

if [ ! -f "$PROSODY/etc/prosody/prosody.cfg.lua" ]; then
    echo "[ERROR] No encuentro prosody.cfg.lua."
else
    mkdir -p "$PROSODY/data" "$PROSODY/etc/prosody/certs"

    if ! contenedor_existe prosody; then
        docker pull unclev/prosody-docker-extended:0.10
    fi

    iniciar_servicio prosody "$PROSODY" lanza-prosody.sh
fi

# ======================================================
# 6. SESION 6: PYTHON Y SLIXMPP
# ======================================================

echo
echo "========== 6. PYTHON Y SLIXMPP =========="

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] Python 3 no está instalado."
else
    if ! python3 -c "import venv" >/dev/null 2>&1; then
        sudo apt update
        sudo apt install -y python3-venv python3-pip
    fi

    if [ ! -d "$HOME/xmppenv" ]; then
        python3 -m venv "$HOME/xmppenv"
    fi

    source "$HOME/xmppenv/bin/activate"

    python -m pip install wheel slixmpp==1.8.6

    python -c "import slixmpp; print('[OK] Slixmpp instalado.')"
fi

# ======================================================
# 7. ESTADO FINAL
# ======================================================

echo
echo "========== 7. ESTADO FINAL =========="

echo
echo "--- CONTENEDORES ---"
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo
echo "--- DIRECCION IP ---"
hostname -I

echo
echo "--- NGINX ---"
curl -s -o /dev/null -w "HTTP %{http_code}\n" \
    http://localhost/ || true

echo
echo "--- WOWZA ---"
curl -s -o /dev/null -w "HTTP %{http_code}\n" \
    "http://localhost:1935/abr/smil:conejo.smil/playlist.m3u8" || true

echo
echo "--- PROSODY ---"
if contenedor_activo prosody; then
    docker logs --tail 12 prosody 2>&1
else
    echo "Prosody no está activo."
fi

# ======================================================
# 8. INSTRUCCIONES
# ======================================================

echo
echo "======================================================"
echo "              PREPARACION FINALIZADA"
echo "======================================================"

echo
echo "PAGINAS MULTIMEDIA:"
echo "http://localhost/"
echo "http://localhost/videos5/videojs.html"
echo "http://localhost/videojsHLS/index.html"
echo "http://localhost/videojsHLS/indexABR.html"

echo
echo "PARA ARRANCAR EL BOT:"
echo "cd \"$PROSODY/bot\""
echo "source ~/xmppenv/bin/activate"
echo "python bot.py"

echo
echo "RECUERDA:"
echo "- Los vídeos excluidos de Git deben copiarse manualmente."
echo "- Wowza necesita credenciales y contenido multimedia."
echo "- Prosody necesita certificados y cuentas configuradas."
echo "- Pidgin debe conectarse al dominio ingserv956."
echo
echo "FIN."
