# Seal B — Grading Protocol (Public)

## Outcome Metric

A pick is a confirmed win when its manager realises, within the grading
horizon, either:

* **S-1 IPO** on NYSE or Nasdaq with proceeds of **$75,000,000 or more**, or
* **Acquisition** for **$100,000,000 or more**.

The outcome must be a realised, verifiable exit event. Follow-on rounds,
step-up valuations, and private mark-ups do not qualify.

## Horizon

24 months from the seal date **2026-12-05** (i.e. through 2026-12-05 inclusive,
ending 2028-12-05). Any qualifying event with a public announcement date on or
before 2028-12-05 counts.

## Statistical Test

**Paired Sign Test** (Treatment vs. Control), one-sided at **alpha = 0.05**.

For each of the 28 matched pairs, the sign is positive when the Treated
manager realises a qualifying outcome and the Control manager does not;
negative when the reverse holds; tied when both or neither realise one. The
test evaluates whether Treated wins exceed Control wins beyond chance.

## Handling

* **Exclude already-known outcomes before T0.** Any manager whose qualifying
  exit was publicly announced on or before 2026-12-05 (the seal/T0 date) is
  excluded from the pair before the sign test is computed. The pair is dropped
  from both arms so the test conditions only on outcomes that were unknown at
  seal time.
* Pairs where neither arm qualifies contribute a tie (excluded from the
  sign-test numerator).

## Pledge

> "Interim observations (heartbeats) will be logged privately and will not
> affect the grading rules or timing."

Heartbeat entries are private monitoring records only. They never alter the
outcome metric, horizon, statistical test, or grading date. The official
grading occurs once, at the end of the 24-month horizon.

---
Seal B · LojikVantage · Generated 2026-12-05
