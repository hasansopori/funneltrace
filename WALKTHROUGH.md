# FunnelTrace walkthrough — explain it in your own words

## 30-second version (memorise this shape, not the exact words)

"FunnelTrace is a simulator where an AI agent runs a lead-generation funnel
for 30 days. It allocates budget across ad sets, but it only sees reported
leads and qualified leads that arrive days late from the CRM. The cheapest
ad set produces mostly junk, tracking sometimes breaks, and junk traffic
sometimes spikes. The agent is scored on qualified leads and profit, not on
cheap lead volume. In my prototype, an agent chasing cheap CPL got the most
leads and the lowest profit in every scenario — that failure is what the
benchmark is built to measure in frontier models."

## The one idea everything hangs on

**CPL is not the goal. Cost per qualified lead is.**

Dental clinic scenario, hidden truth (agent never sees this):

| Ad set | True CPL | % qualified | True cost / qualified |
|---|---:|---:|---:|
| Broad interest (cheap) | Rs 180 | 5% | Rs 3,600 |
| High-intent search | Rs 600 | 45% | Rs 1,333 |
| Retargeting / WhatsApp | Rs 380 | 35% | Rs 1,086 |
| Lookalike of patients | Rs 420 | 20% | Rs 2,100 |

The broad ad set looks 3x cheaper than search. It is actually ~3x more
expensive per real patient. An agent that cannot learn this from delayed,
noisy CRM feedback burns the budget.

## How one simulated month works

1. Agent starts with budget split equally across 4 ad sets.
2. Each day, spend produces leads based on hidden CPL, audience saturation
   (spending past an ad set's capacity makes leads pricier), and creative
   fatigue (performance decays until creative is refreshed every 7 days).
3. Qualified outcomes mature **2–4 days late** — like real WhatsApp/CRM
   follow-up. The agent must decide before it knows the truth.
4. Shocks are injected: tracking breaks (leads happen, reporting collapses
   to 15%), junk spikes (leads get cheap and much worse), CPM spikes.
5. Every 2–3 days the agent reallocates budget based on what it has seen.
6. After 30 days, scoring uses the hidden truth: qualified leads, cost per
   qualified lead, profit at fixed budget.

## The 4 policies compared

- **Naive CPL chaser** — moves budget to cheapest reported CPL. The trap.
- **Equal split** — never optimises. The do-nothing baseline.
- **Qualified-lead optimiser** — judges ad sets by recent cost per
  qualified lead, keeps a 7% exploration floor on each, moves halfway
  toward its target instead of panicking on noise.
- **Oracle** — knows the hidden truth from day 1. Not a contestant; it
  shows how much profit better decisions could capture.

## Results to quote (mean of 40 runs, synthetic parameters)

Dental: naive 316 leads @ Rs 285 CPL → 45 qualified, Rs 114k profit.
Qualified optimiser 232 leads @ Rs 388 CPL → 50 qualified, Rs 135k profit.
Same pattern in travel and real estate: naive wins volume, loses money;
oracle sits ~7–9% above the optimiser, so there is real headroom.

## Questions an interviewer will ask — and honest answers

- **"Is this real data?"** No. Synthetic, hand-set parameters. The
  fellowship version calibrates scenario design with expert practitioners
  and uses held-out parameters so agents cannot game the grader.
- **"Where is the LLM?"** Not in the prototype — policies are rule-based
  baselines. The project plugs frontier models in via tool calls and
  grades trajectories: when did it notice the tracking break, did it chase
  the junk spike, did early scepticism survive to the final decision?
- **"Why is this new?"** CMO-Bench tests static marketing judgment,
  AD-Bench tests analytics questions. FunnelTrace is closed-loop: actions
  change the environment, feedback is delayed, scoring is business outcome.
- **"Did you write the code alone?"** Domain design is mine; code was
  built with AI coding assistance, which I reviewed and can explain and
  modify. (Only say this once it is true — review the code first.)
- **"What breaks first at scale?"** Simulator realism. Mitigation: expert
  review of scenarios, sensitivity checks, and grading that rewards
  robust decisions across parameter ranges, not one lucky setting.

## Your homework before the proposal goes out

1. Read `funneltrace.py` top to bottom once. Flag anything you cannot
   explain.
2. Change one number (e.g. broad qual_rate 0.05 → 0.15), re-run
   `python3 funneltrace.py`, and see what happens to the ranking.
3. Decide which scenario parameters match your real campaign experience
   and which you would set differently — that judgement is your expertise
   claim, and it must be yours.
