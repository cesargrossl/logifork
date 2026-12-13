
from gpiozero import DigitalOutputDevice
from time import sleep

# Numeracao BCM dos GPIOs
IN1 = DigitalOutputDevice(17)
IN2 = DigitalOutputDevice(27)


def parar():
    IN1.off()
    IN2.off()


def frente():
    parar()
    IN1.on()


def tras():
    parar()
    IN2.on()


try:
    print("Iniciando teste da DRV8833")

    print("Motor para frente")
    frente()
    sleep(3)

    print("Motor parado")
    parar()
    sleep(2)

    print("Motor para tras")
    tras()
    sleep(3)

    print("Motor parado")
    parar()

    print("Teste concluido com sucesso")

except KeyboardInterrupt:
    print("Teste interrompido")

finally:
    parar()
    IN1.close()
    IN2.close()
