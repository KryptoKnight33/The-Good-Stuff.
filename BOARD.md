# Agent board

Paper money only. Updated about once an hour.

```text
BRIDGES TO FREEDOM: AGENT BOARD (PAPER MONEY ONLY)
BTCUSDT 49,069.57
Last worked: 2027-01-01 18:50 UTC
Record began: 2026-12-29 04:05 UTC
Agents working: 54 of 54

Tide timing (10-11 AM New York)  [tide]
  agents working: 9 of 9
  timing calls right: 3 of 4
  now: tide is out
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: tide_in False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: tide is out
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3

RSI reversal (your terminal)  [rsi]
  agents working: 9 of 9
  $993.56   won 1 of 3 trades   vetoes 0
  open: long from 49,505.45, stop 48,515.34
  now: long because RSI 25
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: rsi 25.0
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): holding long from 49,505
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $993.56, 1 of 3 won
    ok  108.0 Hz Trader-6   proposes a paper trade: long because RSI 25
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: already in a trade
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3

Tide divergence heatmap  [divergence]
  agents working: 9 of 9
  $1,018.87   won 3 of 5 trades   vetoes 0
  open: none
  now: NY: -0.26% from anchor, needs 2.0%
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: session NY, divergence_pct -0.259, limit_pct 2.0, heat 0.227, side None, fresh False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,018.87, 3 of 5 won
    ok  108.0 Hz Trader-6   proposes a paper trade: NY: -0.26% from anchor, needs 2.0%
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3

Lion Swarm 4-hour short  [lion]
  agents working: 9 of 9
  $989.59   won 0 of 1 trades   vetoes 0
  open: none
  now: no new 4h cross
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h False, cross_4h False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $989.59, 0 of 1 won
    ok  108.0 Hz Trader-6   proposes a paper trade: no new 4h cross
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3

Lion Swarm heatmap gatekeeper  [gatekeeper]
  agents working: 9 of 9
  $989.50   won 0 of 1 trades   vetoes 0
  open: none
  now: gate closed: 4h and 1h are not both down
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: bear_4h False, bear_1h True, cross False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $989.50, 0 of 1 won
    ok  108.0 Hz Trader-6   proposes a paper trade: gate closed: 4h and 1h are not both down
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3

Liquidation cascade  [cascade]
  agents working: 9 of 9
  $1,000.00   won 0 of 0 trades   vetoes 0
  open: none
  now: trigger is a 4h close under 46,749
    ok   72.0 Hz Coder-3    brings in the new candle: price 49,069.57
    ok   73.3 Hz Coder-3    checks the candle is real and complete: candle is good
    ok   74.6 Hz Coder-3    works out this strategy's numbers: swing_low 47703.38, break False, exhausted False
    ok  112.0 Hz Trader-6   closes paper trades (stop, target, exit rule): no open trade
    ok  110.0 Hz Trader-6   keeps score and benches a losing team: $1,000.00, 0 of 0 won
    ok  108.0 Hz Trader-6   proposes a paper trade: trigger is a 4h close under 46,749
    ok  162.0 Hz Overseer-9 approves or vetoes, and sets the size: nothing to approve
    ok  165.0 Hz Overseer-9 writes the decision down: decision written
    ok  168.0 Hz Overseer-9 seals the record so changes show: sealed 7fe915f3
```
