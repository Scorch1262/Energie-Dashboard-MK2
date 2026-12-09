"""Topic-Suche: kurze, eigene Verbindung zum Broker, abonniert „#“ und sammelt für einige
Sekunden alle Topics mit ihrem letzten Wert. Hilft beim Eintragen der Messstellen."""

import socket
import time

from solar.modbus import friendly
from solar.mqtt import MqttConnection, MqttError, parse_packets, parse_publish

MAX_TOPICS = 3000


def topics_suchen(host, port, benutzer, passwort, client_id, sekunden=6.0, filter_text=""):
    sekunden = max(2.0, min(15.0, float(sekunden)))
    conn = MqttConnection(host, port, (client_id + "-suche")[:64], benutzer, passwort, keepalive=30, timeout=5)
    gefunden = {}
    try:
        conn.connect()
        conn.subscribe(["#"], packet_id=7)
        sock = conn.sock
        sock.settimeout(0.3)
        buf = b""
        ende = time.time() + sekunden
        while time.time() < ende:
            try:
                data = sock.recv(65536)
                if not data:
                    break
                buf += data
                if len(buf) > 5_000_000:
                    break
                pakete, buf = parse_packets(buf)
                for head, body in pakete:
                    if head >> 4 != 3:
                        continue
                    topic, payload, qos, pid = parse_publish(head, body)
                    if qos == 1 and pid is not None:
                        conn.puback(pid)
                    if filter_text and filter_text.lower() not in topic.lower():
                        continue
                    g = gefunden.get(topic)
                    if g is None:
                        if len(gefunden) >= MAX_TOPICS:
                            continue
                        g = gefunden[topic] = {"topic": topic, "n": 0, "wert": ""}
                    g["n"] += 1
                    g["wert"] = payload.decode("utf-8", "replace")[:160]
            except socket.timeout:
                pass
        return {"ok": True, "topics": sorted(gefunden.values(), key=lambda x: x["topic"].lower()),
                "voll": len(gefunden) >= MAX_TOPICS, "sekunden": sekunden}
    except (OSError, MqttError) as e:
        return {"ok": False, "fehler": str(e) if isinstance(e, MqttError) else
                friendly(e).replace(" und Modbus TCP im Wechselrichter freigeben", " – läuft der Broker?")}
    finally:
        conn.disconnect()
