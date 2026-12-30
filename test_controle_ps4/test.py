#!/usr/bin/env python3

"""
LogiFork - Teste do controle PS4 via Bluetooth
Raspberry Pi 5 - Ubuntu 24.04

Identifica os botões pressionados e liberados.
Não realiza acionamento de motores ou GPIO.
"""

from pathlib import Path
from struct import Struct
from time import sleep
import selectors


# ==========================================================
# CONFIGURAÇÕES
# ==========================================================

MAC = "a0:5a:5d:0b:0d:a7"

EVENTO = Struct("@llHHi")

# Ativar para visualizar todos os eventos de eixos
DEBUG_EIXOS = False


# ==========================================================
# MAPEAMENTO DOS BOTÕES
# ==========================================================

BOTOES = {
    304: "X",
    305: "CÍRCULO",
    307: "TRIÂNGULO",
    308: "QUADRADO",

    310: "L1",
    311: "R1",
    312: "L2",
    313: "R2",

    314: "SHARE",
    315: "OPTIONS",
    316: "PS",

    317: "L3",
    318: "R3",

    272: "TOUCHPAD",

    544: "CIMA",
    545: "BAIXO",
    546: "ESQUERDA",
    547: "DIREITA"
}


# ==========================================================
# MAPEAMENTO DO DIRECIONAL DIGITAL
# ==========================================================

DIRECOES = {
    (16, -1): "ESQUERDA",
    (16, 1): "DIREITA",
    (17, -1): "CIMA",
    (17, 1): "BAIXO"
}


# ==========================================================
# IDENTIFICAR EVENTOS
# ==========================================================

def clique(tipo, codigo, valor, dispositivo):

    # ------------------------------------------------------
    # BOTÕES DIGITAIS
    # ------------------------------------------------------

    if tipo == 1:

        nome = BOTOES.get(codigo, "NÃO IDENTIFICADO")

        if valor == 1:
            estado = "PRESSIONADO"

        elif valor == 0:
            estado = "LIBERADO"

        else:
            return

        print(
            f"[{dispositivo}] "
            f"BOTÃO: {nome:<18} | "
            f"CÓDIGO: {codigo:<4} | "
            f"VALOR: {valor} | "
            f"{estado}",
            flush=True
        )

    # ------------------------------------------------------
    # DIRECIONAL DIGITAL
    # ------------------------------------------------------

    elif tipo == 3 and codigo in (16, 17):

        nome = DIRECOES.get((codigo, valor), "NEUTRO")

        print(
            f"[{dispositivo}] "
            f"DIRECIONAL: {nome:<12} | "
            f"CÓDIGO: {codigo:<4} | "
            f"VALOR: {valor}",
            flush=True
        )

    # ------------------------------------------------------
    # EIXOS ANALÓGICOS E GATILHOS
    # ------------------------------------------------------

    elif tipo == 3 and DEBUG_EIXOS:

        print(
            f"[{dispositivo}] "
            f"EIXO | CÓDIGO: {codigo} | VALOR: {valor}",
            flush=True
        )

    # ------------------------------------------------------
    # CÓDIGOS DE VARREDURA
    # ------------------------------------------------------

    elif tipo == 4 and codigo == 4:

        print(
            f"[{dispositivo}] "
            f"SCAN CODE: {valor}",
            flush=True
        )


# ==========================================================
# LOCALIZAR CONTROLE BLUETOOTH
# ==========================================================

def entradas():

    for evento in Path("/sys/class/input").glob("event*"):

        dispositivo = evento / "device"

        try:

            endereco = (
                dispositivo / "uniq"
            ).read_text().strip().lower()

            barramento = (
                dispositivo / "id/bustype"
            ).read_text().strip()

            if endereco != MAC:
                continue

            if barramento != "0005":
                continue

            nome = (
                dispositivo / "name"
            ).read_text().strip()

            caminho = Path("/dev/input") / evento.name

            yield caminho, nome

        except (FileNotFoundError, OSError):
            continue


# ==========================================================
# ROTINA PRINCIPAL
# ==========================================================

def main():

    print("=" * 65)
    print("LOGIFORK - TESTE DO CONTROLE PS4 BLUETOOTH")
    print("=" * 65)
    print(f"MAC: {MAC}")
    print("Aguardando controle...")
    print("Pressione CTRL+C para finalizar.")
    print("=" * 65)

    sem_permissao = set()

    with selectors.DefaultSelector() as seletor:

        try:

            while True:

                abertos = {
                    chave.data
                    for chave in seletor.get_map().values()
                }

                # Procurar todos os eventos do controle
                for caminho, nome in entradas():

                    if caminho in abertos:
                        continue

                    try:

                        arquivo = caminho.open(
                            "rb",
                            buffering=0
                        )

                    except PermissionError:

                        if caminho not in sem_permissao:

                            print(
                                f"[ERRO] Sem permissão: {caminho}"
                            )

                            sem_permissao.add(caminho)

                        continue

                    except OSError:
                        continue

                    sem_permissao.discard(caminho)

                    seletor.register(
                        arquivo,
                        selectors.EVENT_READ,
                        caminho
                    )

                    print()
                    print("-" * 65)
                    print("[OK] CONTROLE DETECTADO")
                    print(f"Nome: {nome}")
                    print(f"Dispositivo: {caminho}")
                    print("-" * 65)
                    print("Pressione os botões...")
                    print()

                # Aguardar conexão
                if not seletor.get_map():

                    sleep(1)
                    continue

                # Monitorar eventos
                for chave, _ in seletor.select(timeout=1):

                    try:

                        dados = chave.fileobj.read(
                            EVENTO.size
                        )

                    except OSError:

                        dados = b""

                    # Detectar desconexão
                    if len(dados) != EVENTO.size:

                        seletor.unregister(chave.fileobj)
                        chave.fileobj.close()

                        print(
                            f"[AVISO] Dispositivo desconectado: "
                            f"{chave.data}"
                        )

                        if not seletor.get_map():

                            print(
                                "Aguardando reconexão..."
                            )

                        continue

                    # Interpretar evento recebido
                    _, _, tipo, codigo, valor = EVENTO.unpack(
                        dados
                    )

                    clique(
                        tipo,
                        codigo,
                        valor,
                        chave.data.name
                    )

        finally:

            for chave in list(seletor.get_map().values()):

                seletor.unregister(chave.fileobj)
                chave.fileobj.close()


# ==========================================================
# EXECUÇÃO
# ==========================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print()
        print("=" * 65)
        print("Teste encerrado.")
        print("=" * 65)