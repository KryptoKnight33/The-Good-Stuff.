# Agent board

Paper money only. Updated about once an hour.

```text
BRIDGES TO FREEDOM: AGENT BOARD (PAPER MONEY ONLY)
BTCUSDT 49,207.89
Last worked: 2026-12-29 04:10 UTC
Record began: 2026-12-29 04:05 UTC
Agents working: 54 of 54

Tide timing (10-11 AM New York)  [tide]
  agents working: 9 of 9
  timing calls right: 0 of 0
  now: tide is out
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: tide_in False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: tide is out
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06

RSI reversal (your terminal)  [rsi]
  agents working: 9 of 9
  $999.75   won 0 of 0 trades   vetoes 0
  open: short from 49,207.89, stop 50,192.05
  now: short because RSI 75
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: rsi 75.17
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: short because RSI 75
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: approved short, $500
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06

Tide divergence heatmap  [divergence]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: DRIFT: +0.39% from anchor, needs 1.0%
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: session DRIFT, divergence_pct 0.385, limit_pct 1.0, heat 0.191, side None, fresh False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: DRIFT: +0.39% from anchor, needs 1.0%
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06

Lion Swarm 4-hour short  [lion]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: no new 4h cross
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h False, cross_4h False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: no new 4h cross
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06

Lion Swarm heatmap gatekeeper  [gatekeeper]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: gate closed: 4h and 1h are not both down
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h False, bear_1h False, cross False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: gate closed: 4h and 1h are not both down
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06

Liquidation cascade  [cascade]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: trigger is a 4h close under 43,580
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,207.89
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: swing_low 44468.93, break False, exhausted False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: trigger is a 4h close under 43,580
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed defb4d06
```
