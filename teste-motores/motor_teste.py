from gpiozero import DigitalOutputDevice
from time import sleep

IN1 = DigitalOutputDevice(17)
IN2 = DigitalOutputDevice(27)

try:
    print("Motor para frente")
    IN1.on()
    IN2.off()
    sleep(2)

    IN1.off()
    IN2.off()
    sleep(2)

    print("Motor para tras")
    IN1.off()
    IN2.on()
    sleep(2)

finally:
    IN1.off()
    IN2.off()

    IN1.close()
    IN2.close()

    print("Motor parado")