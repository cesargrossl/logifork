# 5.14. Conexão Bluetooth do controle PS4 ao Raspberry Pi 5

[LogiFork v1 · Atividade no Notion](https://app.notion.com/p/44680465609281d885b7d603f73884b3) · 30/12/2026 · **Concluída**

O controle funcionou via Bluetooth no Raspberry Pi 5 do LogiFork. O procedimento automatiza o pareamento e permite conferir os cliques pelo terminal, sem cabo e sem acionar motores, GPIO ou ROS 2.

| Ambiente do teste | Valor |
|---|---|
| Sistema | Ubuntu 24.04 LTS, 64 bits |
| Kernel e BlueZ | 6.8.0-1064-raspi e 5.72 |
| Controle | Wireless Controller · `A0:5A:5D:0B:0D:A7` |
| Diretório | `$HOME/Documents/workspace/logifork/test_controle_ps4` |

## Uso diário

1. Pressione **PS** uma vez e aguarde alguns segundos.
2. No terminal do Raspberry Pi, execute o bloco abaixo. Se estiver em `[bluetooth]#` ou `[Wireless Controller]#`, digite `exit` antes.

```bash
cd "$HOME/Documents/workspace/logifork/test_controle_ps4"
bluetoothctl info A0:5A:5D:0B:0D:A7
python3 test.py
```

3. Pressione os botões individualmente. O terminal deve mostrar mensagens como `Clicou em X` e `Clicou em R1`. Finalize com **Ctrl+C**.

Se o controle continuar desconectado, pressione PS e tente uma vez `bluetoothctl connect A0:5A:5D:0B:0D:A7`. Aguarde o resultado. Para erro de permissão, vá direto à seção 5. O script de pareamento remove o vínculo anterior e só deve ser usado na configuração inicial ou para refazê-lo.

## 1. Preparar o Raspberry Pi

Execute os blocos Bash no terminal normal. O ambiente virtual do projeto pode permanecer ativo. O teste usa apenas a biblioteca padrão do Python 3.

```bash
mkdir -p "$HOME/Documents/workspace/logifork/test_controle_ps4"
cd "$HOME/Documents/workspace/logifork/test_controle_ps4"
sudo apt update
sudo apt install -y bluez expect acl python3
sudo systemctl enable --now bluetooth
sudo modprobe uhid
sudo modprobe hid_playstation
bluetoothctl power on
```

Se o controle for outro, descubra o endereço dele com `bluetoothctl --timeout 20 scan on` enquanto mantém **SHARE + PS** pressionados até a luz piscar rapidamente. Substitua o MAC do controle em todo o guia, inclusive no Python, onde ele deve estar em minúsculas.

## 2. Conferir a configuração usada no LogiFork

```bash
grep -E '^(\[General\]|#?UserspaceHID=|#?ClassicBondedOnly=)' /etc/bluetooth/input.conf
```

Se já houver `UserspaceHID=true` sem `#`, siga para a seção 3. Para reproduzir a configuração do teste, faça uma cópia sem sobrescrever o backup anterior e abra o arquivo.

```bash
sudo cp -n /etc/bluetooth/input.conf /etc/bluetooth/input.conf.bak
sudo nano /etc/bluetooth/input.conf
```

Na seção `[General]` existente, ajuste ou descomente uma única linha para obter `UserspaceHID=true`. Mantenha a proteção `ClassicBondedOnly` no padrão. Salve com **Ctrl+O**, **Enter** e saia com **Ctrl+X**.

Se alterou o arquivo, execute `sudo systemctl restart bluetooth`. Isso interrompe temporariamente as outras conexões Bluetooth. O teste foi feito com essa configuração, mas não se verificou se ela é indispensável.

## 3. Automatizar o pareamento

O passo decisivo do procedimento é enviar `connect` assim que o BlueZ confirmar `Pairing successful`, sem aguardar a digitação manual. O script abaixo adapta a [solução publicada na issue #510 do TurtleBot 4](https://github.com/turtlebot/turtlebot4/issues/510). O arquivo tem extensão `.sh`, mas é interpretado pelo Expect.

No diretório de teste, abra `nano conectar_ps4.sh`, cole o conteúdo abaixo e salve. Se o arquivo já existir e funcionar, mantenha a versão local.

```tcl
#!/usr/bin/expect -f
set timeout 60
set env(LC_ALL) C
set mac "A0:5A:5D:0B:0D:A7"

proc aguardar {texto} {
    expect {
        -exact $texto { return }
        -re {Failed to (pair|connect|trust|start discovery)} {
            puts stderr "Falha no Bluetooth. Confira a mensagem acima."
            exit 1
        }
        timeout { puts stderr "Tempo esgotado aguardando $texto"; exit 1 }
        eof { puts stderr "bluetoothctl encerrado antes da conclusão"; exit 1 }
    }
}

spawn bluetoothctl
aguardar "Agent registered"
send -- "remove $mac\r"
expect {
    "Device has been removed" {}
    "not available" {}
    "not found" {}
    timeout { puts stderr "Não foi possível confirmar a remoção"; exit 1 }
    eof { exit 1 }
}
puts "Com o controle desligado, mantenha SHARE + PS até a luz piscar rapidamente."
send -- "scan on\r"
aguardar "Discovery started"
aguardar "$mac"
send -- "pair $mac\r"
aguardar "Pairing successful"
send -- "connect $mac\r"
aguardar "Connection successful"
send -- "trust $mac\r"
aguardar "trust succeeded"
send -- "scan off\r"
after 1000
send -- "exit\r"
expect eof
puts "Sequência concluída. Confirme a conexão e os eventos no Linux."
```

Execute no terminal e pressione **SHARE + PS** quando o script solicitar. Aguarde sem digitar comandos adicionais.

```bash
chmod +x conectar_ps4.sh
sudo ./conectar_ps4.sh
```

## 4. Confirmar o vínculo e a entrada no Linux

```bash
sleep 5
bluetoothctl info A0:5A:5D:0B:0D:A7
grep -i -B 3 -A 2 'A0:5A:5D:0B:0D:A7' /proc/bus/input/devices
```

Confira se **Paired, Bonded, Trusted e Connected** continuam em `yes`. Na saída do segundo comando, procure `Handlers=` com pelo menos um `eventN`. O número pode mudar a cada reconexão. A rotina Python lê esses eventos diretamente e dispensa `js0`.

## 5. Corrigir “Sem permissão para ler /dev/input/event6”

Se a leitura já funcionar, pule esta seção. Com o controle conectado, execute o bloco inteiro como usuário normal. Ele concede leitura apenas nas interfaces Bluetooth identificadas pelo MAC do controle, inclusive se o número de evento mudar.

```bash
mac="A0:5A:5D:0B:0D:A7"
for dev in /sys/class/input/event*; do
    if grep -iqx "$mac" "$dev/device/uniq" 2>/dev/null &&
       grep -qx '0005' "$dev/device/id/bustype" 2>/dev/null; then
        arquivo="/dev/input/${dev##*/}"
        sudo setfacl -m "u:$(id -un):r" "$arquivo" && echo "Leitura liberada em $arquivo"
    fi
done
```

Se nenhuma linha aparecer, confira o MAC e a seção 4. A permissão é temporária e pode precisar ser reaplicada após uma reconexão ou reinicialização.

## 6. Testar os botões

Se `test.py` já existe, basta executar `python3 test.py`. Para recriá-lo, abra `nano test.py` e use o código abaixo. A rotina mostra somente os pressionamentos e as direções digitais. A identificação dos botões pode variar em controles compatíveis.

```python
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
```

**Critério de sucesso** — Ao pressionar X, círculo, quadrado, triângulo, os botões superiores e o direcional, confirme que cada mensagem corresponde ao botão físico. Soltar o botão não deve gerar outro clique. Para testar uma nova sessão, desligue o controle e repita o uso diário.

## 7. Se a conexão cair

| Sintoma | Ação |
|---|---|
| `AlreadyExists` ao usar `pair` | Consulte `bluetoothctl info`. Se já existe vínculo, tente primeiro o uso diário. |
| `Rejected connection from !bonded device` | Verifique `Bonded`. Se estiver em `no`, refaça o pareamento pela seção 3. |
| `br-connection-busy` | Aguarde a tentativa atual terminar antes de enviar outro comando. |
| `Function not implemented (38)` ou `br-connection-create-socket` | Confira os registros abaixo. No LogiFork, a sequência automatizada funcionou após as tentativas manuais falharem. |
| Python aguardando sem detectar o controle | Confirme o MAC, a conexão e a presença de `eventN` na seção 4. |

```bash
sudo journalctl -u bluetooth --since "5 minutes ago" --no-pager
sudo dmesg | grep -Ei 'playstation|054c|hidp|uhid|wireless controller' | tail -25
```

Para desfazer somente a configuração da seção 2, confira primeiro se o backup corresponde à versão desejada. Restaure-o com `sudo cp /etc/bluetooth/input.conf.bak /etc/bluetooth/input.conf` e execute `sudo systemctl restart bluetooth`.

## Referências

- [GitHub – TurtleBot 4 – Issue #510](https://github.com/turtlebot/turtlebot4/issues/510) · comentário de 24/01/2025 sobre a automação com Expect.
- [PlayStation – Pareamento Bluetooth do DUALSHOCK 4](https://www.playstation.com/pt-br/support/hardware/ps4-pair-dualshock-4-wireless-with-pc-or-mac/).
- [Ubuntu 24.04 – Manual do setfacl](https://manpages.ubuntu.com/manpages/noble/man1/setfacl.1.html).

