"""chronodaemon.crypto — TMK/DEK double-envelope + HKDF + AES-256-GCM + HMAC.

Mirrors NEDB's own at-rest crypto:
  TMK (tenant master key, owner-held, env)  ->  wraps  ->  DEK (data enc key)
  DEK  ->  HKDF  ->  k_enc (AES-256-GCM) + k_mac (HMAC-SHA256)

The TMK never leaves the daemon host. The DEK is persisted wrapped (like
NEDB's key.enc). At /connect the daemon unwraps the DEK with the TMK, derives
session working keys, and hands them to the authorized agent over TLS.
"""
import os, binascii
from Crypto.Cipher import AES
from Crypto.Hash import SHA256, HMAC

# ---- random ----------------------------------------------------------------
def rand(n: int = 32) -> bytes:
    return os.urandom(n)

def to_hex(b: bytes) -> str:
    return binascii.hexlify(b).decode()

def from_hex(s: str) -> bytes:
    return binascii.unhexlify(s)

# ---- HKDF (RFC 5869) -------------------------------------------------------
def _hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    return HMAC.new(salt, ikm, SHA256).digest()

def _hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    t, okm, i = b"", b"", 1
    while len(okm) < length:
        t = HMAC.new(prk, t + info + bytes([i]), SHA256).digest()
        okm += t
        i += 1
    return okm[:length]

def derive_keys(dek: bytes):
    """DEK -> (k_enc 32B, k_mac 32B) via HKDF-SHA256."""
    prk = _hkdf_extract(b"chronofactor-salt-v1", dek)
    okm = _hkdf_expand(prk, b"chronofactor-session-enc-and-mac", 64)
    return okm[:32], okm[32:]

# ---- DEK wrap/unwrap (TMK wraps DEK, AES-256-GCM) --------------------------
def wrap_dek(dek: bytes, tmk: bytes) -> dict:
    cipher = AES.new(tmk, AES.MODE_GCM)
    ct, tag = cipher.encrypt_and_digest(dek)
    return {"nonce": to_hex(cipher.nonce), "ct": to_hex(ct), "tag": to_hex(tag)}

def unwrap_dek(wrapped: dict, tmk: bytes) -> bytes:
    cipher = AES.new(tmk, AES.MODE_GCM, nonce=from_hex(wrapped["nonce"]))
    return cipher.decrypt_and_verify(from_hex(wrapped["ct"]), from_hex(wrapped["tag"]))

# ---- payload encrypt/decrypt (AES-256-GCM, packed blob) --------------------
# blob layout: nonce(16) || tag(16) || ciphertext
def encrypt(pt: bytes, k_enc: bytes) -> bytes:
    cipher = AES.new(k_enc, AES.MODE_GCM)
    ct, tag = cipher.encrypt_and_digest(pt)
    return cipher.nonce + tag + ct

def decrypt(blob: bytes, k_enc: bytes) -> bytes:
    nonce, tag, ct = blob[:16], blob[16:32], blob[32:]
    cipher = AES.new(k_enc, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ct, tag)

# ---- HMAC-SHA256 -----------------------------------------------------------
def sign(data: bytes, k_mac: bytes) -> bytes:
    return HMAC.new(k_mac, data, SHA256).digest()

def verify(data: bytes, tag: bytes, k_mac: bytes) -> bool:
    h = HMAC.new(k_mac, data, SHA256)
    try:
        h.verify(tag)
        return True
    except ValueError:
        return False
