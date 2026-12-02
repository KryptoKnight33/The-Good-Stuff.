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
