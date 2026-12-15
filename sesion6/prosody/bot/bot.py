import os
import ssl
import ast
import operator
import logging
import getpass
import re

from slixmpp import ClientXMPP


TEST_JID = "test@ingserv956"


# Operaciones matemáticas permitidas
OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def calcular(expresion):
    if len(expresion) > 100:
        raise ValueError("Expresión demasiado larga")

    arbol = ast.parse(expresion, mode="eval")

    def evaluar(nodo):
        if isinstance(nodo, ast.Expression):
            return evaluar(nodo.body)

        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
            return nodo.value

        if isinstance(nodo, ast.BinOp):
            operador_seguro = OPERADORES.get(type(nodo.op))
            if operador_seguro is None:
                raise ValueError("Operación no permitida")

            izquierda = evaluar(nodo.left)
            derecha = evaluar(nodo.right)

            if isinstance(nodo.op, ast.Pow) and abs(derecha) > 100:
                raise ValueError("Exponente demasiado grande")

            return operador_seguro(izquierda, derecha)

        if isinstance(nodo, ast.UnaryOp):
            operador_seguro = OPERADORES.get(type(nodo.op))
            if operador_seguro is None:
                raise ValueError("Operación no permitida")
            return operador_seguro(evaluar(nodo.operand))

        raise ValueError("Expresión no permitida")

    resultado = evaluar(arbol)

    if isinstance(resultado, (int, float)) and abs(resultado) > 10**100:
        raise ValueError("Resultado demasiado grande")

    return resultado


def comparar_numeros(expresion):
    patron = r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*%\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*"
    coincidencia = re.fullmatch(patron, expresion)

    if not coincidencia:
        return None

    numero1 = coincidencia.group(1)
    numero2 = coincidencia.group(2)

    n1 = float(numero1)
    n2 = float(numero2)

    if n1 > n2:
        return f"el mayor es {numero1}"
    elif n2 > n1:
        return f"el mayor es {numero2}"
    else:
        return "los números son iguales"


class MiBot(ClientXMPP):

    def __init__(self, jid, clave):
        super().__init__(jid, clave)

        self.estados_test = {}

        self.add_event_handler(
            "session_start",
            self.callback_para_session_start
        )

        self.add_event_handler(
            "message",
            self.callback_para_message
        )

        self.add_event_handler(
            "changed_status",
            self.callback_cambio_estado
        )

        self.add_event_handler(
            "got_online",
            self.callback_usuario_disponible
        )

        self.add_event_handler(
            "got_offline",
            self.callback_usuario_no_disponible
        )

        self.add_event_handler(
            "chatstate_composing",
            self.callback_escribiendo
        )

        self.add_event_handler(
            "chatstate_paused",
            self.callback_pausa
        )

        self.add_event_handler(
            "chatstate_active",
            self.callback_activo
        )

        self.add_event_handler(
            "chatstate_inactive",
            self.callback_inactivo
        )

    async def callback_para_session_start(self, evento):
        self.send_presence()
        await self.get_roster()

        # Solicita permiso para recibir la presencia del usuario test.
        self.send_presence_subscription(pto=TEST_JID)

        print("Bot conectado correctamente.")
        print(f"Esperando mensajes y cambios de estado de {TEST_JID}.")

    def enviar_mensaje(self, destinatario, texto):
        mensaje = self.Message()
        mensaje["to"] = destinatario
        mensaje["type"] = "chat"
        mensaje["body"] = texto
        mensaje["chat_state"] = "active"
        mensaje.send()

        print(f"Respuesta enviada a {destinatario}: {texto}")

    async def callback_para_message(self, evento):
        if evento["type"] != "chat":
            return

        remitente = evento["from"]
        cuerpo = evento["body"]

        print(f"Mensaje recibido de {remitente}")
        print(f"Contenido: {cuerpo}")

        if cuerpo.startswith("="):
            expresion = cuerpo[1:]

            try:
                # Primero comprueba si se trata de una comparación.
                respuesta = comparar_numeros(expresion)

                # Si no es una comparación, realiza el cálculo normal.
                if respuesta is None:
                    resultado = calcular(expresion)
                    respuesta = str(resultado)

            except Exception as error:
                respuesta = f"Error en el cálculo: {error}"
        else:
            respuesta = f"¿{cuerpo}?"

        self.enviar_mensaje(remitente, respuesta)

    def callback_cambio_estado(self, presencia):
        remitente = str(presencia["from"].bare)

        if remitente != TEST_JID:
            return

        tipo = presencia["type"]
        show = presencia["show"]

        # No disponible no es el estado que utilizaremos en este ejercicio.
        if tipo == "unavailable":
            return

        if show == "dnd":
            nuevo_estado = "ocupado"
        else:
            nuevo_estado = "disponible"

        anterior = self.estados_test.get(remitente)

        if anterior == nuevo_estado:
            return

        self.estados_test[remitente] = nuevo_estado

        if anterior is None:
            print(f"Estado inicial de {remitente}: {nuevo_estado}")
            return

        if nuevo_estado == "ocupado":
            self.enviar_mensaje(
                remitente,
                "Veo que estás ocupado"
            )

        elif nuevo_estado == "disponible":
            self.enviar_mensaje(
                remitente,
                "Bienvenido de nuevo"
            )

    def callback_usuario_disponible(self, presencia):
        self.callback_cambio_estado(presencia)

    def callback_usuario_no_disponible(self, presencia):
        self.callback_cambio_estado(presencia)

    def callback_escribiendo(self, evento):
        print(f"{evento['from'].bare} está escribiendo...")

    def callback_pausa(self, evento):
        print(f"{evento['from'].bare} ha parado de escribir")

    def callback_activo(self, evento):
        print(f"{evento['from'].bare} está activo")

    def callback_inactivo(self, evento):
        print(f"{evento['from'].bare} está inactivo")


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)-8s %(message)s"
    )

    jid = os.environ.get("BOT_JID") or input(
        "JID del bot [bot@ingserv956]: "
    ).strip() or "bot@ingserv956"

    clave = os.environ.get("BOT_PASSWORD") or getpass.getpass(
        "Contraseña del bot: "
    )

    ip = os.environ.get("XMPP_SERVER", "localhost")
    puerto = int(os.environ.get("XMPP_PORT", "5222"))

    cliente = MiBot(jid, clave)
    cliente.register_plugin("xep_0085")

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    cliente.ssl_context = ssl_context

    print(f"Conectando a {jid} mediante {ip}:{puerto}...")

    cliente.connect((ip, puerto))
    cliente.process(forever=True)
