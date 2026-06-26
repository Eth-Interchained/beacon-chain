# RESEARCH.md — Chronofactor

> Research compiled for the Chronofactor build. Consumable cold by future agents.
> Authored by Vex (NEDB Maintainer agent) for Mark / Interchained, 2026-06-26.
> Theme: **Neon futures terminal (Bloomberg × cyberpunk)**. Backend: **Python, NEDB embedded in-app.**

---

## 0. TL;DR

Chronofactor is a 2D browser **time-loop trading-and-detective game** where NEDB's three
signature capabilities are load-bearing gameplay — not decoration — and ITC is the real
unit of account. You are a **Temporal Factor**: a time-traveling merchant-auditor in a
neon futures market where **rewinding the world is a real database query**, you **solve
crimes by reading a causal graph**, and your **winnings are withdrawable real value**.

The move is not to out-fidelity Unreal. It is to own an axis the Claude+Unreal MCP
pipeline architecturally cannot reach: **systemic causality, tamper-evident history, and
real on-chain settlement.** That moat is documented in §1.

Every mechanic below was **proven against the real nedb-engine 2.4.2** before this doc was
written. The proof output is in §4. No mocks, no browser reimplementation.

---

## 1. Competitive Landscape — Claude + Unreal Engine MCP (researched hard, not strawmanned)

### 1.1 What it actually is

Unreal Engine **5.8** (shipped 2026-06-17) embeds an **experimental Model Context Protocol
(MCP) server directly inside the editor process**. An MCP-compatible agent (Claude Code,
Gemini, Cursor, Codex, Windsurf, Copilot, MCP Inspector) connects over **local HTTP**
(default `127.0.0.1:8000/mcp`) and calls engine functions as structured tools. It is the
**first major AAA engine to ship native MCP server support**.

Sources: Engadget, VP Land, byteiota, cryptobriefing, Epic forums, wccftech, otontechnology.

### 1.2 The tool surface is large and structured

Far larger than a first pass suggests. Three layers:

**First-party (Epic, ships with 5.8):**
- Built on a **Toolset Registry / AllToolsets architecture** — surfaces Python or C++
  functions as AI-callable tools.
- Shipped toolsets: **SceneTools, ActorTools, MaterialInstanceTools, ObjectTools** +
  AgentSkillToolset.
- Meta-tools for discovery: `list_toolsets`, `describe_toolset`, `call_tool` (on-demand
  catalog so prompt cache stays warm).
- `ProgrammaticToolset.execute_tool_script` runs **arbitrary Python inside the editor
  process** with full access to every toolset API, the project on disk, the asset database,
  and editor-privileged functions.

**Community / third-party (substantially deeper):**
- **StraySpark Unreal MCP Server v4** — **370+ tools across 54 categories** (378 full
  registry). Catalog mode cuts fresh-session tool-definition cost ~95% (~3K vs ~60K
  tokens). `run_tool_script` executes multi-step tool programs as **one all-or-nothing
  editor transaction** with `dry_run`, `save_as` variables, `$var.path` refs, foreach loops,
  rollback on first failure. Closed-loop graph editing: `describe_graph`,
  `get_execution_paths`, `find_orphaned_nodes`. Modeling via GeometryScript (boolean, plane
  cut, extrude, UV unwrap, remesh), Chaos fracture, 9 PIE-control tools, 8 source-control,
  5 test-authoring, 7 runtime-debug. Structured outputs everywhere; universal named-undo
  transactions.
- **UnrealAIIntegrationPlatform (UAIP)** — **540+ commands + ~190 Toolset bridges ≈ 730+
  total**. Multi-transport (MCP / HTTP / WebSocket / CLI). Targets Claude Code, Codex,
  Cursor, Windsurf, Copilot. Slate tree dumps, world-state JSON, crash recovery,
  cross-asset graph editing. Win64.
- **GenOrca/UnrealMCPython** — Python-path MCP, no C++ rebuild; `generate_catalog.py`
  auto-exposes `ue_*(...)` functions as domain tools. Categories: blueprint (16), util
  (19), skeletal (17), anim_blueprint, game, texture, vision (viewport capture).
- **EpicLolia/UnrealPythonMCP** — Python remote execution; ToolsetRegistry integration
  (300+ built-in tools, schema-validated); `run_python_code` fallback.
- **appleweed, voodoofox, SallahBoussettah, self-taught-code-tokushima** — additional
  Python-bridge and TCP-server MCP implementations (82–87 tool ranges).

**Epic official Claude Code plugin:** `EpicGames/unreal-engine-skills-for-claude-code-plugin`
— "hundreds of tools exposed via Unreal's ToolsetRegistry across 30+ toolsets: actors,
blueprints, materials, Niagara, Control Rigs, Sequencer, State Trees, widgets, Gameplay
Ability System, automation testing."

### 1.3 Demonstrated capabilities (what agents have actually done)

- Claude Code pulls objects from an asset library and places them in a virtual living room;
  objects remain manually editable.
- Claude Code builds a city from a prompt — places roads, buildings, parks; auto-adjusts as
  assets are added; iterates lighting, materials, atmosphere.
- "Automate asset creation, testing and optimization." Access to blueprints, assets,
  levels, materials, meshes.
- On-stage failure shown unedited: Claude misread an overcast-sky request and tweaked a
  cloud material wrong — fix was a follow-up prompt. Output is real geometry/PCG graphs,
  not a rendered image, so mistakes are correctable starting points.

### 1.4 The honest limitations (where MCP genuinely can't reach)

These are the seams our game lives in:

1. **Experimental, not production.** Epic labels it experimental; APIs and data formats
   may change; "not designed for remote use."
2. **No authentication layer; localhost-only binding.** Not a production runtime.
3. **Serial execution on the game thread.** Tool calls execute serially — limits how much
   an agent can run in parallel against a live project.
4. **Operates on the editor's 3D object graph** — actors, blueprints, materials, levels,
   meshes, Slate widgets. That graph has **no native concept of**: MVCC time-travel as a
   query, causal `caused_by` provenance, bi-temporal `VALID AS OF` validity intervals,
   BLAKE2b tamper-evidence, or on-chain settlement. These would have to be bolted on as
   custom toolsets — and even then they'd be editor authoring tools, not a runtime ledger.
5. **LLMs still hallucinate.** Giving an AI direct control over engine core systems
   introduces failure modes that don't exist when a human clicks.
6. **Gap between demo and shipped product.** "No studio has yet pointed to a released game
   or film built end-to-end on this AI pipeline." AI meshes arrive with messy topology
   needing retopology; AI video lacks temporal coherence.
7. **Epic's own framing:** it is a **content-authoring multiplier with human control all
   the way through** (Sweeney: "we built an MCP server so people could bring Claude code,
   Gemini, or whatever tool they prefer"; Wassmer: "human control all the way through the
   pipeline"). Explicitly NOT autonomous game generation.

### 1.5 Our lane (the moat)

We do not compete on 3D fidelity — we'd lose to a AAA engine with 370+ structured tools.
We compete on **systemic depth a content-placement agent cannot touch**:

| Axis | Unreal MCP | Chronofactor (NEDB) |
|------|-----------|---------------------|
| Rewind the world | Replay/undo in editor | **Real `AS OF seq` MVCC query — instant, any tick** |
| Provenance | Asset history metadata | **Real `caused_by` causal graph, `TRACE` walk** |
| Fraud detection | None | **Bi-temporal `VALID AS OF` + tamper-evident chain** |
| Settlement | None | **Real ITC/wITC on BSC via iBridge — withdrawable** |
| Runtime vs authoring | Editor authoring tool | **Live runtime ledger the game queries each frame** |

A game where *rewinding the world is a real database query*, where you *solve crimes by
reading a causal graph*, and where your *winnings are withdrawable real value* is literally
impossible to build with a content-placement agent. That is the moat.

---

## 2. Time-Travel & Causality Game-Design Principles

Researched from Braid, Outer Wilds, Return of the Obra Dinn, and the academic time-loop
literature. These shape how our three mechanics should *feel*.

### 2.1 Braid (Jonathan Blow) — rewind as the core verb

- Rewind your personal timeline, watch events play in reverse, resume forward play **with
  full awareness of prior timelines.** This is exactly our knowledge-persistence model.
- The rewind **eliminates saves/lives/health** — players rewind to undo mistakes. Our
  REWIND does the same: no "game over," just scrub back.
- **Backwards events are a crafted illusion** — the game isn't reversing real physics, it
  simulates backwards behavior to look consistent when rewound. Our engine *doesn't fake
  this* — `AS OF seq` is a real historical query, which is strictly stronger and worth
  celebrating in the UI.
- **Constrain elements to preserve the conceit.** Braid removes green objects/moving
  platforms early to avoid exposing the scaffolding. Lesson: keep the rewind surface
  coherent — don't let players see the seams. Our seams are honest (it's a real query), so
  we can actually *show* them (the trace panel).
- GDC 2010 talk: "The Implementation of Rewind in Braid" — the technical/design reference.

### 2.2 Outer Wilds — knowledge is the durable upgrade

- A repeating **22-minute loop**; the sun goes supernova unless you reset/die earlier.
- **No combat, XP, or permanent inventory.** Main form of advancement is **epistemic**: the
  world resets, but the player's understanding and the ship-log clue map **accumulate.**
- **Repeatable causality:** planetary processes run on a fixed schedule (sand shifts between
  Hourglass Twins, Brittle Hollow's crust falls into its black hole, Giant's Deep cyclones
  throw islands). Places open at minute 5, buried by minute 15, reachable only at a warp
  alignment that was always present.
- **This is our core loop.** The world (prices, ships, rumors) resets each pass, but the
  player's *knowledge of the schedule* persists — exactly the "metroidvania of knowledge"
  pattern. REWIND lets you re-explore any tick; what you carry forward is what you learned.
- Hitchens' framework (used in the Outer Wilds thesis): **game world time** (linear, resets)
  vs **game progress time** (nonlinear, layered) vs **player progress time** (knowledge
  accumulation). Our ledger-of-knowledge is the player-progress-time layer.

### 2.3 Return of the Obra Dinn — deduction from a frozen ledger

- You reconstruct deaths from frozen moments — a **deductive ledger**. Each death is a
  causal event you unwind to its origin.
- Our PROVENANCE panel is this: open any item/price/coin, unwind its `caused_by` graph to
  origin, read the story of how it got here. AI merchants backdate and forge; you prove it.
- The aesthetic register (Obra Dinn's 1-bit look) maps to our **neon terminal** — a
  forensic, data-first presentation where the ledger *is* the game.

### 2.4 Time-loop design decalogue (academic)

From "Play Again: A Decalogue to designing time loops in video games":
- Time-loop games (Sexy Brutale, Minit, Outer Wilds, Twelve Minutes, Deathloop, Majora's
  Mask) use a **ticking clock + world changes** rather than player skill to create challenge.
- Challenge comes from **missing information** about surroundings, actions, and the
  constant changes to the world over time.
- Via repetition, players learn the **"whats" and "whens"** — like a metroidvania where
  instead of new abilities they receive **useful information.**
- **Design guideline for us:** the fraud schemes are the "whats and whens." Each loop you
  learn one merchant's cheat schedule; next pass you catch them with a provenance claim.

### 2.5 Synthesis — the three feelings we want

1. **Rewind feels like a superpower you earned** (Braid) — but here it's a *real query*,
   not faked replay. Show the seq number. Let the player feel the database.
2. **Knowledge is the only thing that survives a loop** (Outer Wilds) — the
   ledger-of-knowledge is sacred; the world/inventory are disposable.
3. **The ledger is the detective board** (Obra Dinn) — every node has a story; unwinding
   the graph *is* the gameplay, rendered as a neon causal graph.

---

## 3. Web Stack Survey (for the V1 client)

Goal: **fast iteration, no build step, single-file canvas.** Surveyed 2026-era lightweight
options. We are NOT committing to a heavy engine — V1 is a neon terminal, mostly data +
canvas, with minimal sprite work.

| Option | Size | Build | Notes |
|--------|------|-------|-------|
| **Vanilla canvas (chosen)** | 0 | none | Zero deps, zero install, instant iterate. Right for a terminal/data game. |
| TinyTS | ~88KB / ~27KB gzip | optional | TS-first, fixed-timestep, WebGL2+Canvas2D fallback, ECS, audio ADSR. Strong if we want a real engine later. |
| Litecanvas | ~4KB | none | Minimal init/update/draw loop, ZzFX audio. Smallest real option. |
| Limn Engine | single script | none | Display + Component classes, tilemap, dual-canvas buffering. Good if we add tilemaps. |
| melonJS | tree-shakeable ES module | optional | Full 2D stack (physics, tilemaps, audio, particles). Heavier; V2 candidate if scope grows. |
| web2d | TS, Worker+SharedArrayBuffer | optional | Stateless per-frame rendering. Niche; overkill for V1. |

**Decision:** V1 = single-file vanilla canvas, no build step. We're rendering a neon
terminal — grids, text, sparkline prices, a causal-graph panel, scanlines. Canvas2D is
more than enough and keeps the iterate loop instant. Portable into Portal/React for V2
where it joins the Interchained ecosystem (studio.interchained.org model).

---

## 4. NEDB → Game Mechanic Mapping (PROVEN against real engine)

### 4.1 The engine is real and current

- **Package:** `nedb-engine` **2.4.2** (installed in sandbox, native manylinux wheel).
- **Import:** `from nedb import NEDB`
- **Instantiate:** `db = NEDB(path)` — path is the data directory; `NEDB()` = in-memory.
- **Also exported:** `parse_nql`, `Sequencer`, `wrap_redis`, `MongoCompat`, `RedisCompat`,
  `SQLCompat`, `merkle`, `proof`, `verify_proof`, `save_snapshot`, `load_snapshot`, etc.
- **NEDB methods (verified signatures):**
  - `put(coll, id, doc, client='local', nonce=None, idem=None, ttl_s=None, caused_by=None, evidence=None, confidence=None, valid_from=None, valid_to=None) -> dict`
  - `get(coll, id, as_of=None) -> Optional[dict]`
  - `query(nql: str) -> List[dict]` — runs full NQL
  - `verify() -> bool` — BLAKE2b tamper-evidence check
  - `head` (property) — current Merkle head
  - `delete`, `checkpoint`, `create_index`, `neighbors`, `inbound`, `link`, `unlink`,
    `put_file`/`get_file`/`file_proof`/`file_root` (file storage + Merkle), `expire`,
    `sweep`, `rebuild`, `verify_determinism`, `verify_proof`, `rewrap_key`.

### 4.2 NQL grammar (VERIFIED — two tokenizer lessons learned)

```
FROM coll
  [AS OF <seq>]              ← MUST come right after FROM, before WHERE
  [VALID AS OF "<iso-date>"] ← bi-temporal: transaction time + valid time
  [WHERE field = "value" ...] ← string literals MUST be quoted ("Axon-9", not Axon-9)
  [ORDER BY field [DESC]]
  [LIMIT n]
  [GROUP BY field COUNT|SUM|AVG|MIN|MAX]
  [TRACE caused_by [REVERSE]]
  [SEARCH "text"]
```

**Two real-engine gotchas caught by testing directly (the "test it, then build" rule):**
1. `AS OF` comes **immediately after `FROM coll`**, before `WHERE`. Putting it after
   `WHERE` raises `NQL: unexpected trailing tokens`.
2. String literals with hyphens **must be quoted**: `WHERE merchant = "Axon-9"`. Unquoted,
   the tokenizer reads `Axon` minus `9` and fails.

### 4.3 MVCC semantics (VERIFIED) — important for game design

`AS OF n` returns the **latest version of each id at or before seq n.** A `put` on an
existing id **overwrites** (NEDB put = full replace, merge semantics handled by caller).
So in our proof: honest price was seq 1 (@4200), forged price was seq 2 (@9900, same id).
- `AS OF 1` → honest world (4200)
- `AS OF 2` → forged world (9900)

**Game-design implication:** REWIND isn't "step back one tick" — it's "show me the world
as it stood at any seq." The scrubber maps to seq values, and the player learns that a
single id can have multiple historical versions. That's a feature: the *difference* between
`AS OF 1` and `AS OF 2` is literally the fraud.

### 4.4 The three mechanics, proven live

Ran the full scripted-fraud scenario against nedb-engine 2.4.2. **Real output:**

```
=== ENGINE PROOF: nedb-engine 2.4.2 ===
verify (empty): True

seqs: honest price=1, forged price=2 (overwrote same id)

--- MECHANIC 1: REWIND (AS OF seq) — MVCC returns latest version at-or-before seq ---
AS OF 1 (honest world): [{"good":"synth","port":"Kowloon","price_mitc":4200,...,"_seq":1}]
AS OF 2 (forged world): [{"good":"synth","port":"Kowloon","price_mitc":9900,"merchant":"Axon-9",...,"_seq":2}]

--- MECHANIC 2: PROVENANCE (TRACE caused_by) ---
causal graph of the forged price:
  seq 1 | id synth-kowloon | _caused_by [0] | price 4200
  seq 0 | id neon-cargo-7  | _caused_by [0] | price None

--- MECHANIC 3: FRAUD DETECTION ---
verify (BLAKE2b chain intact): True
forged node _confidence: 0.0 | _evidence: forged_bol
VALID AS OF (bi-temporal at purchase instant):
  seq 2 | _valid_from 2087-06-26T00:01:00Z | price 9900 | merchant Axon-9

BOUNTY CLAIM: caused_by unwind [1, 0] + valid_from overlaps honest seq 1 + _confidence=0.0 -> FRAUD PROVEN
=== END PROOF ===
```

**Mapping:**

| Game mechanic | NEDB feature | NQL / call | What the player does |
|--------------|--------------|-----------|----------------------|
| **REWIND** | MVCC time-travel | `FROM price AS OF <seq> WHERE ...` | Scrub the world to any tick; knowledge persists, world+inventory revert |
| **PROVENANCE** | Causal provenance | `FROM price WHERE merchant="X" TRACE caused_by` | Open trace panel, unwind causal graph to origin, read the story |
| **FRAUD DETECTION** | Bi-temporal validity + tamper-evidence | `FROM price VALID AS OF "<iso>"` + `verify()` | Catch backdated prices (valid_from after purchase); file a provenance claim, earn ITC |

**The cheat-detection logic (concrete):** a price is provably backdated if its
`_valid_from` lands at/after the player's purchase timestamp while the merchant claims it
predated the trade — OR if `_confidence == 0.0` with `_evidence` flagged forged. The
`caused_by` unwind proves the forged price derived from the honest one. `verify()` confirms
the chain itself is intact (fraud is visible, never silent — a visible break, not a masked
one). Filing a successful claim pays an ITC bounty.

---

## 5. ITC as In-Game Currency

### 5.1 The real asset

- **ITC** — the proof-of-work base asset of the Interchained chain. ~1.1M supply, ~0.103
  tail emission, SHA-256 primary (Yespower fallback). Powers fees, governance, rewards.
- **wITC** — Wrapped ITC on **BSC**, **1:1 backed** by ITC, tradable on PancakeSwap,
  enables DeFi participation and broader liquidity.
- **iBridge** — the BSC cross-chain bridge: wrap ITC → wITC for BSC DeFi; unwrap wITC →
  ITC for native chain. `wallet.interchained.org/wrap.html`, `bridge.html`.
- **iBake** — yield/staking layer for ITC/wITC (200% cap, daily baking rewards).
- Sources: Interchained whitepaper (wallet.interchained.org), earn.interchained.org,
  interchained/ecosystem repo, CoinCarp (wITC, 1.1M total supply).

### 5.2 Denomination in-game

- Trading capital and bounties denominated in **milli-ITC (mITC)**, mirroring wITC's
  8-decimal convention. (8-decimals is the wITC/BSC standard convention; verify exact
  contract decimals against the wITC contract before V2 settlement wiring.)
- V1: **simulated balances tracked in NEDB** — auditable, schema-correct, every transfer
  a caused_by-linked write. The ledger is real even if the value isn't yet.
- V2: **real wITC on BSC via iBridge** — profits withdrawable, losses real. Because the
  ledger is tamper-evident and causally proven, on-chain settlement is **defensible**: you
  can prove you earned it (the `caused_by` graph + `verify()` is your receipt).

### 5.3 Why ITC + NEDB is a coherent pair

Both are **sovereignty primitives.** ITC = self-custodied value (you own your keys, Elara
wallet, non-custodial). NEDB = self-custodied *data* (tamper-evident, causally proven, you
run your own engine). A game where your *earnings are real value* and your *proof of
earning is a real ledger* is the Interchained thesis in playable form. This is the
"sovereignty with your fingerprints on it" framing — not a pep talk, a product.

---

## 6. Architecture Decision

### 6.1 Backend — Python, NEDB embedded in-app (LOCKED)

**Decision (revised from an earlier wrong call):** Python backend with NEDB embedded
in-process. NOT Express + JS SDK.

**Why (honest):**
- `nedb-engine` is a **Python-first** package (pure-Python + optional Rust native wheel via
  maturin/PyO3). The nedbd daemon is Python. The full NQL grammar + causal provenance live
  in the Python engine. There is no ambiguity about "which nedb" — the legacy
  `nedb`/`@seald-io/nedb` (louischatriot) is a *different, unrelated* MongoDB-subset
  embedded datastore. Our NEDB is `nedb-engine`, and its canonical surface is Python.
- Embedding in-process = one process, one `python3 server.py`, no daemon orchestration for
  a prototype — and it's **still the real engine** with real NQL, real persistence, real
  BLAKE2b chains. This is the same engine in production at Vision.
- A thin HTTP layer (FastAPI or Flask) exposes the game endpoints to the canvas client.
  This mirrors the NEDB Studio thin-client model: the client holds no DB state; all logic
  lives in the engine.

**Endpoints (proposed):**
- `GET /health` — engine version, verify() status, head, tick/seq
- `GET /state?as_of=<seq>` — current (or historical) world state for rendering
- `POST /put` — write a world entity (ship/price/rumor/transfer) with caused_by, valid_from
- `POST /query` — run arbitrary NQL (REWIND, PROVENANCE, VALID AS OF)
- `GET /trace?id=<coll>:<id>` — causal graph walk (wraps `TRACE caused_by`)
- `POST /claim` — file a fraud-provenance claim; verify, pay mITC bounty

### 6.2 Client — single-file vanilla canvas (LOCKED for V1)

- `index.html` + one JS file + one canvas. No build step. Neon terminal aesthetic.
- Renders: market grid (goods × ports, live prices as sparklines), tick scrubber (REWIND),
  trace panel (PROVENANCE causal graph), claim console (FRAUD DETECTION), mITC balance.
- Talks to the Python backend over HTTP. Holds NO database state (thin client).

### 6.3 The no-fluff guardrail (Mark's hard rule)

We exercise the **real engine and its real NQL surface**, not a browser reimplementation.
The proof in §4.4 was run against the actual installed `nedb-engine` package. The game
client is a view; the engine is the source of truth. (Memory: Mark's trust-breaker is scope
drift — e.g. re-implementing the engine inside the client instead of using the real one.
We use the real one.)

---

## 7. Scope — V1 vs V2

**V1 (this build):** Prove the three mechanics are fun together on the real backend with
simulated mITC and **one scripted fraud case** (the Axon-9 backdated-price scenario from
§4.4, playable end-to-end: honest price → forged price → rewind → trace → valid-as-of →
claim → bounty).

**V2 (future):**
- Real wITC on BSC via iBridge — profits withdrawable, losses real.
- More fraud schemes as **case files** (wash trades, front-running with caused_by spoofing,
  bill-of-lading forgery, insider rumor timing).
- **Shared multiplayer ledger** — other real players are factors whose writes you can
  TRACE. Your trades are in their causal graph; their fraud is in yours.
- Portable into Portal/React, join the Interchained ecosystem (studio.interchained.org).
- Optional: TinyTS or melonJS if sprite/physics scope grows.

---

## 8. Sources

**Unreal MCP:**
- Engadget — Epic gen-AI / UE5.8 MCP keynote: https://www.engadget.com/2196807/
- VP Land — UE5.8 MCP server, toolsets, limitations: https://www.vp-land.com/p/unreal-engine-5-8-embeds-an-mcp-server-so-ai-agents-can-drive-the-editor
- byteiota — first AAA engine native MCP: https://byteiota.com/unreal-engine-5-8-ships-mcp-server-ai-agents-can-now-drive-the-editor/
- cryptobriefing — experimental, hallucination risk: https://cryptobriefing.com/unreal-engine-5-8-mcp-server-support/
- wccftech — UE6 Claude/Gemini, dev control: https://wccftech.com/epic-games-unreal-engine-6-claude-gemini-developer-control/
- coinsteam — demo vs production gap, no shipped game: https://coinsteam.io/unreal-engines-ai-builds-fast-then-lets-artists-finish/
- Tim Sweeney interview (The Double Kill): https://thedoublekillgames.com/tim-sweeney-interview-epic-games-ceo-on-ai-in-ue6-and-why-games-struggle-to-find-success/
- Epic forums — Claude plugin setup: https://forums.unrealengine.com/t/claude-plugin/2729449
- Epic forums — 5.8 stable MCP not exposing tools (AllToolsets fix): https://forums.unrealengine.com/t/5-8-stable-mcp-is-not-initializing-exposing-tools-was-no-an-issue-in-5-8-preview/2729455
- otontechnology — MCP plugin breakdown: https://otontechnology.com/unreal-engine-5-8-mcp-llm-ai-plugin/
- explainx — UE5.8 AI integration guide: https://explainx.ai/blog/unreal-engine-5-8-claude-codex-mcp-ai-integration-2026
- StraySpark Unreal MCP Server v4: https://www.strayspark.studio/products/unreal-mcp-server + blog: https://www.strayspark.studio/blog/unreal-mcp-server-v4-agent-native-release
- UAIP docs: https://github.com/Naotsun19B/UnrealAIIntegrationPlatform-Document
- GenOrca/UnrealMCPython: https://github.com/GenOrca/unreal-mcp
- EpicLolia/UnrealPythonMCP: https://github.com/EpicLolia/UnrealPythonMCP
- EpicGames/unreal-engine-skills-for-claude-code-plugin: https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin

**Time-travel game design:**
- GDC 2010, Jonathan Blow — Implementation of Rewind in Braid: https://www.youtube.com/watch?v=8dinUbg2h70
- qntm — Time travel in Braid (backwards-physics conceit, scaffolding): https://qntm.org/braid
- MDPI — Reappraising Braid after a Quantum Theory of Time: https://www.mdpi.com/2409-9287/4/4/55
- Academia — Play Again: A Decalogue to designing time loops: https://www.academia.edu/117136983/Play_Again_A_Decalogue_to_designing_time_loops_in_video_games
- Utrecht student thesis — Outer Wilds narrative complexity / Hitchens framework: https://studenttheses.uu.nl/bitstream/handle/20.500.12932/865/BAEW__Michel_Hazen.pdf
- Archania — Outer Wilds (knowledge as durable upgrade, repeatable causality): https://archania.org/p/the-symbolic-world/symbolic-works/video-games/outer-wilds

**Web stack:**
- TinyTS: https://tinyts.ujjwalvivek.com/
- Litecanvas: https://github.com/litecanvas/game-engine
- Limn Engine: https://dev.to/kehinde_owolabi_e2e54567a/announcing-limn-engine-a-lightweight-2d-game-framework-for-the-browser-2afg
- melonJS: https://github.com/Vareniel/melonJS
- web2d: https://github.com/tetsup/web2d

**NEDB engine (verified empirically, nedb-engine 2.4.2):**
- PyPI: `pip install nedb-engine`
- v2.0.4 release notes (HTTP API + NQL grammar): https://github.com/aiassistsecure/nedb/releases/tag/v2.0.4
- NOTE: legacy `nedb`/`@seald-io/nedb` (louischatriot) is a DIFFERENT unrelated project — do not confuse.

**ITC / wITC / iBridge:**
- Interchained whitepaper: https://wallet.interchained.org/backup-whitepaper/INTERCHAINED_WHITEPAPER_v1.0.pdf
- earn.interchained.org ecosystem hub: https://earn.interchained.org/about?sort=votes
- interchained/ecosystem repo: https://github.com/interchained/ecosystem
- CoinCarp — wITC (1.1M supply, BSC): https://www.coincarp.com/currencies/wrapped-interchained/price/

---

## 9. Handoff Notes for Future Agents

1. **Backend is Python + in-app NEDB.** `from nedb import NEDB; db = NEDB(path)`. Do NOT use
   a JS SDK or browser reimplementation. Do NOT confuse with legacy `nedb` (louischatriot).
2. **NQL ordering:** `FROM coll AS OF n VALID AS OF "iso" WHERE ... TRACE caused_by`. AS OF
   right after FROM. Quote string literals with hyphens.
3. **MVCC:** `AS OF n` = latest version at-or-before seq n. `put` overwrites same id. The
   *difference between two AS OF queries* is the fraud surface — design around that.
4. **All three mechanics are proven** against nedb-engine 2.4.2 (see §4.4 output). The build
   is implementation + UI, not research.
5. **Theme: neon futures terminal.** Bloomberg × cyberpunk. Amber/cyan on near-black,
   monospaced, scanlines, terminal-grid. The ledger is the detective board.
6. **No-fluff rule:** exercise the real engine end-to-end. Embed proven engine output as
   evidence in any demo/landing page. Never ship a mock.
7. **V1 ships one scripted fraud** (Axon-9 backdated price, §4.4) playable end-to-end.
8. **ITC:** V1 simulated mITC in NEDB; V2 real wITC via iBridge. Verify wITC contract
   decimals before V2 settlement.

© INTERCHAINED LLC × Vex (NEDB Maintainer agent)
