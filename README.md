# The Good Stuff

## swarm_base — agent / swarm / legion base (Python stdlib only)

- `swarm_base/charter.py` — 528 ground state, 3-6-9 vortex, Circle of Fifths, 102–119 spectrum (primaries 108/110/112), roles, A1
- `swarm_base/scaling.py` — vortex cycles and weights, ring sizes, fifths walk, three-length scaling
- `swarm_base/spectrum.py` — channel to weight map (N Hz -> N/100), with a range check
- `swarm_base/agents.py` — AgentSpec / Swarm / Legion; members -> overseer -> A1 -> command center
- `swarm_base/consensus.py` — refract (3/6/9 fan-out), reflect (critique deltas), vote (deterministic tiebreak)
- `swarm_base/missions.py` — trade-plan builder: alignment and score gates, R:R gate, capped risk, or STAND_DOWN

- `swarm_base/sandbox.py` — runs candidate code against a test file in a separate process with a time limit (crash/hang isolation, not a security sandbox)
- `swarm_base/coder_loop.py` — the coder swarm: split the task into 3/6/9 angles, each coder writes code, tests score it, failing coders get a repair pass with the failures, best score wins
- `swarm_base/backends/claude.py` — Claude backend (`pip install anthropic`, set `ANTHROPIC_API_KEY`). Any other model plugs in as a `generate(prompt) -> str` function

Run the coder swarm on a task (billed API calls):

    python3 -m swarm_base.run_coders task.txt test_solution.py --angles 3 --out solution.py

Run the tests (no installs needed, works in Termux on Android):

    python3 -m unittest discover -s swarm_base/tests -t .

## wealthframe — contradiction matrix (paper mode)

- `wealthframe/contradiction.py` — Delta-T vs Echo-S (RSI 70/30 + MACD) routing with macro-anchor veto (needs `numpy`, `pydantic`)
- `wealthframe/tests/test_contradiction.py` — every route x macro agree/veto, input guards, macro score edges; 2 open design questions marked expectedFailure

    python3 -m unittest discover -s wealthframe/tests -t .

## lionswarm_pipeline.py — live BTC pipeline (paper / research)

Fetches 5m candles from Binance.US (standard library only, works in Pydroid 3), computes the A1 matrix and Acoustic Wave Core scalar, and saves a CSV (Colab: Drive/Kryptonite, Pydroid 3: Documents/Kryptonite, desktop: Desktop/Lionswarm_Data).

    python3 lionswarm_pipeline.py
    python3 -m unittest discover -s tests -t .

## Lionswarm dual engine

- `legion_config.py` — static constants (baseline, QA scale, 528 / 111 Hz, 9/27, UTC 7–21 gate, vault path)
- `data_engine.py` — Kraken/Bitstamp OHLCVT zip resolver (exact file-name match, timeframe fallback, records which ticker it used) and BTC/ETH/XRP hourly metric matrix
- `kryptonite_65d.py` — 65-dimension punch-card engine
- `rust_core/` — Rust 65D execution core (`cargo run`, `cargo test`); runs on simulated returns
- `pine/` — TradingView strategies: MTF heatmap, liquidation mapper

    pip install -r requirements.txt
    python3 -m pytest -q tests
    (cd rust_core && cargo test)

## sovereign_terminal.py — Bridges to Freedom terminal (paper)

9-frequency radial loop (72 → 168 Hz, 1.5 ratio), Coder-3 / Trader-6 / Overseer-9, 2 Hz heartbeat, sealed log.

    python3 sovereign_terminal.py --cycles 1
    python3 sovereign_terminal.py          # until Ctrl+C

### Terminal live mode (paper)
`python3 sovereign_terminal.py --live --every 60 --log paper_trades.jsonl`
- 108 Hz: RSI(14) on live Binance.US candles. Below 30 opens a paper long, above 70 a paper short. One position per asset.
- 112 Hz: closes at the stop loss (`--stop 0.02`) or take profit (`--target 0.04`) and tracks paper P&L.
- If the price fetch fails, it holds. Nothing is sent to any exchange.

## bridges_agents.py: a nine-agent team for every strategy (paper only)
Six strategies x nine roles = 54 rule-based agents on live Binance.US BTC candles. Standard library only, so it
runs in Pydroid 3. No exchange login, no keys, no order code. The nine roles are the nine frequencies of the terminal.

    python3 bridges_agents.py              # catch up to now, print the board, exit
    python3 bridges_agents.py --watch      # keep running
    python3 bridges_agents.py --stop       # kill switch (--resume to release)
    python3 bridges_agents.py --verify     # check that the decision log was not altered

Each trading team starts with $1,000 of paper money, risks about 1% per trade, never borrows and pays 0.10% per round trip.
New trades stop when all teams together lose 2% in a UTC day, and a team 10% below its best is benched. An agent is
counted as working only if it did its job on the latest candle. Missed candles are replayed in order on the next run.

**Hourly on GitHub:** `.github/workflows/bridges-agents.yml` runs the agents every hour and saves the paper record,
which anyone can see, on the [`agent-record` branch](../../blob/agent-record/BOARD.md). To stop or resume new trades from
a phone: Actions, "Bridges to Freedom agents", Run workflow, then pick `stop` or `resume`.

Replay on Bitstamp prices, each year started fresh with $1,000 and the bench rule off (2026 ends Dec 28):

| Strategy | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| Tide timing, calls right | 236 of 260 | 255 of 262 | 251 of 261 | 248 of 257 |
| RSI reversal | $952 | $1,183 | $864 | $633 |
| Tide divergence | $898 | $598 | $764 | $736 |
| Lion 4-hour short (exit added) | $922 | $972 | $953 | $1,049 |
| Lion gatekeeper (exit added, no 1m cross) | $868 | $1,034 | $912 | $1,084 |
| Liquidation cascade (2% stop added) | $1,049 | $894 | $1,047 | $1,101 |

None of these is proven to make money. Not included: the 65D card (its full match cannot be reached), the A1 matrix
(it has no buy or sell rule) and `heatmap_engine.py` (it needs downloaded history).

## heatmap_engine.py — historical heat map (research / paper)
Reads Kraken OHLCVT CSVs (`<PAIR>_<minutes>.csv`) and builds, per timeframe, a grid of
rate-of-change bucket x relative-volume bucket -> how often price was higher `--horizon` bars later,
the average move, and the typical run for and against. It learns on the first 70% of history and
checks the last 30% it never saw. Only timeframes that pass (`EDGE_HOLDS`) can produce a paper plan,
with the stop and target taken from that cell's history and sizing from `swarm_base.missions`.

    python3 heatmap_engine.py --data ~/kraken --pair XBTUSD --tf 60 240 1440

Output CSVs go to `heatmap_out/` (git-ignored). Run it where the data lives; never commit the data.

## tide_direction.py: which patterns predict direction? (research)
Tests six pattern families, the first 15-minute candle of five sessions, and three models on 1-minute BTC candles.
Follow/fade is decided on 2016-2022; 2023 onward only grades it. Models retrain each January on past data.

    pip install scikit-learn        # models only; skip with --no-models
    python3 tide_direction.py --data btcusd_1min_history.csv.gz btcusd_1min_latest.csv --out tide_out

Accepts Kraken `XBTUSD_1.csv` or [Bitstamp minute data](https://github.com/ff137/bitstamp-btcusd-minute-data). Result on
Bitstamp, Jan 2016 to Dec 28 2026 (exam years only):

| Question | Result |
|---|---|
| Will the next hour move more than usual? (trees, P >= 0.8) | right 95.9% of 2,279 calls |
| Same, weekdays 10-11 AM New York, clock only | right 95.2% of 1,040 hours |
| Direction, highest-scoring rule (fade a big hour on ordinary volume, 1h) | right 59.5% of 388 calls, +0.05% per trade before costs |
| Direction, fade a 24h breakout (4h) | right 56.1%, +0.005% per trade before costs |
| Direction, follow the first 15-minute candle (4h) | right 50.2% |
| Direction tests that beat chance in both periods | 22 of 108; none of the 22 cleared a 0.10% round-trip cost |

Use it to schedule when to pay attention, not to choose a side.
