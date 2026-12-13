
import os
import struct
import select

DISPOSITIVOS = [
    "/dev/input/js0",
    "/dev/input/js1"
]

EIXOS = {
    0: "Analogico esquerdo - Horizontal",
    1: "Analogico esquerdo - Vertical",
    2: "Eixo Z",
    3: "Eixo Rz",
    4: "Gas",
    5: "Brake",
    6: "Direcional horizontal",
    7: "Direcional vertical"
}

controles = {}

try:

    for dispositivo in DISPOSITIVOS:

        if os.path.exists(dispositivo):

            fd = os.open(
                dispositivo,
                os.O_RDONLY | os.O_NONBLOCK
            )

            controles[fd] = dispositivo

            print(f"Controle conectado: {dispositivo}")

    if not controles:
        print("Nenhum controle encontrado.")
        exit()

    print("\nLOGIFORK - TESTE DO CONTROLE USB")
    print("Pressione os botoes ou direcionais.")
    print("Ctrl+C para encerrar.\n")

    while True:

        disponiveis, _, _ = select.select(
            list(controles.keys()), [], [], 0.1
        )

        for fd in disponiveis:

            dados = os.read(fd, 8)

            if not dados:
                raise RuntimeError("Controle desconectado")

            if len(dados) != 8:
                continue

            tempo, valor, tipo, numero = struct.unpack(
                "<IhBB", dados
            )

            dispositivo = controles[fd]

            # Ignora eventos de inicializacao
            if tipo & 0x80:
                continue

            # Botoes
            if tipo == 0x01:

                estado = (
                    "PRESSIONADO" if valor else "SOLTO"
                )

                print(
                    f"[{dispositivo}] "
                    f"Botao {numero}: {estado}"
                )

            # Eixos e direcionais
            elif tipo == 0x02:

                if numero == 6:

                    if valor < 0:
                        comando = "ESQUERDA"
                    elif valor > 0:
                        comando = "DIREITA"
                    else:
                        comando = "CENTRALIZADO"

                elif numero == 7:

                    if valor < 0:
                        comando = "FRENTE"
                    elif valor > 0:
                        comando = "ATRAS"
                    else:
                        comando = "CENTRALIZADO"

                else:

                    comando = EIXOS.get(
                        numero, f"Eixo {numero}"
                    )

                print(
                    f"[{dispositivo}] "
                    f"{comando} | "
                    f"Eixo: {numero} | "
                    f"Valor: {valor}"
                )

except KeyboardInterrupt:

    print("\nTeste encerrado.")

except Exception as erro:

    print(f"Erro: {erro}")

finally:

    for fd in controles:
        os.close(fd)
