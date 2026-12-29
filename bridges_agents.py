"""
bridges_agents.py: Bridges to Freedom, one nine-agent team per strategy.

PAPER ONLY. There is no exchange login, no API key and no order code in this file.
The agents are fixed rules, not chatbots. Standard library only, so it runs in Pydroid 3.

    python3 bridges_agents.py                 catch up to now, print the board, exit
    python3 bridges_agents.py --watch         keep running (Ctrl+C to end)
    python3 bridges_agents.py --stop          kill switch: no new paper trades
    python3 bridges_agents.py --resume        release the kill switch
    python3 bridges_agents.py --reinstate KEY put a benched strategy back to work
    python3 bridges_agents.py --verify        check that the decision log was not altered

It works through every closed 5-minute candle in order. If it was off for a day, the next run
replays the missed candles one at a time, and no rule can see a candle that had not closed yet.
"""
import argparse
import hashlib
import json
import math
import os
import statistics
import time
import urllib.parse
import urllib.request
from bisect import bisect_right
from datetime import datetime, timedelta, timezone

MIN = 60_000                                   # all times are UTC milliseconds
STEP = 5 * MIN
FRAMES = {"5m": (5 * MIN, 300), "15m": (15 * MIN, 300), "1h": (60 * MIN, 760), "4h": (240 * MIN, 300)}

START_CASH = 1000.0
COST_PER_SIDE = 0.0005                         # 0.10% round trip
RISK_PER_TRADE = 0.01                          # lose at most about 1% of a team's money at the stop
MIN_REWARD_RISK = 1.5
DAILY_LOSS_LIMIT = 0.02                        # of all teams' money together, per UTC day
BENCH_DRAWDOWN = 0.10                          # a team this far below its best is benched

ROLES = [  # the nine frequencies of sovereign_terminal.py, in the order they act on each candle
    ("ingest", 72.0, "Coder-3", "Building Bridges Ministries", "brings in the new candle"),
    ("inspect", 73.3, "Coder-3", "Building Bridges Contracting", "checks the candle is real and complete"),
    ("measure", 74.6, "Coder-3", "Sovereign Core", "works out this strategy's numbers"),
    ("release", 112.0, "Trader-6", "Bridges to Freedom", "closes paper trades (stop, target, exit rule)"),
    ("review", 110.0, "Trader-6", "Sovereign Mind", "keeps score and benches a losing team"),
    ("propose", 108.0, "Trader-6", "Sovereign Specialty", "proposes a paper trade"),
    ("guard", 162.0, "Overseer-9", "Bridges to Health", "approves or vetoes, and sets the size"),
    ("record", 165.0, "Overseer-9", "Sovereign Generation", "writes the decision down"),
    ("seal", 168.0, "Overseer-9", "Sovereign Covenant", "seals the record so changes show"),
]
ROLE_KEYS = [r[0] for r in ROLES]


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc)


def new_york(ms):
    """New York clock time without a time-zone database (phones often lack one). US rule since 2007."""
    t = utc(ms)
    march, november = datetime(t.year, 3, 8, 7, tzinfo=timezone.utc), datetime(t.year, 11, 1, 6, tzinfo=timezone.utc)
    start = march + timedelta(days=(6 - march.weekday()) % 7)
    end = november + timedelta(days=(6 - november.weekday()) % 7)
    return t - timedelta(hours=4 if start <= t < end else 5)


# ───────────── prices ─────────────
# A candle is (close_time, open, high, low, close, volume); close_time is when it became known.

class BinanceUS:
    """Public closed candles from Binance.US. No key. Raises on failure: never invents a price."""
    url = "https://api.binance.us/api/v3/"

    def _get(self, path, **params):
        q = f"{self.url}{path}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
            return json.loads(r.read().decode())

    def now(self):
        return int(self._get("time")["serverTime"])

    def candles(self, symbol, frame, start, end):
        size, out = FRAMES[frame][0], []
        while start < end:
            rows = self._get("klines", symbol=symbol, interval=frame, startTime=start, endTime=end - 1, limit=1000)
            out += [(int(k[0]) + size, *map(float, k[1:6])) for k in rows]
            if len(rows) < 1000:
                break
            start = int(rows[-1][0]) + size
        return [c for c in out if c[0] <= end]


class Market:
    """Candles for every timeframe. `at(frame, t)` only returns candles that had closed by time t."""

    def __init__(self, frames):
        self.frames = frames
        self.closes = {f: [c[0] for c in cs] for f, cs in frames.items()}
        self._memo = {}

    def at(self, frame, t):
        i = bisect_right(self.closes[frame], t)
        return self.frames[frame][max(0, i - FRAMES[frame][1]):i]

    def memo(self, name, frame, t, fn):
        """Work out a number once per closed candle of that timeframe."""
        i = bisect_right(self.closes[frame], t)
        hit = self._memo.get((name, frame))
        if not hit or hit[0] != i:
            hit = self._memo[(name, frame)] = (i, fn(self.at(frame, t)))
        return hit[1]

    def just_closed(self, frame, t):
        i = bisect_right(self.closes[frame], t)
        return i > 0 and self.closes[frame][i - 1] == t


def load_market(source, symbol, since, end):
    return Market({f: source.candles(symbol, f, (since - size * back) // size * size, end)
                   for f, (size, back) in FRAMES.items()})


# ───────────── the strategies ─────────────

class NotReady(Exception):
    """Not enough history yet to work out a number."""


def need(cs, n):
    if len(cs) < n:
        raise NotReady(f"needs {n} candles, has {len(cs)}")
    return cs


def ema(values, n):
    e, a, out = values[0], 2 / (n + 1), []
    for v in values:
        e += a * (v - e)
        out.append(e)
    return out


def rsi(closes, n=14):
    """Same formula as TraderAgent.calculate_rsi in sovereign_terminal.py."""
    d = [b - a for a, b in zip(closes[-n - 1:], closes[-n:])]
    up, down = sum(x for x in d if x > 0), -sum(x for x in d if x < 0)
    return (50.0 if up == 0 else 100.0) if down == 0 else 100 - 100 / (1 + up / down)


def trend(mk, frame, t):
    """9/27 EMA: is the frame bearish, and did it cross down on the candle that closed right now?"""
    def calc(cs):
        c = [x[4] for x in need(cs, 100)]
        a, b = ema(c, 9), ema(c, 27)
        return a[-1] < b[-1], a[-1] < b[-1] and a[-2] >= b[-2]
    bear, cross = mk.memo("trend", frame, t, calc)
    return bear, cross and mk.just_closed(frame, t)


class Strategy:
    key = title = rule = ""
    stop = target = None                       # fractions of the entry price

    def measure(self, mk, t): raise NotImplementedError
    def propose(self, m): return None, "no setup"       # ("long" | "short" | None, reason)
    def leave(self, m, side): return None               # reason to close early, or None


class RsiReversal(Strategy):
    key, title = "rsi", "RSI reversal (your terminal)"
    rule = "5m RSI(14) under 30 buys, over 70 shorts"
    stop, target = 0.02, 0.04

    def measure(self, mk, t):
        return {"rsi": round(rsi([c[4] for c in need(mk.at("5m", t), 15)]), 2)}

    def propose(self, m):
        return ("long" if m["rsi"] < 30 else "short" if m["rsi"] > 70 else None), f"RSI {m['rsi']:.0f}"


class TideDivergence(Strategy):
    key, title = "divergence", "Tide divergence heatmap"
    rule = "15m price beyond the session's distance from its 20 EMA, heat 0.35 or more, follows the move"
    stop, target = 0.015, 0.025
    sessions = ((4, 8, "TOKYO", .015), (8, 13, "LONDON", .025), (13, 19, "NY", .020))

    def measure(self, mk, t):
        def calc(cs):
            c, v = [x[4] for x in need(cs, 60)], [x[5] for x in cs[-20:]]
            anchor = ema(c, 20)[-1]
            hour = utc(cs[-1][0] - 15 * MIN).hour            # the original used the candle's open time
            name, limit = next(((n, x) for a, b, n, x in self.sessions if a <= hour < b), ("DRIFT", .010))
            div, sd = c[-1] / anchor - 1, statistics.stdev(v)
            z = max(-3, min(3, (v[-1] - statistics.mean(v)) / sd)) if sd else 0
            heat = (.5 * min(abs(div) / limit, 2) / 2 + .3 * max(0, min(1, (z + 2) / 4))
                    + .2 * min(1, abs(c[-1] / c[-2] - 1) * 20))
            side = ("long" if div > 0 else "short") if abs(div) > limit and heat >= .35 else None
            return {"session": name, "divergence_pct": round(div * 100, 3), "limit_pct": limit * 100,
                    "heat": round(heat, 3), "side": side}
        return {**mk.memo("div", "15m", t, calc), "fresh": mk.just_closed("15m", t)}

    def propose(self, m):
        why = f"{m['session']}: {m['divergence_pct']:+.2f}% from anchor, needs {m['limit_pct']:.1f}%"
        return (m["side"] if m["fresh"] else None), why

    def leave(self, m, side):
        return "signal ended" if m["fresh"] and m["side"] != side else None


class LionTrend(Strategy):
    key, title = "lion", "Lion Swarm 4-hour short"
    rule = "4h 9 EMA crosses under 27 EMA; leaves when the 4h turns up (exit added: the original had none)"
    stop = 0.025

    def measure(self, mk, t):
        bear, cross = trend(mk, "4h", t)
        return {"bear_4h": bear, "cross_4h": cross}

    def propose(self, m):
        return ("short" if m["cross_4h"] else None), "4h just crossed down" if m["cross_4h"] else "no new 4h cross"

    def leave(self, m, side):
        return None if m["bear_4h"] else "4h turned up"


class LionHeatmap(Strategy):
    key, title = "gatekeeper", "Lion Swarm heatmap gatekeeper"
    rule = "4h and 1h both down, then a 15m or 5m cross down; leaves when the 4h turns up (exit added)"
    stop = 0.02

    def measure(self, mk, t):
        (h4, _), (h1, _), (_, m15), (_, m5) = (trend(mk, f, t) for f in ("4h", "1h", "15m", "5m"))
        return {"bear_4h": h4, "bear_1h": h1, "cross": m15 or m5}

    def propose(self, m):
        if not (m["bear_4h"] and m["bear_1h"]):
            return None, "gate closed: 4h and 1h are not both down"
        return ("short", "gate open, fast cross down") if m["cross"] else (None, "gate open, waiting for a cross")

    def leave(self, m, side):
        return None if m["bear_4h"] else "4h turned up"


class Cascade(Strategy):
    key, title = "cascade", "Liquidation cascade"
    rule = "4h close falls through 2% under the last swing low; leaves at 10% under (2% stop added: the original had none)"
    stop = 0.02

    def measure(self, mk, t):
        def calc(cs):
            lows = [x[3] for x in need(cs, 60)]
            def pivot(end):                                  # a low is a swing low only 10 candles later
                return next((lows[i] for i in range(end - 11, 9, -1) if lows[i] == min(lows[i - 10:i + 11])), None)
            now, before = pivot(len(lows)), pivot(len(lows) - 1)
            if now is None or before is None:
                raise NotReady("no swing low found")
            c1, c0 = cs[-1][4], cs[-2][4]
            return {"swing_low": now, "break": c1 < now * .98 and c0 >= before * .98,
                    "exhausted": c1 < now * .90 and c0 >= before * .90}
        m, fresh = mk.memo("pivot", "4h", t, calc), mk.just_closed("4h", t)
        return {**m, "break": m["break"] and fresh, "exhausted": m["exhausted"] and fresh}

    def propose(self, m):
        return ("short" if m["break"] else None), f"trigger is a 4h close under {m['swing_low'] * .98:,.0f}"

    def leave(self, m, side):
        return "reached the 10% zone" if m["exhausted"] else None


class TideWatch(Strategy):
    """Your proven part: WHEN, not which way. It never trades; it scores its own call every weekday."""
    key, title = "tide", "Tide timing (10-11 AM New York)"
    rule = "calls every weekday 10-11 AM New York hour bigger than the 30-day median hour; never trades"

    def measure(self, mk, t):
        ny, out = new_york(t), {"tide_in": False}
        opened = new_york(t - 1)
        out["tide_in"] = ny.weekday() < 5 and ny.hour == 10
        if opened.weekday() < 5 and opened.hour == 10 and ny.hour == 11 and ny.minute == 0:
            hours = need(mk.at("1h", t), 721)
            if hours[-1][0] != t:
                raise NotReady("the 10-11 hour candle is missing")
            rng = [(h[2] - h[3]) / h[4] for h in hours[-721:]]
            out["call"] = {"right": rng[-1] > statistics.median(rng[:-1]), "range_pct": round(rng[-1] * 100, 3)}
        return out

    def propose(self, m):
        return None, "TIDE IS IN: expect bigger moves, side unknown" if m["tide_in"] else "tide is out"


STRATEGIES = [s() for s in (TideWatch, RsiReversal, TideDivergence, LionTrend, LionHeatmap, Cascade)]


# ───────────── the record ─────────────

class Vault:
    """State file plus monthly append-only logs in which every line is chained to the one before it."""

    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.state_path, self.stop_path = os.path.join(folder, "state.json"), os.path.join(folder, "STOP")

    def killed(self):
        return os.path.exists(self.stop_path)

    def logs(self):
        return sorted(n for n in os.listdir(self.folder) if n.startswith("decisions-") and n.endswith(".jsonl"))

    def load(self):
        if not os.path.exists(self.state_path):
            if self.logs():
                raise SystemExit("The log exists but state.json is missing. Move the folder aside to start a new record.")
            return None
        with open(self.state_path) as fh:
            state = json.load(fh)
        for name in sorted(set(self.logs()) | set(state["logs"])):
            path, known = os.path.join(self.folder, name), state["logs"].get(name, 0)
            size = os.path.getsize(path) if os.path.exists(path) else 0
            if size < known:
                raise SystemExit(f"{name} is shorter than it should be: decisions are missing.")
            if size > known:                                 # the last run was cut off before it saved
                with open(path, "r+b") as fh:
                    fh.truncate(known)
        return state

    def save(self, state, lines):
        months = {}
        for month, line in lines:
            months.setdefault(f"decisions-{month}.jsonl", []).append(line + "\n")
        for name, text in months.items():
            with open(os.path.join(self.folder, name), "ab") as fh:
                fh.write("".join(text).encode())
                fh.flush()
                os.fsync(fh.fileno())
                state["logs"][name] = fh.tell()
        tmp = self.state_path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(state, fh, indent=1)
        os.replace(tmp, self.state_path)

    def verify(self):
        state, prev, n = self.load(), "", 0
        if state is None:
            return True, 0
        for name in self.logs():
            with open(os.path.join(self.folder, name)) as fh:
                for line in fh:
                    row = json.loads(line)
                    sealed = row.pop("seal")
                    if seal(prev, row) != sealed:
                        return False, n + 1
                    prev, n = sealed, n + 1
        return prev == state["seal"], n


def seal(prev, row):
    return hashlib.sha256((prev + json.dumps(row, sort_keys=True)).encode()).hexdigest()


# ───────────── the teams ─────────────

def new_team():
    return {"cash": START_CASH, "best": START_CASH, "position": None, "trades": 0, "wins": 0, "vetoes": 0,
            "benched": None, "calls": 0, "calls_right": 0,
            "agents": {k: {"runs": 0, "last": None, "ok": False, "said": "not run yet"} for k in ROLE_KEYS}}


def value(team, price):
    p = team["position"]
    return team["cash"] + ((price - p["entry"]) * p["qty"] * p["sign"] if p else 0)


class Bridges:
    def __init__(self, vault, symbol="BTCUSDT", start=None):
        self.vault, self.lines = vault, []
        self.state = vault.load()
        if self.state is None:
            t = start // STEP * STEP
            self.state = {"symbol": symbol, "started": t, "last": t, "price": None, "seal": "", "logs": {},
                          "day": None, "day_open": None, "day_stopped": False,
                          "teams": {s.key: new_team() for s in STRATEGIES}}
        elif self.state["symbol"] != symbol:
            raise SystemExit(f"This record is for {self.state['symbol']}. Use another --folder for {symbol}.")

    def total(self, price):
        return sum(value(x, price) for x in self.state["teams"].values())

    def run(self, mk, end):
        """Work through every 5-minute mark up to `end`, including marks whose candle is missing."""
        have = {c[0]: c for c in mk.frames["5m"]}
        steps = 0
        for t in range(self.state["last"] + STEP, end + 1, STEP):
            self.step(mk, t, have.get(t))
            steps += 1
        if steps:
            self.vault.save(self.state, self.lines)
            self.lines = []
        return steps

    def step(self, mk, t, candle):
        st, killed = self.state, self.vault.killed()
        if candle:
            day = utc(t - 1).strftime("%Y-%m-%d")
            if day != st["day"]:
                st.update(day=day, day_open=self.total(st["price"] or candle[1]), day_stopped=False)
        row = {"t": utc(t).strftime("%Y-%m-%d %H:%M"), "price": candle and candle[4], "teams": {}}
        for s in STRATEGIES:
            row["teams"][s.key] = self.work(s, st["teams"][s.key], mk, t, candle, killed)
        if candle:
            st["price"] = candle[4]
            if self.total(candle[4]) <= st["day_open"] * (1 - DAILY_LOSS_LIMIT):
                st["day_stopped"] = True
        st["last"] = t
        # 165 Hz writes one line for all teams; 168 Hz chains it to the line before.
        sealed = seal(st["seal"], row)
        self.lines.append((row["t"][:7], json.dumps({**row, "seal": sealed}, sort_keys=True)))
        st["seal"] = sealed
        for team in st["teams"].values():
            self.did(team, "record", t, True, "decision written")
            self.did(team, "seal", t, True, f"sealed {sealed[:8]}")

    @staticmethod
    def did(team, role, t, ok, said):
        a = team["agents"][role]
        a["runs"] += 1
        a.update(last=t, ok=ok, said=said)

    def work(self, s, team, mk, t, c, killed):
        """One team, one candle. Returns what goes in the log."""
        did = lambda role, ok, said: self.did(team, role, t, ok, said)
        # 72 Hz
        if c is None:
            did("ingest", False, "no candle from the exchange")
            return {"do": "nothing", "why": "missing candle"}
        did("ingest", True, f"price {c[4]:,.2f}")
        # 73.3 Hz
        _, o, h, l, close, vol = c
        if not (all(map(math.isfinite, c)) and 0 < l <= min(o, close) and max(o, close) <= h and vol >= 0):
            did("inspect", False, "candle rejected: its numbers do not fit together")
            return {"do": "nothing", "why": "bad candle"}
        did("inspect", True, "candle is good")
        # 74.6 Hz
        try:
            m = s.measure(mk, t)
            did("measure", True, ", ".join(f"{k} {v}" for k, v in m.items() if k != "call"))
        except NotReady as e:
            m = None
            did("measure", False, str(e))
        # 112 Hz: the stop always works, even without measurements, a kill switch or a bench
        log = self.release(s, team, t, c, m, did)
        # 110 Hz
        if m and "call" in m:
            team["calls"] += 1
            team["calls_right"] += m["call"]["right"]
            log["call"] = m["call"]
        worth = value(team, close)
        team["best"] = max(team["best"], worth)
        drop = 1 - worth / team["best"]
        if drop >= BENCH_DRAWDOWN and not team["benched"]:
            team["benched"] = f"{utc(t):%Y-%m-%d}: down {drop:.0%} from its best"
            log["benched"] = team["benched"]
        did("review", True, team["benched"] and "BENCHED " + team["benched"] or
            f"${worth:,.2f}, {team['wins']} of {team['trades']} won")
        # 108 Hz
        if m is None:
            did("propose", False, "waiting for measurements")
            return {"do": "nothing", "why": "not ready", **log}
        side, why = s.propose(m)
        did("propose", True, f"{side} because {why}" if side else why)
        # 162 Hz
        if not side:
            did("guard", True, "nothing to approve")
            return {"do": "hold", "why": why, **log}
        if team["position"]:
            did("guard", True, "already in a trade")
            return {"do": "hold", "why": "already in a trade", **log}
        no = self.veto(s, team, killed)
        if no:
            team["vetoes"] += 1
            did("guard", True, "VETO: " + no)
            return {"do": "veto", "side": side, "why": no, **log}
        sign = 1 if side == "long" else -1
        # Never more than the team's own money: no borrowing.
        qty = min(worth * RISK_PER_TRADE / (close * s.stop), worth / close)
        team["cash"] -= qty * close * COST_PER_SIDE
        team["position"] = {"side": side, "sign": sign, "entry": close, "qty": qty, "since": t,
                            "stop": close * (1 - sign * s.stop),
                            "target": close * (1 + sign * s.target) if s.target else None,
                            "paid": qty * close * COST_PER_SIDE}
        did("guard", True, f"approved {side}, ${qty * close:,.0f}")
        return {"do": "open", "side": side, "why": why, "usd": round(qty * close, 2),
                "stop": round(team["position"]["stop"], 2), **log}

    def veto(self, s, team, killed):
        if killed:
            return "kill switch is on"
        if team["benched"]:
            return "team is benched"
        if self.state["day_stopped"]:
            return "daily loss limit reached"
        if not s.stop:
            return "no stop loss"
        if s.target and s.target / s.stop < MIN_REWARD_RISK:
            return f"reward is under {MIN_REWARD_RISK} times the risk"
        return None

    def release(self, s, team, t, c, m, did):
        p = team["position"]
        if not p:
            did("release", True, "no open trade")
            return {}
        _, o, h, l, close, _ = c
        g = p["sign"]
        worst, best = (l, h) if g > 0 else (h, l)
        why = out = None
        if (worst - p["stop"]) * g <= 0:                     # if stop and target both hit, assume the stop
            why, out = "stop", min(o * g, p["stop"] * g) * g  # a jump past the stop fills at the worse price
        elif p["target"] and (best - p["target"]) * g >= 0:
            why, out = "target", p["target"]
        elif m is not None:
            why = s.leave(m, p["side"])
            out = close
        if not why:
            did("release", True, f"holding {p['side']} from {p['entry']:,.0f}")
            return {}
        fee = p["qty"] * out * COST_PER_SIDE
        gain = (out - p["entry"]) * p["qty"] * g - fee
        team["cash"] += gain
        net = gain - p["paid"]
        team["trades"] += 1
        team["wins"] += net > 0
        team["position"] = None
        did("release", True, f"closed {p['side']} ({why}) {net:+.2f}")
        return {"closed": {"side": p["side"], "why": why, "entry": p["entry"], "exit": round(out, 2), "net": round(net, 2)}}

    # ───────── the board ─────────

    def board(self, now, detail=False):
        st = self.state
        price, stale = st["price"], (now - st["last"]) / MIN > 15
        out = ["BRIDGES TO FREEDOM: AGENT BOARD (PAPER MONEY ONLY)",
               f"{st['symbol']} {price:,.2f}" if price else f"{st['symbol']} (no candle yet)",
               f"Last worked: {utc(st['last']):%Y-%m-%d %H:%M} UTC" + ("  (STALE: agents are not running)" if stale else ""),
               f"Record began: {utc(st['started']):%Y-%m-%d %H:%M} UTC"]
        if self.vault.killed():
            out.append("KILL SWITCH IS ON: no new trades")
        if st["day_stopped"]:
            out.append("DAILY LOSS LIMIT REACHED: no new trades until tomorrow (UTC)")
        working = 0
        for s in STRATEGIES:
            team = st["teams"][s.key]
            up = [k for k in ROLE_KEYS if not stale and team["agents"][k]["ok"] and team["agents"][k]["last"] == st["last"]]
            working += len(up)
            p = team["position"]
            out += ["", f"{s.title}  [{s.key}]", f"  agents working: {len(up)} of 9"]
            if s.key == "tide":
                out.append(f"  timing calls right: {team['calls_right']} of {team['calls']}")
            else:
                out.append(f"  ${value(team, price or 0):,.2f}   won {team['wins']} of {team['trades']} trades   vetoes {team['vetoes']}")
                out.append(f"  open: {p['side']} from {p['entry']:,.2f}, stop {p['stop']:,.2f}" if p else "  open: none")
            out.append(f"  now: {team['agents']['propose']['said']}")
            for key, hz, agent, card, job in ROLES:
                a = team["agents"][key]
                if detail or key not in up:
                    out.append(f"    {'ok ' if key in up else 'OFF'} {hz:5.1f} Hz {agent:10s} {job}: {a['said']}")
        out.insert(4, f"Agents working: {working} of {9 * len(STRATEGIES)}")
        return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bridges to Freedom agents (paper only)")
    ap.add_argument("--folder", default="bridges_record", help="where the record is kept")
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--watch", action="store_true", help="keep running")
    ap.add_argument("--detail", action="store_true", help="show every agent")
    ap.add_argument("--stop", action="store_true", help="kill switch on")
    ap.add_argument("--resume", action="store_true", help="kill switch off")
    ap.add_argument("--reinstate", metavar="KEY", help="put a benched strategy back to work")
    ap.add_argument("--verify", action="store_true", help="check the decision log")
    a = ap.parse_args(argv)
    vault = Vault(a.folder)
    if a.stop:
        open(vault.stop_path, "w").close()
        return print("Kill switch ON. No new paper trades. Open trades still obey their stops.")
    if a.resume:
        if vault.killed():
            os.remove(vault.stop_path)
        return print("Kill switch OFF.")
    if a.verify:
        ok, n = vault.verify()
        print(f"Record intact: {n} decisions." if ok else f"RECORD ALTERED at line {n}.")
        return 0 if ok else 1
    source = BinanceUS()
    if a.reinstate:
        b = Bridges(vault, a.symbol, int(time.time() * 1000))
        if a.reinstate not in b.state["teams"]:
            raise SystemExit("Unknown strategy. Choose from: " + ", ".join(b.state["teams"]))
        team = b.state["teams"][a.reinstate]
        team.update(benched=None, best=value(team, b.state["price"] or 0))
        vault.save(b.state, [])
        return print(f"{a.reinstate} reinstated.")
    while True:
        try:
            now = source.now()
            b = Bridges(vault, a.symbol, now - STEP)
            end = (now - 3000) // STEP * STEP                # give the exchange 3 seconds to post the candle
            b.run(load_market(source, a.symbol, b.state["last"], end), end)
            print(b.board(now, a.detail))
        except (OSError, ValueError) as e:                   # network trouble: say so and change nothing
            print(f"No prices ({e}). Nothing was traded or recorded.")
            if not a.watch:
                return 1
        if not a.watch:
            return 0
        try:
            time.sleep(STEP / 1000 - time.time() % (STEP / 1000) + 5)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
