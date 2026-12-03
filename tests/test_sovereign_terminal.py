import pytest

import sovereign_terminal as st


def test_ratio_lattice_holds():
    assert st.verify_ratio()


def test_rsi_known_values():
    t = st.TraderAgent()
    assert t.calculate_rsi(list(range(100, 115))) == 100.0          # 14 straight gains
    assert t.calculate_rsi(list(range(115, 100, -1))) == 0.0        # 14 straight losses
    assert t.calculate_rsi([100] * 15) == 50.0                      # flat
    assert t.calculate_rsi([100, 101] * 7 + [100]) == pytest.approx(50.0)  # equal ups and downs
    assert t.calculate_rsi([100, 102, 101]) == 50.0                 # too few prices


def test_rsi_uses_only_last_14_changes():
    t = st.TraderAgent()
    # A big old drop must not leak into the window: last 14 changes are all gains
    prices = [200, 100] + list(range(100, 115))
    assert t.calculate_rsi(prices) == 100.0


def test_one_rotation_runs_and_seals(capsys):
    term = st.SovereignTerminal()
    term.run(cycles=1, pause=0)
    out = capsys.readouterr().out
    assert term.cycle_count == 1
    assert term.overseer.state.seal_count == 1
    assert "SOVEREIGN_COVENANT: sealed" in out


def test_buy_signal_records_paper_position():
    term = st.SovereignTerminal()
    term.shift_frequency(st.Frequency.SOVEREIGN_SPECIALTY)
    res = term.execute_cycle({'prices': list(range(120, 105, -1)), 'asset': 'BTCUSD', 'quantity': 0.01})
    assert res['signal'] == 'BUY'
    assert term.trader.positions[-1]['paper'] is True


def test_overseer_rejects_below_crown():
    o = st.OverseerAgent()
    assert o.validate({'frequency': 108.0}) is False
    assert o.validate({'frequency': 168.0}) is True


# ── Live feed + 112 Hz exits (offline: fake fetcher, no network) ──

import json

import pandas as pd


def _fetcher(closes):
    def fetch(symbol, interval, limit):
        return pd.DataFrame({'close': closes})
    return fetch


def test_live_source_shapes_data():
    src = st.live_data_source("BTCUSDT", fetcher=_fetcher([1.0, 2.0, 3.0]), quantity=0.5)
    assert src() == {'prices': [1.0, 2.0, 3.0], 'asset': 'BTCUSDT', 'quantity': 0.5}


def test_live_source_failure_means_no_trade():
    src = st.live_data_source("BTCUSDT", fetcher=lambda **k: pd.DataFrame())
    term = st.SovereignTerminal()
    term.run(cycles=1, pause=0, data_source=src)
    assert term.trader.positions == []


def test_buy_sets_stop_and_target():
    t = st.TraderAgent()
    pos = t.execute('BUY', 'BTCUSDT', 1.0, price=100.0)
    assert pos['side'] == 'long'
    assert pos['stop'] == pytest.approx(98.0) and pos['target'] == pytest.approx(104.0)
    short = st.TraderAgent().execute('SELL', 'BTCUSDT', 1.0, price=100.0)
    assert short['stop'] == pytest.approx(102.0) and short['target'] == pytest.approx(96.0)


def test_stop_loss_and_target_close_positions():
    t = st.TraderAgent()
    t.execute('BUY', 'BTCUSDT', 2.0, price=100.0)
    assert t.check_exits('BTCUSDT', 99.0) == []                 # inside the band: stays open
    closed = t.check_exits('BTCUSDT', 97.5)                     # below 98 stop
    assert closed[0]['exit_reason'] == 'STOP'
    assert closed[0]['pnl'] == pytest.approx(-5.0)
    t.execute('SELL', 'BTCUSDT', 1.0, price=100.0)
    closed = t.check_exits('BTCUSDT', 95.0)                     # short target 96 hit
    assert closed[0]['exit_reason'] == 'TARGET'
    assert t.realized_pnl == pytest.approx(0.0)                 # -5 + 5
    assert t.open_position('BTCUSDT') is None


def test_full_cycle_opens_then_stops_out(tmp_path):
    falling = [float(p) for p in range(130, 115, -1)]           # 14 losses -> RSI 0 -> BUY
    feeds = iter([falling, falling[:-1] + [100.0]])             # next rotation: crash through stop
    term = st.SovereignTerminal()
    term.trade_log = str(tmp_path / 'trades.jsonl')
    term.run(cycles=2, pause=0,
             data_source=lambda: {'prices': next(feeds), 'asset': 'BTCUSDT', 'quantity': 1.0})
    assert len(term.trader.positions) == 1                      # no stacking on the 2nd BUY signal
    pos = term.trader.positions[0]
    assert pos['entry'] == 116.0 and pos['exit_reason'] == 'STOP'
    assert term.trader.realized_pnl == pytest.approx(-16.0)
    events = [json.loads(line) for line in open(term.trade_log)]
    assert [e['status'] for e in events] == ['open', 'closed']
