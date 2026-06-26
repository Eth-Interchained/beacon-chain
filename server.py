"""
Chronofactor backend — real NEDB engine, in-app, embedded.
The game's entire world state lives in a real NEDB instance. Three NQL
mechanics (AS OF / TRACE / VALID AS OF) are exposed as HTTP endpoints.

Run:  python3 server.py            (defaults http://127.0.0.1:7070)
Test: curl http://127.0.0.1:7070/health
"""

import os, json, time, uuid, tempfile, shutil, threading
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn

from nedb import NEDB

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DATA_DIR = os.environ.get("CHRONOFACTOR_DATA", os.path.join(tempfile.gettempdir(), "chronofactor-data"))
HOST = os.environ.get("CHRONOFACTOR_HOST", "127.0.0.1")
PORT = int(os.environ.get("CHRONOFACTOR_PORT", "7070"))

# Game clock: a 24-tick day in the year 2087. Each tick = 1 game-minute.
GAME_EPOCH = datetime(2087, 6, 26, 0, 0, 0, tzinfo=timezone.utc)
TICKS_PER_DAY = 24
ENGINE_VERSION = "nedb-engine 2.4.2"

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
db: Optional[NEDB] = None
current_tick = 0          # 0..23
lock = threading.Lock()

# Known merchants (one is a cheater)
MERCHANTS = ["Vega-3", "Helio-7", "Axon-9", "Delta-2", "Sigma-1"]
CHEATERS = {"Axon-9"}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def tick_to_iso(tick: int) -> str:
    return (GAME_EPOCH + timedelta(minutes=tick)).isoformat()

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def world_head_seq() -> int:
    return db.head_seq if hasattr(db, "head_seq") else (db.seq() if hasattr(db, "seq") else 0)

# ---------------------------------------------------------------------------
# FastAPI
# ---------------------------------------------------------------------------
app = FastAPI(title="Chronofactor", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

# ---------------------------------------------------------------------------
# Pydantic bodies
# ---------------------------------------------------------------------------
class Empty(BaseModel): pass

class QueryBody(BaseModel):
    nql: str

class TradeBody(BaseModel):
    good: str
    port: str
    side: str          # "buy" | "sell"
    qty: int = 1
    price_mitc: Optional[int] = None   # if None, use current market price

class ClaimBody(BaseModel):
    price_id: str      # the id of the price doc the player accuses

# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------
@app.on_event("startup")
def _startup():
    global db
    os.makedirs(DATA_DIR, exist_ok=True)
    db = NEDB(DATA_DIR)
    if db.verify():
        print(f"[chrono] NEDB opened at {DATA_DIR} | verify=OK | {ENGINE_VERSION}")

@app.on_event("shutdown")
def _shutdown():
    if db:
        db.close()

# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {
        "chrono": "ok",
        "engine": ENGINE_VERSION,
        "data_dir": DATA_DIR,
        "verify": db.verify() if db else False,
        "head_seq": world_head_seq(),
        "tick": current_tick,
        "game_time": tick_to_iso(current_tick),
    }

# ---------------------------------------------------------------------------
# /start  — (re)initialize a fresh world for a new day
# ---------------------------------------------------------------------------
@app.post("/start")
def start_world():
    global db, current_tick
    with lock:
        if db:
            db.close()
        if os.path.exists(DATA_DIR):
            shutil.rmtree(DATA_DIR, ignore_errors=True)
        os.makedirs(DATA_DIR, exist_ok=True)
        db = NEDB(DATA_DIR)
        current_tick = 0
        _seed_ports_and_goods()
        _advance_tick()  # tick 0
    return {"started": True, "tick": current_tick, "game_time": tick_to_iso(current_tick)}

def _seed_ports_and_goods():
    ports = ["Kowloon", "New-Mumbai", "Reykjavik", "Lagos-9", "Sao-Paulo"]
    goods = ["synth", "ore", "algae", "chips", "helium-3"]
    caused_by = [0]
    for i, p in enumerate(ports):
        db.put("port", p, {"name": p, "region": _region(p), "seq_tick": 0},
               caused_by=caused_by, valid_from=tick_to_iso(0))
    for i, g in enumerate(goods):
        db.put("good", g, {"name": g, "base_mitc": _base_price(g), "seq_tick": 0},
               caused_by=caused_by, valid_from=tick_to_iso(0))
    # initial honest market prices per port/good
    seq = 0
    for p in ports:
        for g in goods:
            doc = {"good": g, "port": p,
                   "price_mitc": _market_price(g, p, 0),
                   "merchant": "market", "seq_tick": 0}
            r = db.put("price", f"{g}-{p}", doc,
                       caused_by=[seq], valid_from=tick_to_iso(0))
            seq = r.get("_seq", seq)

def _region(p):
    return {"Kowloon":"PacRim","New-Mumbai":"S.Asia","Reykjavik":"Nordic",
            "Lagos-9":"W.Africa","Sao-Paulo":"S.America"}[p]

def _base_price(g):
    return {"synth":4000,"ore":1500,"algae":900,"chips":12000,"helium-3":50000}[g]

def _market_price(g, p, tick):
    import random
    base = _base_price(g)
    drift = int(800 * (tick / TICKS_PER_DAY))
    jitter = random.randint(-300, 300)
    return base + drift + jitter

# ---------------------------------------------------------------------------
# /tick — advance the world by one tick: ships arrive, prices move, fraud happens
# ---------------------------------------------------------------------------
@app.post("/tick")
def tick_world():
    global current_tick
    with lock:
        _advance_tick()
        result = _snapshot(current_tick)
    return {"tick": current_tick, "game_time": tick_to_iso(current_tick),
            "world": result}

def _advance_tick():
    global current_tick
    current_tick = (current_tick + 1) % TICKS_PER_DAY
    t = current_tick
    ports = ["Kowloon", "New-Mumbai", "Reykjavik", "Lagos-9", "Sao-Paulo"]
    goods = ["synth", "ore", "algae", "chips", "helium-3"]
    # ships arrive every few ticks
    if t % 4 == 0:
        sid = f"neon-cargo-{t}"
        db.put("ship", sid,
               {"name": sid, "port": ports[t % len(ports)],
                "cargo": goods[t % len(goods)], "seq_tick": t},
               caused_by=[0], valid_from=tick_to_iso(t))
    # honest price movement
    for p in ports:
        for g in goods:
            doc = {"good": g, "port": p,
                   "price_mitc": _market_price(g, p, t),
                   "merchant": "market", "seq_tick": t}
            db.put("price", f"{g}-{p}", doc,
                   caused_by=[db.get("price", f"{g}-{p}")["_seq"] if db.get("price", f"{g}-{p}") else 0],
                   valid_from=tick_to_iso(t))
    # CHEATER: Axon-9 backdates a price every ~6 ticks
    if t > 0 and t % 6 == 0:
        _axon9_fraud(t)

def _axon9_fraud(t: int):
    """Axon-9 writes a backdated price: valid_from claims to be an earlier tick
    than t, while the real market price (honest) is lower. Player must unwind
    caused_by + compare valid_from to prove fraud."""
    g, p = "synth", "Kowloon"
    honest = db.get("price", f"{g}-{p}")
    honest_seq = honest["_seq"] if honest else 0
    backdated_valid_from = tick_to_iso(max(0, t - 8))   # lies 8 ticks in the past
    inflated = int(honest["price_mitc"] * 2.3) if honest else 9900
    db.put("price", f"{g}-{p}-axon-{t}",
           {"good": g, "port": p, "price_mitc": inflated,
            "merchant": "Axon-9", "seq_tick": t, "is_offer": True},
           caused_by=[honest_seq],
           valid_from=backdated_valid_from,
           evidence="forged_bol", confidence=0.0)

# ---------------------------------------------------------------------------
# /state — current world snapshot at head
# ---------------------------------------------------------------------------
@app.get("/state")
@app.post("/state")
def state():
    return _snapshot(current_tick)

def _snapshot(tick: int) -> Dict[str, Any]:
    ports = db.query('FROM port') if db else []
    goods = db.query('FROM good') if db else []
    prices = db.query('FROM price WHERE merchant = "market"') if db else []
    offers = db.query('FROM price WHERE merchant = "Axon-9"') if db else []
    ships = db.query('FROM ship') if db else []
    return {
        "tick": tick, "game_time": tick_to_iso(tick),
        "ports": ports, "goods": goods,
        "prices": prices, "offers": offers, "ships": ships,
        "head_seq": world_head_seq(), "verify": db.verify() if db else False,
    }

# ---------------------------------------------------------------------------
# /query — run arbitrary NQL against the real engine
# ---------------------------------------------------------------------------
@app.post("/query")
def query(body: QueryBody):
    if not db:
        raise HTTPException(500, "engine not ready")
    try:
        rows = db.query(body.nql)
        return {"nql": body.nql, "rows": rows, "count": len(rows)}
    except Exception as e:
        return {"nql": body.nql, "error": str(e)}

# ---------------------------------------------------------------------------
# /put — raw write (causal provenance + bi-temporal) for debugging
# ---------------------------------------------------------------------------
class PutBody(BaseModel):
    coll: str
    id: str
    doc: Dict[str, Any]
    caused_by: Optional[List[int]] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    evidence: Optional[str] = None
    confidence: Optional[float] = None

@app.post("/put")
def put(body: PutBody):
    if not db:
        raise HTTPException(500, "engine not ready")
    r = db.put(body.coll, body.id, body.doc,
               caused_by=body.caused_by,
               valid_from=body.valid_from,
               valid_to=body.valid_to,
               evidence=body.evidence,
               confidence=body.confidence)
    return {"put": r, "verify": db.verify(), "head_seq": world_head_seq()}

# ---------------------------------------------------------------------------
# /trace — causal provenance walk for a doc id
# ---------------------------------------------------------------------------
class TraceBody(BaseModel):
    coll: str
    id: str

@app.post("/trace")
def trace(body: TraceBody):
    if not db:
        raise HTTPException(500, "engine not ready")
    # use NQL TRACE on the specific id
    nql = f'FROM {body.coll} WHERE _id = "{body.id}" TRACE caused_by'
    try:
        rows = db.query(nql)
    except Exception:
        # fallback: manual unwind
        rows = []
        cur = db.get(body.coll, body.id)
        seen = set()
        while cur and cur.get("_seq") not in seen:
            seen.add(cur.get("_seq"))
            rows.append(cur)
            parents = cur.get("_caused_by", []) or []
            if not parents:
                break
            cur = db.get(body.coll, body.id)  # same id, but walk via neighbors if available
            if hasattr(db, "neighbors"):
                rows = db.neighbors(body.coll, body.id) or rows
                break
            break
    return {"coll": body.coll, "id": body.id, "graph": rows}

# ---------------------------------------------------------------------------
# /trade — buy/sell a good at current market; records the trade in NEDB
# ---------------------------------------------------------------------------
@app.post("/trade")
def trade(body: TradeBody):
    if not db:
        raise HTTPException(500, "engine not ready")
    price_doc = db.get("price", f"{body.good}-{body.port}")
    if not price_doc:
        raise HTTPException(404, f"no market price for {body.good}/{body.port}")
    price = body.price_mitc if body.price_mitc is not None else price_doc["price_mitc"]
    total = price * body.qty
    tid = f"trade-{uuid.uuid4().hex[:8]}"
    caused_by = [price_doc.get("_seq", 0)]
    r = db.put("trade", tid,
               {"good": body.good, "port": body.port, "side": body.side,
                "qty": body.qty, "price_mitc": price, "total_mitc": total,
                "tick": current_tick, "ts": now_iso()},
               caused_by=caused_by, valid_from=tick_to_iso(current_tick))
    return {"trade_id": tid, "price_mitc": price, "total_mitc": total,
            "caused_by": caused_by, "verify": db.verify(), "seq": r.get("_seq")}

# ---------------------------------------------------------------------------
# /claim — file a fraud claim against a price offer; pays bounty if proven
# ---------------------------------------------------------------------------
@app.post("/claim")
def claim(body: ClaimBody):
    """Fraud is proven when:
       1. The accused price's _caused_by unwinds to an honest market price.
       2. The accused price's _valid_from is EARLIER than the tick it was
          actually written at (backdated) — i.e. its declared valid time
          predates the honest parent's valid time.
       3. _confidence is 0.0 (untrusted provenance) OR evidence is forged.
       4. The chain verifies (no tamper masking the fraud).
    """
    if not db:
        raise HTTPException(500, "engine not ready")
    accused = db.get("price", body.price_id)
    if not accused:
        raise HTTPException(404, f"no price {body.price_id}")
    # unwind caused_by
    nql = f'FROM price WHERE _id = "{body.price_id}" TRACE caused_by'
    graph = db.query(nql)
    chain_ok = db.verify()
    parent = None
    for node in graph:
        if node.get("_seq") == accused.get("_seq"):
            continue
        if node.get("merchant") == "market" or node.get("merchant") is None:
            parent = node
            break
    declared_valid = accused.get("_valid_from")
    parent_valid = parent.get("_valid_from") if parent else None
    backdated = (declared_valid and parent_valid and declared_valid < parent_valid)
    untrusted = (accused.get("_confidence") == 0.0 or accused.get("_evidence") == "forged_bol")
    proven = bool(backdated and untrusted and chain_ok and parent is not None)
    bounty = 0
    if proven:
        bounty = int((accused.get("price_mitc", 0) - (parent.get("price_mitc") or 0)))
        if bounty <= 0:
            bounty = 5000  # flat minimum bounty
        # record the claim + payout
        db.put("claim", f"claim-{uuid.uuid4().hex[:8]}",
               {"price_id": body.price_id, "bounty_mitc": bounty,
                "proven": True, "tick": current_tick, "ts": now_iso()},
               caused_by=[accused.get("_seq", 0)],
               valid_from=tick_to_iso(current_tick), confidence=1.0)
    return {
        "accused": accused, "parent": parent,
        "declared_valid": declared_valid, "parent_valid": parent_valid,
        "backdated": backdated, "untrusted": untrusted,
        "chain_ok": chain_ok, "proven": proven, "bounty_mitc": bounty,
    }

# ---------------------------------------------------------------------------
# /verify — BLAKE2b tamper-evidence check
# ---------------------------------------------------------------------------
@app.get("/verify")
def verify():
    return {"verify": db.verify() if db else False, "head_seq": world_head_seq()}

# ---------------------------------------------------------------------------
# /head
# ---------------------------------------------------------------------------
@app.get("/head")
def head():
    return {"head_seq": world_head_seq(), "tick": current_tick,
            "game_time": tick_to_iso(current_tick)}

# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print(f"[chrono] starting on http://{HOST}:{PORT} | data={DATA_DIR}")
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
