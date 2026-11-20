import os
import json
import requests
from datetime import datetime, timedelta, timezone

TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = -1004443707334
DIAS_LIMITE = 0.0001
ARCHIVO = "miembros.json"
API = f"https://api.telegram.org/bot{TOKEN}"


def cargar():
    try:
        with open(ARCHIVO) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"offset": 0, "miembros": {}}


def guardar(datos):
    with open(ARCHIVO, "w") as f:
        json.dump(datos, f, indent=2)


estado = cargar()
ahora = datetime.now(timezone.utc)

# 1. Leer las entradas nuevas al grupo
r = requests.get(f"{API}/getUpdates", params={
    "offset": estado["offset"],
    "allowed_updates": json.dumps(["message"]),
}).json()

for upd in r.get("result", []):
    estado["offset"] = upd["update_id"] + 1
    msg = upd.get("message", {})
    if msg.get("chat", {}).get("id") != CHAT_ID:
        continue
    for u in msg.get("new_chat_members", []):
        if not u.get("is_bot"):
            estado["miembros"].setdefault(str(u["id"]), {
                "nombre": u.get("first_name", ""),
                "entrada": ahora.isoformat(),
            })

# 2. Expulsar a quienes cumplieron el plazo
limite = ahora - timedelta(days=DIAS_LIMITE)
for uid, datos in list(estado["miembros"].items()):
    if datetime.fromisoformat(datos["entrada"]) > limite:
        continue
    b = requests.post(f"{API}/banChatMember",
                      json={"chat_id": CHAT_ID, "user_id": int(uid)}).json()
    if b.get("ok"):
        requests.post(f"{API}/unbanChatMember",
                      json={"chat_id": CHAT_ID, "user_id": int(uid)})
        del estado["miembros"][uid]
        print(f"Expulsado: {datos['nombre']} ({uid})")
    else:
        print(f"No se pudo expulsar a {uid}: {b.get('description')}")

guardar(estado)
