# Agent board

Paper money only. Updated about once an hour.

```text
BRIDGES TO FREEDOM: AGENT BOARD (PAPER MONEY ONLY)
BTCUSDT 48,627.49
Last worked: 2026-12-30 17:40 UTC
Record began: 2026-12-29 04:05 UTC
Agents working: 54 of 54

Tide timing (10-11 AM New York)  [tide]
  agents working: 9 of 9
  timing calls right: 2 of 2
  now: tide is out
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: tide_in False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: tide is out
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150

RSI reversal (your terminal)  [rsi]
  agents working: 9 of 9
  $1,005.65   won 0 of 0 trades   vetoes 0
  open: short from 49,207.89, stop 50,192.05
  now: RSI 32
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: rsi 32.46
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding short from 49,208
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,005.65, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: RSI 32
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150

Tide divergence heatmap  [divergence]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: NY: -0.17% from anchor, needs 2.0%
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: session NY, divergence_pct -0.17, limit_pct 2.0, heat 0.119, side None, fresh False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: NY: -0.17% from anchor, needs 2.0%
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150

Lion Swarm 4-hour short  [lion]
  agents working: 9 of 9
  $996.97   won 0 of 0 trades   vetoes 0
  open: short from 48,285.52, stop 49,492.66
  now: no new 4h cross
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h True, cross_4h False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding short from 48,286
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $996.97, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: no new 4h cross
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150

Lion Swarm heatmap gatekeeper  [gatekeeper]
  agents working: 9 of 9
  $989.50   won 0 of 1 trades   vetoes 0
  open: none
  now: gate closed: 4h and 1h are not both down
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h True, bear_1h False, cross False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $989.50, 0 of 1 won
    ok  108.0 Hz Trader-6   proposes a paper trade: gate closed: 4h and 1h are not both down
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150

Liquidation cascade  [cascade]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: trigger is a 4h close under 46,713
    ok   72.0 Hz Coder-3    brings in the new candle: price 48,627.49
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: swing_low 47666.0, break False, exhausted False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: trigger is a 4h close under 46,713
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed f3a9e150
```
