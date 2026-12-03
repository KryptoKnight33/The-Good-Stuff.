"""
sovereign_terminal.py
The Bridges to Freedom Terminal
9-Frequency Radial Execution Loop
528Hz Ground State | 2Hz Heartbeat | 1.5 Ratio Lattice

Paper/simulation only: no orders are sent anywhere.
Run:  python3 sovereign_terminal.py            (loops until Ctrl+C)
      python3 sovereign_terminal.py --cycles 1 (one rotation, then exit)
"""

import argparse
import json
import time
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

# ─────────────────────────────────────────────────────────────
# THE FREQUENCY LATTICE — 9 Bells, 1.5 Ratio, 3 Triads
# ─────────────────────────────────────────────────────────────


class Frequency(Enum):
    """The 9 sovereign frequencies"""
    ALPHA_MINISTRIES = 72.0       # Card 1: The Deep Water
    BUILD_CONTRACTING = 73.3      # Card 2: The Physical Build
    SOVEREIGN_CORE = 74.6         # Card 3: The Blueprint
    SOVEREIGN_SPECIALTY = 108.0   # Card 4: The Marketplace
    SOVEREIGN_MIND = 110.0        # Card 5: The Renewal
    BRIDGES_FREEDOM = 112.0       # Card 6: The Exodus
    BRIDGES_HEALTH = 162.0        # Card 7: The River
    SOVEREIGN_GENERATION = 165.0  # Card 8: The Tree
    SOVEREIGN_COVENANT = 168.0    # Card 9: The Vow


# The 1.5 Ratio Verification
FOUNDATION = [Frequency.ALPHA_MINISTRIES, Frequency.BUILD_CONTRACTING, Frequency.SOVEREIGN_CORE]
CORE = [Frequency.SOVEREIGN_SPECIALTY, Frequency.SOVEREIGN_MIND, Frequency.BRIDGES_FREEDOM]
CROWN = [Frequency.BRIDGES_HEALTH, Frequency.SOVEREIGN_GENERATION, Frequency.SOVEREIGN_COVENANT]


def verify_ratio() -> bool:
    """Verify the 1.5 harmonic ratio across the lattice (raises, so it also works under python -O)."""
    for lower, upper in list(zip(FOUNDATION, CORE)) + list(zip(CORE, CROWN)):
        if abs(upper.value / lower.value - 1.5) >= 0.01:
            raise ValueError(f"Ratio break: {lower.name} -> {upper.name}")
    return True


# ─────────────────────────────────────────────────────────────
# THE AGENT TRINITY — Coder-3, Trader-6, Overseer-9
# ─────────────────────────────────────────────────────────────

@dataclass
class AgentState:
    """Multi-agent state container"""
    agent_id: str
    frequency_domain: List[Frequency]
    active: bool = False
    load: float = 0.0
    last_action: str = ""
    seal_count: int = 0
    active_frequency: Optional[Frequency] = None


class CoderAgent:
    """Coder-3: Foundation frequencies (72.0 - 74.6Hz)
    Handles raw data streams, API connections, structural blueprinting"""

    def __init__(self):
        self.state = AgentState(agent_id="CODER-3", frequency_domain=FOUNDATION, active=True)
        self.data_buffers: Dict[str, List] = {}

    def ingest(self, stream_id: str, data: dict):
        """Raw data ingestion at foundation frequency"""
        self.data_buffers.setdefault(stream_id, []).append({
            'timestamp': datetime.now(),
            'data': data,
            'frequency': Frequency.ALPHA_MINISTRIES.value,
        })
        self.state.last_action = f"INGEST:{stream_id}"
        self.state.load = min(1.0, self.state.load + 0.1)

    def blueprint(self):
        """Structural blueprinting — the Sovereign Core logic"""
        self.state.active_frequency = Frequency.SOVEREIGN_CORE
        self.state.last_action = "BLUEPRINT:STRUCTURE"
        return {'status': 'structured', 'nodes': 9, 'ratio': 1.5}


class TraderAgent:
    """Trader-6: Core frequencies (108 - 112Hz)
    Executes quantitative logic, manages flow of provision (paper only)"""

    def __init__(self):
        self.state = AgentState(agent_id="TRADER-6", frequency_domain=CORE, active=False)
        self.positions: List[dict] = []
        self.closed: List[dict] = []
        self.realized_pnl = 0.0
        self.stop_pct = 0.02    # 2% stop loss
        self.target_pct = 0.04  # 4% take profit (2:1 reward to risk)
        self.rsi_period = 14
        self.ema_fast = 12
        self.ema_slow = 26

    def calculate_rsi(self, prices: List[float]) -> float:
        """RSI over the last `rsi_period` price changes (simple average).

        Needs rsi_period + 1 prices; returns neutral 50.0 with fewer.
        """
        if len(prices) < self.rsi_period + 1:
            return 50.0
        window = prices[-(self.rsi_period + 1):]
        changes = [window[i] - window[i - 1] for i in range(1, len(window))]
        avg_gain = sum(c for c in changes if c > 0) / self.rsi_period
        avg_loss = sum(-c for c in changes if c < 0) / self.rsi_period

        if avg_loss == 0:
            rsi = 50.0 if avg_gain == 0 else 100.0
        else:
            rsi = 100 - (100 / (1 + avg_gain / avg_loss))
        self.state.last_action = f"RSI:{rsi:.2f}"
        return rsi

    def calculate_ema(self, prices: List[float], period: int) -> float:
        """Exponential moving average"""
        if not prices:
            raise ValueError("no prices")
        multiplier = 2 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = (price - ema) * multiplier + ema
        return ema

    def open_position(self, asset: str) -> Optional[dict]:
        """The open paper position for an asset, if any (one at a time per asset)."""
        for pos in self.positions:
            if pos['asset'] == asset and pos.get('status', 'open') == 'open':
                return pos
        return None

    def execute(self, signal: str, asset: str, quantity: float, price: Optional[float] = None):
        """Record a PAPER trade at 108Hz — the marketplace activation.

        BUY opens a long, SELL opens a short. With a price, the stop loss and
        take profit are set from stop_pct / target_pct so 112Hz can close it.
        """
        self.state.active_frequency = Frequency.SOVEREIGN_SPECIALTY
        self.state.active = True
        position = {
            'asset': asset,
            'signal': signal,
            'side': 'long' if signal == 'BUY' else 'short',
            'quantity': quantity,
            'timestamp': datetime.now(),
            'frequency': Frequency.SOVEREIGN_SPECIALTY.value,
            'sealed': False,
            'paper': True,
            'status': 'open',
        }
        if price is not None:
            direction = 1 if signal == 'BUY' else -1
            position['entry'] = price
            position['stop'] = price * (1 - direction * self.stop_pct)
            position['target'] = price * (1 + direction * self.target_pct)
        self.positions.append(position)
        self.state.last_action = f"EXECUTE:{signal}:{asset}"
        self.state.load = min(1.0, self.state.load + 0.2)
        return position

    def check_exits(self, asset: str, price: float) -> List[dict]:
        """112Hz exit: close open positions whose stop loss or take profit was hit."""
        self.state.active_frequency = Frequency.BRIDGES_FREEDOM
        closed = []
        for pos in self.positions:
            if pos['asset'] != asset or pos.get('status') != 'open' or 'entry' not in pos:
                continue
            if pos['side'] == 'long':
                hit = 'STOP' if price <= pos['stop'] else 'TARGET' if price >= pos['target'] else None
                pnl = (price - pos['entry']) * pos['quantity']
            else:
                hit = 'STOP' if price >= pos['stop'] else 'TARGET' if price <= pos['target'] else None
                pnl = (pos['entry'] - price) * pos['quantity']
            if hit:
                pos.update(status='closed', exit=price, exit_reason=hit, pnl=pnl,
                           exit_timestamp=datetime.now())
                self.realized_pnl += pnl
                self.closed.append(pos)
                closed.append(pos)
                self.state.last_action = f"EXIT:{hit}:{asset}:{pnl:+.2f}"
        return closed


class OverseerAgent:
    """Overseer-9: Crown frequencies (162 - 168Hz)
    Ultimate system validator, seals the logs, ensures 2Hz heartbeat"""

    def __init__(self):
        self.state = AgentState(agent_id="OVERSEER-9", frequency_domain=CROWN, active=False)
        self.log: List[dict] = []
        self.heartbeat_hz = 2.0
        self.last_beat = time.time()
        self.beats = 0

    def validate(self, action: dict) -> bool:
        """Validate at crown frequency — the 162Hz check"""
        self.state.active_frequency = Frequency.BRIDGES_HEALTH
        if 'frequency' in action and action['frequency'] < 162.0:
            self.state.last_action = f"REJECT:BELOW_CROWN:{action['frequency']}"
            return False
        self.state.last_action = "VALIDATE:PASS"
        return True

    def seal(self, action: dict):
        """Seal the log at 168Hz — the Sovereign Covenant"""
        self.state.active_frequency = Frequency.SOVEREIGN_COVENANT
        self.state.seal_count += 1
        sealed = {
            **action,
            'sealed': True,
            'seal_timestamp': datetime.now(),
            'seal_frequency': Frequency.SOVEREIGN_COVENANT.value,
            'seal_id': f"COVENANT-{self.state.seal_count:09d}",
        }
        self.log.append(sealed)
        self.state.last_action = f"SEAL:{sealed['seal_id']}"
        return sealed

    def heartbeat(self) -> bool:
        """The 2Hz heartbeat — True when at least 0.5 s passed since the last beat"""
        now = time.time()
        if now - self.last_beat >= 1.0 / self.heartbeat_hz:
            self.last_beat = now
            self.beats += 1
            return True
        return False


# ─────────────────────────────────────────────────────────────
# THE COMMAND CORE — 528Hz Ground State
# ─────────────────────────────────────────────────────────────

class SovereignTerminal:
    """The Bridges to Freedom Terminal
    528Hz hub, 9-frequency radial loop, 2Hz heartbeat"""

    def __init__(self):
        self.ground_state = 528.0  # The Kingdom Field
        self.heartbeat_hz = 2.0
        self.active_frequency = Frequency.ALPHA_MINISTRIES

        # The Agent Trinity
        self.coder = CoderAgent()
        self.trader = TraderAgent()
        self.overseer = OverseerAgent()

        # The 9-Frequency State Machine
        self.frequency_states = self._init_frequency_states()

        # System state
        self.running = False
        self.cycle_count = 0
        self.trade_log: Optional[str] = None

    def _init_frequency_states(self) -> Dict[Frequency, dict]:
        """Initialize the 9 frequency states with their logic"""
        def node(agent, fn, color, path, dest):
            return {'agent': agent, 'function': fn, 'color': color,
                    'scripture_path': path, 'scripture_dest': dest}
        return {
            Frequency.ALPHA_MINISTRIES: node(self.coder, self._alpha_ministries_logic, 'deep_water', 'Matt 6:33', '1 Cor 13:13'),
            Frequency.BUILD_CONTRACTING: node(self.coder, self._build_contracting_logic, 'working_water', 'Prov 24:3', 'Psalm 127:1'),
            Frequency.SOVEREIGN_CORE: node(self.coder, self._sovereign_core_logic, 'stilled_water', 'Prov 24:3-4', 'Amos 3:7'),
            Frequency.SOVEREIGN_SPECIALTY: node(self.trader, self._sovereign_specialty_logic, 'flowing_gold', 'Deut 28:12', 'Matt 25:21'),
            Frequency.SOVEREIGN_MIND: node(self.trader, self._sovereign_mind_logic, 'reflecting_purple', 'Rom 12:2', '2 Tim 1:7'),
            Frequency.BRIDGES_FREEDOM: node(self.trader, self._bridges_freedom_logic, 'parting_cyan_uv', 'John 8:36', 'Gal 5:1'),
            Frequency.BRIDGES_HEALTH: node(self.overseer, self._bridges_health_logic, 'living_river', '3 John 1:2', 'Rev 22:2'),
            Frequency.SOVEREIGN_GENERATION: node(self.overseer, self._sovereign_generation_logic, 'branching_delta', 'Psalm 145:4', 'Isaiah 54:13'),
            Frequency.SOVEREIGN_COVENANT: node(self.overseer, self._sovereign_covenant_logic, 'sea_of_glass', 'Eccl 4:12', 'Rev 19:7'),
        }

    # ─────────────────────────────────────────────────────────
    # FREQUENCY-SPECIFIC LOGIC
    # ─────────────────────────────────────────────────────────

    def _alpha_ministries_logic(self, data: dict):
        """72.0Hz: Deep water ingestion, the Alpha state"""
        self.coder.ingest('market_data', data)
        return {'status': 'ingested', 'frequency': 72.0}

    def _build_contracting_logic(self, data: dict):
        """73.3Hz: Physical build, structural execution"""
        self.coder.ingest('execution_data', data)
        return {'status': 'built', 'frequency': 73.3}

    def _sovereign_core_logic(self, data: dict):
        """74.6Hz: Blueprint, system architecture"""
        return {'status': 'blueprinted', 'blueprint': self.coder.blueprint(), 'frequency': 74.6}

    def _sovereign_specialty_logic(self, data: dict):
        """108Hz: Marketplace, paper trade execution"""
        prices = data.get('prices', [])
        asset = data.get('asset', 'UNKNOWN')
        rsi = self.trader.calculate_rsi(prices)
        signal = 'BUY' if rsi < 30 else 'SELL' if rsi > 70 else 'HOLD'
        if signal != 'HOLD' and self.trader.open_position(asset):
            return {'status': 'held (position already open)', 'rsi': rsi, 'frequency': 108.0}
        if signal != 'HOLD':
            position = self.trader.execute(signal, asset, data.get('quantity', 0),
                                           price=prices[-1] if prices else None)
            return {'status': 'executed', 'signal': signal, 'rsi': rsi, 'position': position, 'frequency': 108.0}
        return {'status': 'held', 'rsi': rsi, 'frequency': 108.0}

    def _sovereign_mind_logic(self, data: dict):
        """110Hz: Renewal, strategy refinement (placeholder)"""
        return {'status': 'renewed', 'frequency': 110.0}

    def _bridges_freedom_logic(self, data: dict):
        """112Hz: Release — close paper positions at their stop loss or take profit"""
        prices = data.get('prices', [])
        if not prices:
            return {'status': 'no price', 'frequency': 112.0}
        closed = self.trader.check_exits(data.get('asset', 'UNKNOWN'), prices[-1])
        if not closed:
            open_pos = self.trader.open_position(data.get('asset', 'UNKNOWN'))
            status = 'holding open position' if open_pos else 'flat'
            return {'status': status, 'frequency': 112.0}
        summary = ', '.join(f"{p['side']} {p['exit_reason']} {p['pnl']:+.2f}" for p in closed)
        return {'status': f'released: {summary}', 'closed': closed, 'frequency': 112.0}

    def _bridges_health_logic(self, data: dict):
        """162Hz: Validation, system health check"""
        ok = self.overseer.validate(data)
        return {'status': 'validated' if ok else 'rejected', 'frequency': 162.0}

    def _sovereign_generation_logic(self, data: dict):
        """165Hz: Generational, log transmission (placeholder)"""
        return {'status': 'transmitted', 'frequency': 165.0}

    def _sovereign_covenant_logic(self, data: dict):
        """168Hz: The Seal, the Amen"""
        sealed = self.overseer.seal(data)
        return {'status': 'sealed', 'seal_id': sealed['seal_id'], 'frequency': 168.0}

    # ─────────────────────────────────────────────────────────
    # THE RADIAL EXECUTION LOOP
    # ─────────────────────────────────────────────────────────

    def shift_frequency(self, target: Frequency):
        """Shift the active frequency — the radial navigation"""
        self.active_frequency = target
        state = self.frequency_states[target]
        state['agent'].state.active = True
        return state

    def execute_cycle(self, data: dict):
        """Run the logic of the active frequency once"""
        state = self.frequency_states[self.active_frequency]
        result = state['function'](data)
        self.overseer.heartbeat()
        return result

    def _log_trade(self, pos: dict):
        """Append a paper trade event to trade_log (JSON lines) when one is set."""
        if not self.trade_log:
            return
        with open(self.trade_log, 'a') as fh:
            fh.write(json.dumps(pos, default=str) + '\n')

    def run(self, cycles: int = 0, pause: float = 0.5, data_source=None, every: float = 0.0):
        """The main loop — the 528Hz ground state.

        cycles=0 runs until Ctrl+C; otherwise stops after that many full rotations.
        data_source() returns the dict fed to each frequency (simulated by default).
        every = seconds to wait between rotations (e.g. 60 when using live candles).
        """
        self.running = True
        verify_ratio()
        data_source = data_source or (lambda: {'prices': [100, 102, 101, 105, 103, 107, 106, 108]})

        print("=" * 60)
        print("BRIDGES TO FREEDOM TERMINAL  (PAPER / SIMULATION)")
        print("528Hz Ground State | 2Hz Heartbeat | 1.5 Ratio Lattice")
        print("=" * 60)
        print("System verified. 9 frequencies locked. Ratio intact.")
        print("Agent Trinity active: CODER-3, TRADER-6, OVERSEER-9")
        print("=" * 60)

        try:
            while self.running:
                data = data_source()
                for freq in Frequency:
                    self.shift_frequency(freq)
                    result = self.execute_cycle(data)
                    extra = f" (RSI {result['rsi']:.1f})" if 'rsi' in result else ""
                    print(f"[{freq.value:6.1f}Hz] {freq.name}: {result['status']}{extra}")
                    for pos in result.get('closed', []) + ([result['position']] if 'position' in result else []):
                        self._log_trade(pos)
                    time.sleep(pause)
                self.cycle_count += 1
                price = data.get('prices', [None])[-1] if data.get('prices') else None
                print(f"--- Cycle {self.cycle_count} complete. Price: {price}. "
                      f"Paper P&L: {self.trader.realized_pnl:+.2f}. "
                      f"Heartbeats: {self.overseer.beats}. Seals: {self.overseer.state.seal_count} ---\n")
                if cycles and self.cycle_count >= cycles:
                    self.running = False
                elif every:
                    time.sleep(every)
        except KeyboardInterrupt:
            self.running = False
        print("Terminal sealed. The covenant stands.")


# ─────────────────────────────────────────────────────────────
# THE ENTRY POINT
# ─────────────────────────────────────────────────────────────

def live_data_source(symbol: str = "BTCUSDT", interval: str = "5m", limit: int = 100,
                     quantity: float = 0.001, fetcher=None):
    """Price feed from Binance.US public candles (via lionswarm_pipeline). No API key needed.

    Returns a callable for SovereignTerminal.run(data_source=...). If a fetch fails it
    returns no prices, so the trader HOLDs instead of trading on stale or fake numbers.
    """
    if fetcher is None:
        from lionswarm_pipeline import PublicDataIngestionEngine  # pandas only loads in live mode
        fetcher = PublicDataIngestionEngine().fetch_live_bars

    def source() -> dict:
        df = fetcher(symbol=symbol, interval=interval, limit=limit)
        prices = [] if df is None or df.empty else [float(x) for x in df['close']]
        return {'prices': prices, 'asset': symbol, 'quantity': quantity}
    return source


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Bridges to Freedom terminal (paper)")
    ap.add_argument("--cycles", type=int, default=0, help="full rotations to run (0 = until Ctrl+C)")
    ap.add_argument("--pause", type=float, default=0.5, help="seconds between frequencies")
    ap.add_argument("--live", action="store_true", help="use live Binance.US candles instead of demo prices")
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--interval", default="5m", help="candle size, e.g. 1m 5m 15m 1h")
    ap.add_argument("--quantity", type=float, default=0.001, help="paper position size")
    ap.add_argument("--stop", type=float, default=0.02, help="stop loss fraction (0.02 = 2%%)")
    ap.add_argument("--target", type=float, default=0.04, help="take profit fraction (0.04 = 4%%)")
    ap.add_argument("--every", type=float, default=0.0, help="seconds to wait between rotations")
    ap.add_argument("--log", default=None, help="append paper trades to this JSON-lines file")
    args = ap.parse_args()

    term = SovereignTerminal()
    term.trader.stop_pct, term.trader.target_pct = args.stop, args.target
    term.trade_log = args.log
    source = live_data_source(args.symbol, args.interval, quantity=args.quantity) if args.live else None
    term.run(cycles=args.cycles, pause=args.pause, data_source=source, every=args.every)
