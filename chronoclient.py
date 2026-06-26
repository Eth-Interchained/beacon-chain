"""chronoclient — the agent-side caller for chronodaemon.

Vex runs this to talk to Mark's iMac daemon over a tunnel:
  1. GET  /connect?token=BOOTSTRAP  -> session_id, k_enc, k_mac
  2. POST /cmd with HMAC-signed + AES-GCM-encrypted commands
  3. GET  /config to read the environment on connect
"""
import json, os, binascii, urllib.request

class ChronoClient:
    def __init__(self, base_url: str, bootstrap: str):
        self.base = base_url.rstrip("/")
        self.bootstrap = bootstrap
        self.sid = None
        self.k_enc = None
        self.k_mac = None

    def _get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as r:
            return json.loads(r.read().decode())

    def _post(self, path, body):
        req = urllib.request.Request(self.base + path,
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())

    def config(self):
        return self._get("/config")

    def connect(self):
        r = self._get(f"/connect?token={self.bootstrap}")
        self.sid = r["session_id"]
        self.k_enc = binascii.unhexlify(r["k_enc"])
        self.k_mac = binascii.unhexlify(r["k_mac"])
        return r

    def cmd(self, op: str, args: dict = None):
        from chronodaemon.crypto import encrypt, decrypt, sign, verify
        if not self.sid:
            raise RuntimeError("not connected; call connect() first")
        pt = json.dumps({"op": op, "args": args or {}}).encode()
        blob = encrypt(pt, self.k_enc)
        mac = sign(blob, self.k_mac)
        r = self._post("/cmd", {"sid": self.sid,
                                "enc": binascii.hexlify(blob).decode(),
                                "mac": binascii.hexlify(mac).decode()})
        reply_blob = binascii.unhexlify(r["enc"])
        reply_mac = binascii.unhexlify(r["mac"])
        if not verify(reply_blob, reply_mac, self.k_mac):
            raise RuntimeError("reply HMAC failed")
        return json.loads(decrypt(reply_blob, self.k_enc).decode())

    def close(self):
        if self.sid:
            self._post("/close", {"sid": self.sid})
            self.sid = None
