
import curses
import time
from gpiozero import Motor

# ==================================================
# CONFIGURACOES
# ==================================================

VELOCIDADE = 0.40
TEMPO_SEGURANCA = 0.5

# Inverter individualmente se necessario
INVERTER_M1 = False
INVERTER_M2 = False
INVERTER_M3 = False
INVERTER_M4 = False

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


def principal(tela):

    curses.noecho()
    curses.cbreak()

    tela.keypad(True)
    tela.timeout(50)

    ultimo_comando = time.monotonic()
    comando_atual = None
    status = "PARADO"

    parar()

    comandos = {
        ord("w"): (frente, "FRENTE"),
        ord("s"): (atras, "ATRAS"),
        ord("a"): (esquerda, "ESQUERDA"),
        ord("d"): (direita, "DIREITA")
    }

    while True:

        tela.erase()

        tela.addstr(0, 0, "LOGIFORK - CONTROLE MANUAL")
        tela.addstr(2, 0, "W - Frente")
        tela.addstr(3, 0, "S - Atras")
        tela.addstr(4, 0, "A - Girar esquerda")
        tela.addstr(5, 0, "D - Girar direita")
        tela.addstr(6, 0, "ESPACO - Parar")
        tela.addstr(7, 0, "Q - Encerrar")

        tela.addstr(9, 0, f"Status: {status}")
        tela.addstr(
            10, 0,
            f"Velocidade: {VELOCIDADE * 100:.0f}%"
        )

        tela.refresh()

        tecla = tela.getch()

        if tecla in comandos:

            funcao, descricao = comandos[tecla]

            if tecla != comando_atual:
                parar()
                time.sleep(0.05)

            funcao()

            comando_atual = tecla
            status = descricao
            ultimo_comando = time.monotonic()

        elif tecla == ord(" "):

            parar()
            comando_atual = None
            status = "PARADO"

        elif tecla == ord("q"):

            parar()
            break

        # Para automaticamente sem comandos
        if time.monotonic() - ultimo_comando > TEMPO_SEGURANCA:

            parar()
            comando_atual = None
            status = "PARADO"


try:

    curses.wrapper(principal)

except KeyboardInterrupt:

    print("\nControle interrompido.")

finally:

    parar()

    for motor in motores:
        motor.close()

    print("LogiFork - Motores desligados.")
