import asyncio
from rplidarc1.scanner import RPLidar

BAUDRATE = 460800
TEMPO_TESTE = 30

lidar1 = RPLidar("/dev/ttyUSB0", BAUDRATE)
lidar2 = RPLidar("/dev/ttyUSB1", BAUDRATE)


async def testar():

    tarefa1 = asyncio.create_task(
        lidar1.simple_scan(make_return_dict=True)
    )

    tarefa2 = asyncio.create_task(
        lidar2.simple_scan(make_return_dict=True)
    )

    sucesso1 = 0
    sucesso2 = 0

    print("Iniciando teste simultaneo dos LiDARs")

    try:

        for segundo in range(1, TEMPO_TESTE + 1):

            await asyncio.sleep(1)

            for tarefa in (tarefa1, tarefa2):
                if tarefa.done():
                    tarefa.result()
                    raise RuntimeError("Varredura encerrada")

            pontos1 = len(lidar1.output_dict)
            pontos2 = len(lidar2.output_dict)

            if pontos1 > 0:
                sucesso1 += 1

            if pontos2 > 0:
                sucesso2 += 1

            print(
                f"[{segundo:02d}s] "
                f"LiDAR 1: {pontos1:4d} pontos | "
                f"LiDAR 2: {pontos2:4d} pontos"
            )

        print("\nRESULTADO DO TESTE")
        print(f"LiDAR 1: {sucesso1}/30 verificacoes com dados")
        print(f"LiDAR 2: {sucesso2}/30 verificacoes com dados")

        if sucesso1 == 30 and sucesso2 == 30:
            print("SUCESSO: ambos apresentaram dados.")
        else:
            print("ATENCAO: verificacoes sem dados.")

    finally:

        lidar1.stop_event.set()
        lidar2.stop_event.set()

        tarefa1.cancel()
        tarefa2.cancel()

        await asyncio.gather(
            tarefa1, tarefa2,
            return_exceptions=True
        )


if __name__ == "__main__":

    try:
        asyncio.run(testar())

    except KeyboardInterrupt:
        print("\nTeste interrompido.")

    finally:

        for lidar in (lidar1, lidar2):

            try:
                lidar.shutdown()
            except Exception as erro:
                print(erro)

        print("Teste encerrado.")