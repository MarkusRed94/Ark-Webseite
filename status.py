#!/usr/bin/env python3
import json
import os
import socket
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor



IP = "37.120.167.38"
MAX_SPIELER_STANDARD = 70
ABFRAGE_VERSUCHE = 2
PORT_VON = 27015
PORT_BIS = 27035
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "status.json")



# (Anzeigename, Standard-Port, Name im Start-Befehl, Kartenname laut Server)
# Befehl wird zu: !request-ark <Name im Start-Befehl>
# Die Zuordnung erfolgt ueber den Kartennamen, nicht ueber den Port.
MAPS = [
    ("The Island", 27015, "The Island", "TheIsland"),
    ("Scorched Earth", 27016, "ScorchedEarth", "ScorchedEarth"),
    ("The Center", 27017, "The Center", "TheCenter"),
    ("Ragnarok", 27018, "Ragnarok", "Ragnarok"),
    ("Extinction", 27019, "Extinction", "Extinction"),
    ("Valguero", 27020, "Valguero", "Valguero"),
    ("Genesis: Part 1", 27021, "Gen1", "Genesis"),
    ("Crystal Isles", 27022, "Crystal Isles", "CrystalIsles"),
    ("Genesis: Part 2", 27023, "Gen2", "Gen2"),
    ("Lost Island", 27024, "Lost Island", "LostIsland"),
    ("Fjordur", 27025, "Fjordur", "Fjordur"),
    ("Aberration", 27026, "Aberration", "Aberration"),
]




def a2s_info(ip, port, timeout=2):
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
        return {
            "servername": texte[0],
            "karte": texte[1],
            "spieler": spieler,
            "max": maximum,
        }
    except (OSError, ValueError, IndexError):
        return None
    finally:
        sock.close()




def frage_server(port):
    for _ in range(ABFRAGE_VERSUCHE):
        ergebnis = a2s_info(IP, port)
        if ergebnis is not None:
            return ergebnis
    return None




def ordne_zu(antworten):
    # antworten: {port: info}. Ergebnis: {map-index: (port, info)}
    zuordnung = {}
    benutzt = set()

    # 1. Durchgang: exakter Kartenname
    for index, (anzeige, standard, befehl, karte) in enumerate(MAPS):
        for port, info in antworten.items():
            if port in benutzt:
                continue
            if info["karte"].strip().lower() == karte.lower():
                zuordnung[index] = (port, info)
                benutzt.add(port)
                break

    # 2. Durchgang: Anzeigename steckt im Servernamen
    for index, (anzeige, standard, befehl, karte) in enumerate(MAPS):
        if index in zuordnung:
            continue
        for port, info in antworten.items():
            if port in benutzt:
                continue
            if anzeige.lower() in info["servername"].lower():
                zuordnung[index] = (port, info)
                benutzt.add(port)
                break

    return zuordnung




def schreibe_status(ergebnis):
    ordner = os.path.dirname(OUT)
    fd, temp_pfad = tempfile.mkstemp(dir=ordner, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as datei:
            json.dump(ergebnis, datei, ensure_ascii=False, indent=2)
        try:
            os.chmod(temp_pfad, 0o644)
        except OSError:
            pass


        # Windows: os.replace scheitert, wenn status.json gerade geoeffnet ist
        for _ in range(10):
            try:
                os.replace(temp_pfad, OUT)
                return
            except PermissionError:
                time.sleep(0.2)


        # Fallback: direkt in die Datei schreiben
        with open(OUT, "w", encoding="utf-8") as datei:
            json.dump(ergebnis, datei, ensure_ascii=False, indent=2)
    except OSError as fehler:
        print("Status konnte nicht geschrieben werden:", fehler)
    finally:
        if os.path.exists(temp_pfad):
            try:
                os.remove(temp_pfad)
            except OSError:
                pass




def main():
    ports = list(range(PORT_VON, PORT_BIS + 1))

    with ThreadPoolExecutor(max_workers=len(ports)) as pool:
        ergebnisse = list(pool.map(frage_server, ports))

    antworten = {}
    for port, info in zip(ports, ergebnisse):
        if info is not None:
            antworten[port] = info

    zuordnung = ordne_zu(antworten)

    maps = []
    for index, (anzeige, standard, befehl, karte) in enumerate(MAPS):
        spieler = None
        maximum = MAX_SPIELER_STANDARD
        port = standard
        online = index in zuordnung

        if online:
            port, info = zuordnung[index]
            spieler = info["spieler"]
            if info["max"] > 0:
                maximum = info["max"]

        maps.append(
            {
                "name": anzeige,
                "port": port,
                "online": online,
                "spieler": spieler if online else None,
                "max": maximum,
                "startbefehl": "!request-ark " + befehl,
            }
        )

    ergebnis = {
        "ip": IP,
        "aktualisiert": int(time.time()),
        "maps": maps,
    }

    schreibe_status(ergebnis)




if __name__ == "__main__":
    main()