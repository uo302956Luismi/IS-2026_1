import os
import ssl
import ast
import operator
import logging
import getpass

from slixmpp import ClientXMPP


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
            operador = OPERADORES.get(type(nodo.op))
            if operador is None:
                raise ValueError("Operación no permitida")

            izquierda = evaluar(nodo.left)
            derecha = evaluar(nodo.right)

            if isinstance(nodo.op, ast.Pow) and abs(derecha) > 100:
                raise ValueError("Exponente demasiado grande")

            return operador(izquierda, derecha)

        if isinstance(nodo, ast.UnaryOp):
            operador = OPERADORES.get(type(nodo.op))
            if operador is None:
                raise ValueError("Operación no permitida")
            return operador(evaluar(nodo.operand))

        raise ValueError("Expresión no permitida")

    resultado = evaluar(arbol)

    if isinstance(resultado, (int, float)) and abs(resultado) > 10**100:
        raise ValueError("Resultado demasiado grande")

    return resultado


class MiBot(ClientXMPP):

    def __init__(self, jid, clave):
        super().__init__(jid, clave)

        self.add_event_handler(
            "session_start",
            self.callback_para_session_start
        )

        self.add_event_handler(
            "message",
            self.callback_para_message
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
        print("Bot conectado correctamente.")

    async def callback_para_message(self, evento):
        if evento["type"] != "chat":
            return

        remitente = evento["from"]
        cuerpo = evento["body"]

        print(f"Mensaje recibido de {remitente}")
        print(f"Contenido: {cuerpo}")

        if cuerpo.startswith("="):
            try:
                resultado = calcular(cuerpo[1:])
                respuesta = str(resultado)
            except Exception as error:
                respuesta = f"Error en el cálculo: {error}"
        else:
            respuesta = f"¿{cuerpo}?"

        msg = self.Message()
        msg["to"] = remitente
        msg["type"] = "chat"
        msg["body"] = respuesta
        msg["chat_state"] = "active"
        msg.send()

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
        level=logging.DEBUG,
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
