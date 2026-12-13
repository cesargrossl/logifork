from gpiozero import DigitalOutputDevice
from time import sleep

pinos = {
    17: "Ponte 1 - IN1",
    27: "Ponte 1 - IN2",
    22: "Ponte 1 - IN3",
    23: "Ponte 1 - IN4",
    24: "Ponte 2 - IN1",
    25: "Ponte 2 - IN2",
    5: "Ponte 2 - IN3",
    6: "Ponte 2 - IN4"
}

saidas = {}

try:
    for gpio in pinos:
        saidas[gpio] = DigitalOutputDevice(
            gpio, initial_value=False
        )

    while True:
        for gpio, descricao in pinos.items():

            print(f"TESTANDO GPIO {gpio} - {descricao}")

            saidas[gpio].on()
            sleep(5)

            saidas[gpio].off()
            sleep(2)

except KeyboardInterrupt:
    print("Teste encerrado")

finally:
    for saida in saidas.values():
        saida.off()
        saida.close()