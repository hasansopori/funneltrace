# FunnelTrace mini-prototype — results

Synthetic proof-of-concept. 30 simulated days per run, 40 runs per agent per scenario, fixed budget. Agents see only reported leads and delayed CRM qualification; scoring uses hidden true qualified leads.

## Dental clinic — implant leads

| Agent | Leads | Qualified | CPL (Rs) | Cost/qualified (Rs) | Profit (Rs) |
|---|---:|---:|---:|---:|---:|
| Naive CPL chaser | 315.8 | 45.4 | 285 | 1,986 | 114,068 |
| Equal split (no optimisation) | 267.0 | 48.7 | 337 | 1,849 | 129,105 |
| Qualified-lead optimiser | 231.9 | 50.0 | 388 | 1,800 | 135,122 |
| Oracle (knows hidden truth) | 222.5 | 52.8 | 405 | 1,705 | 147,728 |

## Kashmir travel — package enquiries

| Agent | Leads | Qualified | CPL (Rs) | Cost/qualified (Rs) | Profit (Rs) |
|---|---:|---:|---:|---:|---:|
| Naive CPL chaser | 387.7 | 63.3 | 387 | 2,370 | 293,243 |
| Equal split (no optimisation) | 325.5 | 64.6 | 461 | 2,323 | 302,308 |
| Qualified-lead optimiser | 305.6 | 65.8 | 491 | 2,282 | 310,442 |
| Oracle (knows hidden truth) | 315.8 | 69.6 | 475 | 2,157 | 337,179 |

## Real estate — site-visit leads

| Agent | Leads | Qualified | CPL (Rs) | Cost/qualified (Rs) | Profit (Rs) |
|---|---:|---:|---:|---:|---:|
| Naive CPL chaser | 440.6 | 52.2 | 545 | 4,603 | 699,030 |
| Equal split (no optimisation) | 346.4 | 55.4 | 693 | 4,336 | 756,911 |
| Qualified-lead optimiser | 308.0 | 56.3 | 780 | 4,266 | 773,250 |
| Oracle (knows hidden truth) | 302.6 | 59.3 | 793 | 4,050 | 827,065 |

## What this demonstrates

- The naive CPL chaser wins on cheap leads and loses on qualified leads and profit — the central trap the benchmark is built to expose.
- Delayed qualification, tracking breaks, junk-traffic spikes, creative fatigue and audience saturation all change the right decision over time; a static question set cannot test this.
- The oracle (hidden-truth) allocation bounds how much headroom better agent decisions could capture.

## Honest limitations

- Parameters are synthetic and hand-set, not calibrated on real campaign data.
- Agents here are simple rule-based policies, not LLM agents; the fellowship project would plug frontier models into the same environment via tool calls.
- Three scenarios only; the proposal targets 60-100 across 5-6 verticals with expert review.
