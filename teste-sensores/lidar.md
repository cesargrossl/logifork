# Teste dos sensores RPLiDAR C1

## Configuração

- LiDAR 1: /dev/ttyUSB0
- LiDAR 2: /dev/ttyUSB1
- Baudrate: 460800

## Identificar os dispositivos

```bash
ls -l /dev/ttyUSB*
```

## Ativar o ambiente virtual

```bash
source .venv/bin/activate
```

## Teste individual

```bash
python3 teste-sensores/lidar/lidar.py
```

Alterar a variável PORTA no código para selecionar o LiDAR.

## Teste simultâneo

```bash
python3 teste-sensores/lidar/lidar_two.py
```

O teste verifica o recebimento de dados dos dois sensores durante 30 segundos.

## Encerrar

Pressionar CTRL+C.