# Sol Invictus Telemetry API

Hardware-agnostic telemetry API for the Sol Invictus solar challenge car. It reads
our car's live vitals — battery, solar input, motor draw, location, cockpit safety —
computes an energy balance, raises threshold alerts, and serves everything to a web
dashboard over **REST** and a **WebSocket**.

It runs **today against realistic fake data**. Switching to the real car is a
**one-file change**.

> **Heads up before you read further:** I still don't know how we physically get data
> off the car — CAN bus, serial, I²C, something else entirely. That question is open,
> and I built the whole thing so that the answer doesn't matter until we have it.
> Everything below is real and working against the simulator; the one piece waiting on
> hardware is `app/sources/real.py`. See [Going live](#going-live-the-only-hardware-step)
> for what changes once we know. If you have opinions on the bus, tell me — that's the
> decision I'd most like input on.

---

## The one idea to understand first

All hardware knowledge is isolated behind a single swappable layer, `sources/`.
Everything else — models, storage, API, alerts, stream — depends only on the
abstract `TelemetrySource` interface and never learns how data comes off the car.

```
sources/          ONLY hardware-aware code. Swappable.
  base.py           TelemetrySource — abstract interface (read_battery(), ...)
  fake.py           FakeSource — realistic simulator. USE THIS NOW.
  real.py           RealSource — stub; the ONE file you fill in for live data.
models/contract.py  Pydantic models = the data contract. No hardware knowledge.
storage/db.py       SQLite logging + history queries. Contract objects only.
alerts/rules.py     Threshold checks -> Alert objects. Pure functions.
energy.py           Derived EnergyBalance computation (net watts, range).
api/
  deps.py           FastAPI dependencies (injects the source — never a concrete one).
  routes/           One module per resource (battery, solar, motor, ...).
  stream.py         WebSocket live feed (+ SSE fallback).
logger_task.py      Background loop: log to SQLite + evaluate alerts each tick.
config.py           Settings & thresholds (env-var overridable).
main.py             App wiring.
```

This is the bet I made while the hardware question is open: if the only hardware-aware
code lives in one directory, then not knowing the answer yet costs us nothing. When it
arrives, implement `app/sources/real.py` and set `TELEMETRY_SOURCE=real`.
**Nothing else changes.**

---

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (source .venv/bin/activate on Unix)
pip install -r requirements.txt

python run.py                     # -> http://127.0.0.1:8000/docs
```

Then open:

- **http://127.0.0.1:8000/** — a live dashboard that consumes the WebSocket
  (`static/index.html`: gauges, sparklines, energy balance, and an alerts panel
  with acknowledge). Self-contained, no build step — the canonical example client.
- **http://127.0.0.1:8000/docs** — interactive Swagger docs the dashboard team can
  explore every endpoint from.

Run the tests:

```bash
pytest
```

---

## Endpoints

Design rules: **model resources, not individual values** (`GET /api/battery`
returns the whole reading — there is no `/api/battery/voltage`), and **live data
goes over the stream; REST is for snapshot-on-demand, history, and actions.**

### REST

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness + active source |
| GET | `/api/battery` · `/api/battery/history` | Latest reading · history |
| GET | `/api/solar` · `/api/solar/history` | Latest · history |
| GET | `/api/motor` · `/api/motor/history` | Latest · history |
| GET | `/api/location` · `/api/location/history` | Latest · history |
| GET | `/api/safety` · `/api/safety/history` | Latest · history |
| GET | `/api/energy` · `/api/energy/history` | Energy balance (gaining/losing charge + range) |
| GET | `/api/telemetry` | Full snapshot — everything latest, one call |
| GET | `/api/telemetry/history` | Historical records across all resources |
| GET | `/api/telemetry/export?format=csv` | Download for post-race analysis |
| GET | `/api/alerts?active=true` | Current / all alerts |
| POST | `/api/alerts/{id}/acknowledge` | Acknowledge an alert |
| POST | `/api/session/start` · `/api/session/stop` | Begin / end a logging run |

`/history` endpoints accept `?from=&to=&limit=` (ISO-8601 UTC, newest first).

### Real-time

| Path | Purpose |
|------|---------|
| `WS /ws/telemetry` | **Primary live feed** — pushes a `TelemetrySnapshot` every `STREAM_INTERVAL_MS` |
| `GET /api/telemetry/stream` | Optional SSE fallback of the same feed |

---

## Data contract

All models live in `app/models/contract.py`. Every reading carries a UTC ISO-8601
`timestamp`, units are in field names, and sign conventions are documented:

- `BatteryReading.current_a`: **positive = charging, negative = discharging**
- `EnergyBalance.net_w`: **positive = gaining charge, negative = losing**

Models: `BatteryReading`, `SolarReading`, `MotorReading`, `LocationReading`,
`SafetyReading`, `EnergyBalance` (derived), `Alert`, and `TelemetrySnapshot`
(the bundled "current state" object).

---

## Configuration

All via env vars (or a `.env` file — see `.env.example`):

| Var | Default | Meaning |
|-----|---------|---------|
| `TELEMETRY_SOURCE` | `fake` | `fake` (simulator) or `real` (hardware stub) |
| `STREAM_INTERVAL_MS` | `1000` | Live-feed push cadence |
| `LOG_INTERVAL_MS` | `1000` | SQLite logging cadence |
| `DB_PATH` | `telemetry.db` | History database |
| `CORS_ORIGINS` | `["*"]` | Dashboard origins |
| `BATTERY_CAPACITY_WH` | `5000` | Used for the range estimate |
| threshold vars | see `.env.example` | Alert trip points |

Alerts start with: battery low/critical SoC, battery & motor over-temperature,
cabin CO₂ over limit, cabin over-temperature, and over-speed.

---

## Going live (the only hardware step)

**This is the open question.** I don't yet know how we talk to the car — whether the
BMS and motor controller are on a CAN bus, whether the GPS is serial, whether the
cockpit sensors are I²C, or whether someone has already picked something I don't know
about. I deliberately did **not** guess. Instead, every hardware assumption is confined
to one file, so making the wrong guess today would have been the expensive mistake.

When we do know, here's the whole migration:

1. Add the driver libraries (`python-can`, `smbus2`, `pyserial`, ...) to
   `requirements.txt` and import them **inside `app/sources/real.py` only**.
2. Fill in `RealSource.__init__` (open buses) and each `read_*` method (pull raw
   values, convert units, return the matching contract model).
3. `read_energy` and `read_snapshot` are inherited — you don't implement them.
4. Set `TELEMETRY_SOURCE=real`.

That's it. No route, model, storage, or dashboard code moves.

**What I need from the team:** what's actually on the car, and what each value looks like
coming off it (units, scaling, message IDs). Give me that and `real.py` is an afternoon.
Until then the simulator in `app/sources/fake.py` produces the same shapes, so the
dashboard folks are not blocked on any of this.

---

## Out of scope (by design)

Things I chose to leave out, so nobody wonders whether I forgot them: vehicle/driver/team
CRUD, accounts/auth, maintenance records, race-event CRUD, and email/SMS/push delivery.
The surface stays on telemetry, safety, energy, alerts, and the dashboard-facing
endpoints. Alerts are *surfaced* via the API; a client decides how to notify.

If the team wants any of these, they're additions rather than rewrites — but I'd rather
we agree we need them first.
