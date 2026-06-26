"""chronodaemon — secure agent<->Unreal control channel.

  TMK (owner-held, env)  ->  wraps  ->  DEK  ->  HKDF  ->  k_enc + k_mac
  GET  /config   (no auth)         environment + editor status
  GET  /connect  (bootstrap token) hands agent the session working keys
  POST /cmd      (HMAC + AES-GCM)  agent->editor command, encrypted reply

Run on the iMac:
  export CHRONO_TMK=<64-hex>            # 32-byte tenant master key
  export CHRONO_BOOTSTRAP=<token>       # one-time bootstrap token you share with Vex
  python3 daemon.py
  # then expose over a tunnel:
  cloudflared tunnel --url http://127.0.0.1:7099
  #  (or)  ngrok http 7099
"""
import os, json, time, binascii
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn

from chronodaemon.crypto import (rand, to_hex, from_hex, derive_keys,
                                 wrap_dek, unwrap_dek, encrypt, decrypt,
                                 sign, verify)
from chronodaemon.uebridge import UEBridge

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
TMK = os.environ.get("CHRONO_TMK")           # 64-hex (32B) — owner-held
BOOTSTRAP = os.environ.get("CHRONO_BOOTSTRAP", "chrono-bootstrap-dev")
HOST = os.environ.get("CHRONO_HOST", "127.0.0.1")
PORT = int(os.environ.get("CHRONO_PORT", "7099"))
DEK_FILE = os.environ.get("CHRONO_DEK_FILE", "dek.wrapped.json")

app = FastAPI(title="chronodaemon", version="0.1.0")

# session state
sessions: Dict[str, dict] = {}   # session_id -> {k_enc, k_mac, created}
bridge: Optional[UEBridge] = None

# ---------------------------------------------------------------------------
# DEK lifecycle: persist wrapped under the TMK, like NEDB key.enc
# ---------------------------------------------------------------------------
def _load_or_create_dek() -> bytes:
    if not TMK:
        raise RuntimeError("CHRONO_TMK not set (need 64-hex / 32 bytes)")
    tmk = from_hex(TMK)
    if os.path.exists(DEK_FILE):
        with open(DEK_FILE) as f:
            wrapped = json.load(f)
        return unwrap_dek(wrapped, tmk)
    dek = rand(32)
    wrapped = wrap_dek(dek, tmk)
    with open(DEK_FILE, "w") as f:
        json.dump(wrapped, f)
    return dek

# ---------------------------------------------------------------------------
@app.on_event("startup")
def _startup():
    global bridge
    dek = _load_or_create_dek()
    bridge = UEBridge()
    print(f"[chronodaemon] DEK loaded/wrapped under TMK | bridge mode={bridge.mode}")
    print(f"[chronodaemon] listening http://{HOST}:{PORT}")

# ---------------------------------------------------------------------------
# /config — no auth, environment + editor status (what I fetch on connect)
# ---------------------------------------------------------------------------
@app.get("/config")
def config():
    return {
        "daemon": "chronodaemon", "version": "0.1.0",
        "ue_mode": bridge.mode if bridge else "init",
        "ue_mcp_url": bridge.mcp_url if bridge else None,
        "dek_present": os.path.exists(DEK_FILE),
        "tmk_set": bool(TMK),
        "server_time": time.time(),
        "auth": {"scheme": "hmac+aes-gcm", "wrap": "tmk->dek double-envelope",
                 "kdf": "hkdf-sha256", "mac": "hmac-sha256"},
    }

# ---------------------------------------------------------------------------
# /connect — bootstrap token -> session working keys
# ---------------------------------------------------------------------------
class ConnectResp(BaseModel):
    session_id: str
    k_enc: str   # hex
    k_mac: str    # hex

@app.get("/connect")
def connect(token: str):
    if token != BOOTSTRAP:
        raise HTTPException(403, "bad bootstrap token")
    dek = _load_or_create_dek()
    k_enc, k_mac = derive_keys(dek)
    sid = to_hex(rand(16))
    sessions[sid] = {"k_enc": k_enc, "k_mac": k_mac, "created": time.time()}
    return {"session_id": sid, "k_enc": to_hex(k_enc), "k_mac": to_hex(k_mac)}

# ---------------------------------------------------------------------------
# /cmd — HMAC-signed + AES-256-GCM-encrypted command
# Body: {"sid":"..","enc":"<hex nonce||tag||ct>","mac":"<hex hmac>"}
#       where the plaintext is JSON {"op":..,"args":..}
# Reply: same shape, encrypted+signed
# ---------------------------------------------------------------------------
class CmdBody(BaseModel):
    sid: str
    enc: str
    mac: str

@app.post("/cmd")
async def cmd(body: CmdBody, request: Request):
    sess = sessions.get(body.sid)
    if not sess:
        raise HTTPException(403, "unknown session")
    k_enc, k_mac = sess["k_enc"], sess["k_mac"]
    blob = from_hex(body.enc)
    mac = from_hex(body.mac)
    if not verify(blob, mac, k_mac):
        raise HTTPException(401, "HMAC verify failed")
    try:
        pt = decrypt(blob, k_enc)
        cmd_obj = json.loads(pt.decode())
    except Exception as e:
        raise HTTPException(400, f"decrypt failed: {e}")
    # execute in UE
    result = bridge.execute(cmd_obj) if bridge else {"ok": False, "error": "no bridge"}
    # encrypt + sign the reply
    reply_pt = json.dumps(result).encode()
    reply_blob = encrypt(reply_pt, k_enc)
    reply_mac = sign(reply_blob, k_mac)
    return {"enc": to_hex(reply_blob), "mac": to_hex(reply_mac),
            "sid": body.sid}

# ---------------------------------------------------------------------------
# /close — tear down a session
# ---------------------------------------------------------------------------
@app.post("/close")
def close(sid: str):
    sessions.pop(sid, None)
    return {"closed": True, "sid": sid}

# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"daemon": "ok", "ue_mode": bridge.mode if bridge else "init",
            "sessions": len(sessions), "ts": time.time()}

if __name__ == "__main__":
    if not TMK:
        # dev convenience: generate a TMK for local testing if unset
        os.environ["CHRONO_TMK"] = to_hex(rand(32))
        globals()["TMK"] = os.environ["CHRONO_TMK"]
        print(f"[chronodaemon] DEV: generated ephemeral TMK (set CHRONO_TMK for prod)")
    print(f"[chronodaemon] starting on http://{HOST}:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
