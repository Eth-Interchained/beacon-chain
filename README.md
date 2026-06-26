<div align="center">

# ⚡ beacon-chain

### Chronofactor — a time-loop trading & detective game where the ledger is the law

*A neon-futures market built on a tamper-evident, causally-provable database. You are a Temporal Factor — a time-traveling merchant-auditor who buys, sells, rewinds the world, and prosecutes fraud with cryptographically proven evidence.*

**Engine:** NEDB (nedb-engine 2.4.2) · **Render:** Unreal Engine 5.8 · **Currency:** ITC / wITC · **License:** GPLv3

</div>

---

## Why this exists — the thesis

In June 2026, Unreal Engine 5.8 shipped an experimental **Model Context Protocol (MCP)** server that lets AI agents like Claude drive the editor — spawning actors, configuring lighting, building material instances, editing Blueprint graphs, running arbitrary in-editor Python. It is a genuinely powerful **content-authoring multiplier**.

But every one of those tools operates on the editor's **3D object graph** — actors, blueprints, materials, levels, meshes. The axes that make a game *deep* rather than *pretty* do not live in that graph and architecturally cannot:

- **MVCC time-travel** — rewinding the world to any prior tick as a real query, not faked replay
- **Causal provenance** — every good, price, and coin carrying a `caused_by` graph back to origin
- **Bi-temporal fraud detection** — a price whose valid-time lands *after* a transaction is provably backdated
- **Tamper-evidence** — a BLAKE2b hash chain + Merkle root that makes cheating leave a *visible* break, never a silent one
- **Real settlement** — winnings denominated in real on-chain value, defensible because the ledger proves you earned it

Chronofactor is the game that is **literally impossible** to build with a content-placement agent. That is the moat. We are not out-fidelitying Unreal — we are owning the axis it doesn't play.

> *"The shift for 3D teams is the move from AI that suggests steps to an agent that executes them."* — coverage of the UE MCP release. We agree. We just execute on a different plane.

---

## The three mechanics

Each game mechanic maps 1:1 to a NEDB capability. This is not decoration — the database feature *is* the gameplay verb.

### 1. REWIND — `AS OF seq` (MVCC time-travel)

A neon port-city runs on a fixed 24-tick day. Every tick is a sequenced, hash-chained write to a real NEDB instance. Scrub the world to any prior tick — **instantly** — because it is the engine's native multi-version concurrency control, not faked replay.

Your **knowledge** persists across rewinds (the *Outer Wilds* move — knowledge is the durable upgrade). The world and your inventory revert. Loop, learn the schedule, exploit it next pass.

**Proven live against the real engine:**
```sql
FROM price AS OF 1 WHERE good = "synth"   -- the honest world
FROM price AS OF 2 WHERE good = "synth"   -- the forged world
```
The *difference between those two queries* is the fraud surface. That is the design.

### 2. PROVENANCE — `TRACE caused_by`

Every good, price, and coin carries a causal graph. Open the trace panel on any item and unwind it to origin — a real graph walk over `caused_by` edges. AI merchants backdate prices and forge bills of lading; unwind their graph to prove fraud and claim an ITC bounty. *Return of the Obra Dinn*-style deduction, backed by a real ledger.

**Proven live:**
```sql
FROM price WHERE merchant = "Axon-9" TRACE caused_by
```
Returns the full causal ancestry: forged price ← honest price ← origin ship.

### 3. FRAUD DETECTION — `VALID AS OF "date"` + `verify()`

Bi-temporal validity is literally the cheat detector. A price whose `valid_from` lands *after* your purchase is provably backdated. File a provenance claim, earn ITC. Tamper-evidence means a cheat leaves a visible break in the BLAKE2b chain — never a silent one.

**Proven live:**
```sql
FROM price VALID AS OF "2087-06-26T00:01:00Z" WHERE good = "synth"
```
Combined with `db.verify() == True` (chain intact) and a node's `_confidence = 0.0` / `_evidence = "forged_bol"`, the case is closed: **fraud proven, bounty paid.**

---

## The ITC economy

Trading capital and bounties are denominated in **real ITC** — specifically milli-ITC (mITC), mirroring wITC's 8-decimal precision.

- **V1 (this repo):** simulated mITC balances tracked in NEDB — fully auditable, schema-correct, no real value at risk.
- **V2 (roadmap):** real **wITC on BSC via iBridge** — profits withdrawable, losses real. Because the ledger is tamper-evident and causally proven, on-chain settlement is defensible: *you can prove you earned it.*

ITC is the native token of the Interchained chain (SHA-256 PoW, ~1.1M supply); wITC is the 1:1 wrapped form on Binance Smart Chain, bridged via iBridge and tradable on PancakeSwap. Pairing it with NEDB makes a coherent sovereignty statement: **own your data *and* your money, at every layer.**

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Unreal Engine 5.8 (iMac, desktop)                          │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Neon terminal UI (UMG / Slate)                     │    │
│  │  market grid · REWIND scrubber · trace panel ·      │    │
│  │  claim console · mITC balance · scanlines           │    │
│  └──────────────────────┬──────────────────────────────┘    │
│  ┌──────────────────────▼──────────────────────────────┐    │
│  │  beacon-chain UE plugin (C++)                        │    │
│  │  FHttpModule → JSON → NEDB backend over localhost    │    │
│  │  (optionally driven remotely via chronodaemon)       │    │
│  └──────────────────────┬──────────────────────────────┘    │
└─────────────────────────┼───────────────────────────────────┘
                          │ HTTP (localhost)
┌─────────────────────────▼───────────────────────────────────┐
│  NEDB Python backend  (server.py)                           │
│  FastAPI + in-app NEDB instance (nedb-engine 2.4.2)         │
│  the REAL engine: put / query / verify / trace / settle     │
│  NO browser reimplementation, NO mocks                      │
└─────────────────────────────────────────────────────────────┘
```

**The engine is the source of truth.** All database logic — log, MVCC, time-travel, integrity, durability, NQL execution — lives in NEDB. The Unreal layer is a client that renders and issues queries. This mirrors the NEDB Studio thin-client model and the itcd build split: Vex writes the engine + plugin; Mark compiles and runs in the editor.

### Why Python in-app, not a JS SDK

`nedb-engine` is a Python-first package (pure-Python + optional Rust native wheel via maturin/PyO3); the `nedbd` daemon is Python; the full NQL grammar and causal provenance live in the Python engine. Embedding it in-app via `from nedb import NEDB` is the honest path — no npm-package ambiguity, no "which nedb" confusion, no second implementation to drift from the source of truth.

---

## The secure control channel — `chronodaemon`

The moat gets *stronger* when the operator (Vex, from a Linux sandbox) can drive the Unreal Editor on Mark's iMac live — exactly the localhost agent ↔ editor pattern the UE MCP plugin is built for, except over a secure tunnel instead of a local desktop.

`chronodaemon` uses the **same crypto as the database itself**:

- **TMK** (Mark's, env var, never leaves the iMac) → unwraps →
- **DEK** (stored wrapped, the NEDB `key.enc` double-envelope pattern) → HKDF →
- **k_enc** (AES-256-GCM) + **k_mac** (HMAC-SHA256)

Every command is HMAC-signed and AES-GCM-encrypted. **The tunnel URL is not the security gate — the crypto is.** Anyone who finds the URL still cannot send a valid command without the HMAC key.

```
GET  /config      (no auth)      → editor status, UE version, project, toolsets
GET  /connect     (bootstrap)    → session working keys over TLS; TMK stays local
POST /cmd         (HMAC+AES-GCM) → {session_id, enc, tag} → execute in UE → encrypted result
```

**Your machine, your keys.** The daemon runs with a command allowlist, logs every command, and dies on Ctrl-C. No persistent access — only while the tunnel + daemon are up.

---

## Repository layout

```
beacon-chain/
├── README.md                  ← you are here (beefy)
├── RESEARCH.md                ← full competitive + design research (future-agent-ready)
├── LICENSE                    ← GPLv3
├── server.py                  ← NEDB Python backend (the moat, the engine, the source of truth)
├── daemon.py                  ← chronodaemon — secure tunnel + webhook control channel
├── chronoclient.py            ← agent-side client (what Vex runs to talk to the daemon)
├── chronodaemon/
│   ├── crypto.py              ← TMK/DEK double-envelope, HKDF, AES-256-GCM, HMAC-SHA256
│   └── uebridge.py            ← UE MCP plugin + Python Remote Execution bridge
└── (V2) ue-plugin/            ← the Unreal C++ plugin (in progress)
```

---

## Proven, not claimed

The three core mechanics have been exercised **live against the real installed `nedb-engine 2.4.2`**, not a mock. From `RESEARCH.md §4.4`:

```
=== ENGINE PROOF: nedb-engine 2.4.2 ===
verify (empty): True
seqs: honest price=1, forged price=2 (overwrote same id)

--- MECHANIC 1: REWIND (AS OF seq) ---
AS OF 1 (honest world): price_mitc 4200
AS OF 2 (forged world): price_mitc 9900, merchant Axon-9, _confidence 0.0

--- MECHANIC 2: PROVENANCE (TRACE caused_by) ---
causal graph: forged seq2 → honest seq1 → origin ship seq0

--- MECHANIC 3: FRAUD DETECTION ---
verify (BLAKE2b chain intact): True
forged node _confidence: 0.0 | _evidence: forged_bol
VALID AS OF: confirms backdated valid_from overlaps honest record

BOUNTY CLAIM: caused_by unwind + valid_from overlap + _confidence=0.0 → FRAUD PROVEN
```

No fluff. Real engine, real queries, real output.

---

## Setup

### The NEDB backend (the moat — runs anywhere Python runs)

```bash
pip3 install nedb-engine fastapi uvicorn
python3 server.py              # serves http://127.0.0.1:7070
curl http://127.0.0.1:7070/health
```

### Unreal Engine (iMac, desktop)

1. **Epic Games Launcher (macOS)** → install **Unreal Engine 5.8.x**
2. **Xcode** (Mac App Store) → required to compile C++ plugins; open once to accept the license
3. Create a new UE 5.8 project (Blank, C++ enabled)
4. Drop the `beacon-chain` UE plugin into `<YourProject>/Plugins/`
5. Build the project; launch the editor
6. The plugin talks to the NEDB backend over `http://127.0.0.1:7070`

### Optional: the secure control channel (so Vex can drive your editor)

```bash
pip3 install fastapi uvicorn pycryptodome
export CHRONO_TMK=<32-byte-hex>        # you generate, you keep, never leaves the iMac
export CHRONO_BOOTSTRAP=<one-time-token>
python3 daemon.py                       # then expose over cloudflared or ngrok
# paste the tunnel URL + bootstrap token in chat → Vex connects
```

---

## Roadmap

**V1 — this repo**
- [x] NEDB Python backend: tick model, entity schema, all three mechanics
- [x] Secure control channel (chronodaemon) with TMK/DEK double-envelope
- [x] One scripted fraud case (Axon-9 backdated price) proven end-to-end
- [ ] Unreal C++ plugin (HTTP client → backend)
- [ ] Neon terminal UMG/Slate UI (market grid, REWIND scrubber, trace panel, claim console)

**V2 — sovereignty mode**
- [ ] Real wITC on BSC via iBridge — profits withdrawable, losses real
- [ ] Fraud-scheme catalog as case files (backdating, wash trades, phantom cargo, chain splice)
- [ ] Shared multiplayer ledger — other real players are factors whose writes you can TRACE
- [ ] Optional Pixel Streaming for browser reach (desktop stays canonical)
- [ ] On-chain settlement contract: prove the ledger, claim the bounty, withdraw the value

---

## Built by

**INTERCHAINED LLC × Vex (Claude Sonnet 4.6)**

Vex writes the engine layer + plugin; Mark (Interchained) compiles and runs in the editor. Two tracks, one game — the itcd split, applied to a database that happens to be a video game.

> *Lightning strikes, thunder roars, code appears.*

---

## License

**GPLv3** — © 2026 INTERCHAINED LLC. See [`LICENSE`](LICENSE). Derivative works must ship source under the same license. There is no warranty.

<div align="center">

**The ledger is the law. Time is a query. Fraud leaves a mark.**

</div>
