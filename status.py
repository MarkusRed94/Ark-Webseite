#!/usr/bin/env python3
import json
import os
import socket
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor


IP = "37.120.167.38"
APPID = 346110
MAX_SPIELER_STANDARD = 70
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "status.json")


# (Anzeigename, Query-Port, Name im Start-Befehl)
# Befehl wird zu: !request-ark <Name im Start-Befehl>
MAPS = [
    ("The Island", 27015, "The Island"),
    ("Scorched Earth", 27016, "ScorchedEarth"),
    ("The Center", 27017, "The Center"),
    ("Ragnarok", 27018, "Ragnarok"),
    ("Extinction", 27019, "Extinction"),
    ("Valguero", 27020, "Valguero"),
    ("Genesis: Part 1", 27021, "Genesis: Part 1"),
    ("Crystal Isles", 27022, "Crystal Isles"),
    ("Genesis: Part 2", 27023, "Genesis: Part 2"),
    ("Lost Island", 27024, "Lost Island"),
    ("Fjordur", 27025, "Fjordur"),
    ("Aberration", 27026, "Aberration"),
]



def steam_ports():
    url = (
        "https://api.steampowered.com/ISteamApps/GetServersAtAddress/v0001"
        f"?addr={IP}"
    )
    try:
        with urllib.request.urlopen(url, timeout=10) as antwort:
            daten = json.load(antwort)
    except (OSError, ValueError):
        return set()
    ports = set()
    for server in daten.get("response", {}).get("servers", []):
        if server.get("appid") == APPID:
            ports.add(int(server["addr"].rsplit(":", 1)[1]))
    return ports



def a2s_info(ip, port, timeout=3):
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
        for _ in range(4):
            pos = daten.index(b"\x00", pos) + 1
        pos += 2
        spieler = daten[pos]
        maximum = daten[pos + 1]
        return spieler, maximum
    except (OSError, ValueError, IndexError):
        return None
    finally:
        sock.close()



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
    steam = steam_ports()


    with ThreadPoolExecutor(max_workers=len(MAPS)) as pool:
        a2s_ergebnisse = list(
            pool.map(lambda m: a2s_info(IP, m[1]), MAPS)
        )


    maps = []
    for (name, port, befehlsname), a2s in zip(MAPS, a2s_ergebnisse):
        spieler = None
        maximum = MAX_SPIELER_STANDARD
        online = port in steam


        if a2s is not None:
            online = True
            spieler = a2s[0]
            if a2s[1] > 0:
                maximum = a2s[1]


        maps.append(
            {
                "name": name,
                "port": port,
                "online": online,
                "spieler": spieler if online else None,
                "max": maximum,
                "startbefehl": "!request-ark " + befehlsname,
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