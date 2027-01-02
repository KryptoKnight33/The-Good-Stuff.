# Agent board

Paper money only. Updated about once an hour.

```text
BRIDGES TO FREEDOM: AGENT BOARD (PAPER MONEY ONLY)
BTCUSDT 46,854.98
Last worked: 2027-01-02 07:45 UTC
Record began: 2026-12-29 04:05 UTC
Agents working: 54 of 54

Tide timing (10-11 AM New York)  [tide]
  agents working: 9 of 9
  timing calls right: 3 of 4
  now: tide is out
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: tide_in False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: tide is out
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e

RSI reversal (your terminal)  [rsi]
  agents working: 9 of 9
  $974.33   won 1 of 5 trades   vetoes 0
  open: long from 47,123.94, stop 46,181.46
  now: RSI 44
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: rsi 43.52
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding long from 47,124
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $974.33, 1 of 5 won
    ok  108.0 Hz Trader-6   proposes a paper trade: RSI 44
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e

Tide divergence heatmap  [divergence]
  agents working: 9 of 9
  $1,040.05   won 5 of 7 trades   vetoes 0
  open: none
  now: TOKYO: -0.40% from anchor, needs 1.5%
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: session TOKYO, divergence_pct -0.398, limit_pct 1.5, heat 0.377, side None, fresh True
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,040.05, 5 of 7 won
    ok  108.0 Hz Trader-6   proposes a paper trade: TOKYO: -0.40% from anchor, needs 1.5%
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e

Lion Swarm 4-hour short  [lion]
  agents working: 9 of 9
  $993.80   won 0 of 1 trades   vetoes 0
  open: short from 47,381.41, stop 48,565.95
  now: no new 4h cross
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h True, cross_4h False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding short from 47,381
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $993.80, 0 of 1 won
    ok  108.0 Hz Trader-6   proposes a paper trade: no new 4h cross
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e

Lion Swarm heatmap gatekeeper  [gatekeeper]
  agents working: 9 of 9
  $992.28   won 0 of 1 trades   vetoes 0
  open: short from 47,144.08, stop 48,086.96
  now: gate open, waiting for a cross
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h True, bear_1h True, cross False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding short from 47,144
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $992.28, 0 of 1 won
    ok  108.0 Hz Trader-6   proposes a paper trade: gate open, waiting for a cross
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e

Liquidation cascade  [cascade]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: trigger is a 4h close under 46,749
    ok   72.0 Hz Coder-3    brings in the new candle: price 46,854.98
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: swing_low 47703.38, break False, exhausted False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: trigger is a 4h close under 46,749
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 6a735b2e
```
