
import os
import struct
import select
import time
from gpiozero import Motor

# ==================================================
# CONFIGURACOES
# ==================================================

VELOCIDADE = 0.90

INVERTER_M1 = False
INVERTER_M2 = False
INVERTER_M3 = False
INVERTER_M4 = False

DISPOSITIVOS = [
    "/dev/input/js0",
    "/dev/input/js1"
]

EIXO_HORIZONTAL = 6
EIXO_VERTICAL = 7

# ==================================================
# PONTE H 1 - LADO ESQUERDO
# ==================================================

motor1 = Motor(forward=17, backward=27)
motor2 = Motor(forward=22, backward=23)

# ==================================================
# PONTE H 2 - LADO DIREITO
# ==================================================

motor3 = Motor(forward=24, backward=25)
motor4 = Motor(forward=5, backward=6)

motores = [motor1, motor2, motor3, motor4]

controles = {}
estados = {}

# ==================================================
# CONTROLE DOS MOTORES
# ==================================================

def acionar(motor, velocidade, inverter=False):

    if inverter:
        velocidade = -velocidade

    if velocidade > 0:
        motor.forward(velocidade)

    elif velocidade < 0:
        motor.backward(abs(velocidade))

    else:
        motor.stop()


def movimentar(esquerda, direita):

    acionar(motor1, esquerda, INVERTER_M1)
    acionar(motor2, esquerda, INVERTER_M2)

    acionar(motor3, direita, INVERTER_M3)
    acionar(motor4, direita, INVERTER_M4)


def frente():
    movimentar(VELOCIDADE, VELOCIDADE)


def atras():
    movimentar(-VELOCIDADE, -VELOCIDADE)


def esquerda():
    movimentar(-VELOCIDADE, VELOCIDADE)


def direita():
    movimentar(VELOCIDADE, -VELOCIDADE)


def parar():
    for motor in motores:
        motor.stop()


# ==================================================
# CONTROLE USB
# ==================================================

def principal():

    parar()

    for dispositivo in DISPOSITIVOS:

        if os.path.exists(dispositivo):

            fd = os.open(
                dispositivo,
                os.O_RDONLY | os.O_NONBLOCK
            )

            controles[fd] = dispositivo

            estados[fd] = {
                "x": None,
                "y": None,
                "habilitado": False
            }

            print(f"Controle encontrado: {dispositivo}")

    if not controles:
        print("Nenhum controle encontrado.")
        return

    print("\n====================================")
    print("LOGIFORK - CONTROLE USB")
    print("====================================")
    print("CIMA     - Frente")
    print("BAIXO    - Atras")
    print("ESQUERDA - Girar esquerda")
    print("DIREITA  - Girar direita")
    print("SOLTAR   - Parar")
    print("CTRL+C   - Encerrar")
    print("====================================\n")

    status_anterior = "PARADO"
    controle_ativo = None

    while True:

        # Verifica se o controle foi desconectado
        for dispositivo in controles.values():

            if not os.path.exists(dispositivo):
                parar()
                print("Controle desconectado!")
                return

        disponiveis, _, _ = select.select(
            list(controles.keys()),
            [],
            [],
            0.05
        )

        for fd in disponiveis:

            try:
                dados = os.read(fd, 8)

            except BlockingIOError:
                continue

            if len(dados) != 8:
                parar()
                return

            tempo, valor, tipo, numero = struct.unpack(
                "<IhBB", dados
            )

            inicializacao = bool(tipo & 0x80)
            tipo = tipo & 0x7F

            # Considera somente eventos de eixos
            if tipo != 0x02:
                continue

            estado = estados[fd]

            if numero == EIXO_HORIZONTAL:
                estado["x"] = valor

            elif numero == EIXO_VERTICAL:
                estado["y"] = valor

            else:
                continue

            x = estado["x"]
            y = estado["y"]

            if x is None or y is None:
                continue

            # Exige direcional centralizado ao iniciar
            if not estado["habilitado"]:

                if x == 0 and y == 0:
                    estado["habilitado"] = True

                continue

            if inicializacao:
                continue

            # Seleciona o primeiro controle utilizado
            if controle_ativo is None:

                if x == 0 and y == 0:
                    continue

                controle_ativo = fd

                print(
                    "Controle ativo:",
                    controles[fd],
                    flush=True
                )

            if fd != controle_ativo:
                continue

            # Identifica a direcao
            if x == 0 and y == 0:
                status = "PARADO"
                funcao = parar

            elif y < 0:
                status = "FRENTE"
                funcao = frente

            elif y > 0:
                status = "ATRAS"
                funcao = atras

            elif x < 0:
                status = "ESQUERDA"
                funcao = esquerda

            else:
                status = "DIREITA"
                funcao = direita

            # Executa somente quando mudar o movimento
            if status != status_anterior:

                parar()
                time.sleep(0.05)

                funcao()

                print(
                    f"Movimento: {status}",
                    flush=True
                )

                status_anterior = status


# ==================================================
# EXECUCAO
# ==================================================

try:

    principal()

except KeyboardInterrupt:

    print("\nControle interrompido.")

except Exception as erro:

    print(f"Erro: {erro}")

finally:

    parar()

    for motor in motores:
        motor.close()

    for fd in controles:
        os.close(fd)

    print("LogiFork - Motores desligados.")
