#!/usr/bin/expect -f

set timeout 60
set mac "A0:5A:5D:0B:0D:A7"

set env(LC_ALL) C

proc aguardar {mensagem} {
    expect {
        -exact $mensagem { return }
        -re {Failed to (pair|connect|trust)} {
            puts "\nFalha na conexão."
            exit 1
        }
        timeout {
            puts "\nTempo de espera excedido."
            exit 1
        }
        eof {
            puts "\nBluetooth encerrado."
            exit 1
        }
    }
}

spawn bluetoothctl

aguardar "Agent registered"

send "remove $mac\r"

expect {
    "Device has been removed" {}
    "not available" {}
    timeout { exit 1 }
}

puts "\nPressione SHARE + PS no controle!"

send "scan on\r"

aguardar "Discovery started"
aguardar "$mac"

send "pair $mac\r"

aguardar "Pairing successful"

send "connect $mac\r"

aguardar "Connection successful"

send "trust $mac\r"

aguardar "trust succeeded"

send "scan off\r"

after 1000

send "info $mac\r"

after 2000

send "exit\r"

expect eof

puts "\nControle conectado com sucesso!"
