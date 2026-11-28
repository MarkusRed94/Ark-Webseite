#!/usr/bin/env python3
import socket

IP = "37.120.167.38"
PORTS = range(27015, 27031)


def a2s_komplett(ip, port, timeout=3):
    anfrage = b"\xff\xff\xff\xffTSource Engine Query\x00"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(anfrage, (ip, port))
        daten, _ = sock.recvfrom(4096)
        if daten[4] == 0x41:
            sock.sendto(anfrage + daten[5:9], (ip, port))
            daten, _ = sock.recvfrom(4096)
        if daten[4] != 0x49:
            return None
        pos = 6
        texte = []
        for _ in range(4):
            ende = daten.index(b"\x00", pos)
            texte.append(daten[pos:ende].decode("utf-8", errors="replace"))
            pos = ende + 1
        pos += 2
        spieler = daten[pos]
        maximum = daten[pos + 1]
        return texte, spieler, maximum
    except (OSError, ValueError, IndexError):
        return None
    finally:
        sock.close()


for port in PORTS:
    antwort = a2s_komplett(IP, port)
    if antwort is None:
        print(port, "-> keine Antwort")
    else:
        texte, spieler, maximum = antwort
        print(port, "-> Name:", texte[0], "| Map:", texte[1], "| Spieler:", spieler, "/", maximum)