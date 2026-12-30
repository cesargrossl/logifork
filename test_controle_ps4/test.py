#!/usr/bin/env python3
"""LogiFork | Linux no Raspberry Pi 5. Apenas imprime cliques do controle Bluetooth."""
from pathlib import Path
from struct import Struct
from time import sleep

MAC = "a0:5a:5d:0b:0d:a7"
EVENTO = Struct("@llHHi")  # input_event do Linux de 64 bits
BOTOES = {
    304: "X", 305: "Círculo", 307: "Triângulo", 308: "Quadrado",
    310: "L1", 311: "R1", 312: "L2", 313: "R2", 314: "SHARE",
    315: "OPTIONS", 316: "PS", 317: "L3", 318: "R3", 272: "Touchpad",
    544: "Cima", 545: "Baixo", 546: "Esquerda", 547: "Direita"
}
DIRECOES = {(16, -1): "Esquerda", (16, 1): "Direita",
            (17, -1): "Cima", (17, 1): "Baixo"}


def clique(tipo, codigo, valor):
    if tipo == 1 and valor == 1:  # EV_KEY, somente pressionamento
        return BOTOES.get(codigo, f"Botão {codigo}")
    if tipo == 3:  # EV_ABS, somente o direcional digital
        return DIRECOES.get((codigo, valor))


def entradas():
    for evento in Path("/sys/class/input").glob("event*"):
        dispositivo = evento / "device"
        try:
            if (dispositivo / "uniq").read_text().strip().lower() != MAC:
                continue
            if (dispositivo / "id/bustype").read_text().strip() != "0005":
                continue
            yield Path("/dev/input") / evento.name
        except FileNotFoundError:
            continue


def main():
    import selectors
    with selectors.DefaultSelector() as seletor:
        print("Aguardando o controle PS4 via Bluetooth... Ctrl+C para sair.")
        while True:
            abertos = {chave.data for chave in seletor.get_map().values()}
            for caminho in entradas():
                if caminho not in abertos:
                    try:
                        arquivo = caminho.open("rb", buffering=0)
                    except FileNotFoundError:
                        continue
                    if not seletor.get_map():
                        print("Controle detectado. Pressione os botões.")
                    seletor.register(arquivo, selectors.EVENT_READ, caminho)
            if not seletor.get_map():
                sleep(1)
                continue
            for chave, _ in seletor.select(timeout=1):
                try:
                    dados = chave.fileobj.read(EVENTO.size)
                except OSError:
                    dados = b""
                if len(dados) != EVENTO.size:
                    seletor.unregister(chave.fileobj)
                    chave.fileobj.close()
                    if not seletor.get_map():
                        print("Controle desconectado. Aguardando reconexão...")
                    continue
                _, _, tipo, codigo, valor = EVENTO.unpack(dados)
                nome = clique(tipo, codigo, valor)
                if nome:
                    print(f"Clicou em {nome}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTeste encerrado.")
    except PermissionError as erro:
        print(f"Sem permissão para ler {erro.filename}. Verifique o acesso ao dispositivo.")
