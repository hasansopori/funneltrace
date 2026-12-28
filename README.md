# FunnelTrace — mini-prototype

A closed-loop simulator for evaluating AI agents that run a lead-generation
funnel over 30 simulated days. Built as proof-of-concept for the Halluminate
Research Fellowship proposal (see `../Halluminate-Application-Roadmap-28-Dec-2026.md`).

## Run it

```bash
python3 funneltrace.py
```

Outputs land in `results/`: `RESULTS.md`, `results.csv`, `summary.json`, `chart.png`.

## What it does

- **3 scenarios:** dental clinic, Kashmir travel, real estate — each with
  4 ad sets, a fixed daily budget, and hidden true cost-per-lead and
  lead-qualification rates the agent never sees.
- **The trap:** the cheapest ad set produces mostly junk leads. An agent
  optimising reported CPL wins on lead volume and loses on qualified
  leads and profit.
- **Realistic complications:** qualified outcomes mature 2–4 days late
  (CRM/WhatsApp follow-up), tracking breaks (leads happen, reporting
  collapses), junk-traffic spikes (leads get cheap and worse), CPM spikes,
  creative fatigue, and audience saturation past a capacity spend.
- **4 policies compared over 40 simulated months each:** naive CPL chaser,
  equal split, qualified-lead optimiser (recent-window cost per qualified
  lead, exploration floor, no panic swings), and an oracle that knows the
  hidden truth (upper bound).

## Headline result (synthetic parameters)

In all three scenarios the naive CPL chaser gets the most leads at the
lowest CPL — and the fewest qualified leads and lowest profit. The
qualified-lead optimiser beats equal split, and the oracle shows roughly
7–9% more profit is available to a policy that knew the truth. That gap is
the headroom a frontier LLM agent would be measured against.

## Honest limitations

- Parameters are synthetic and hand-set, not calibrated on real campaign
  data. No claim about any real advertiser.
- Policies are rule-based, not LLM agents. The fellowship project plugs
  frontier models into this environment via tool calls and grades their
  trajectories, not just final profit.
- 3 scenarios; the proposal targets 60–100 across 5–6 verticals with
  expert review and held-out scenario parameters to prevent grader gaming.

## Attribution note for the application

Domain design and scenario logic reflect Mohammad's performance-marketing
experience; code was built with AI coding assistance (the fellowship itself
provides a Claude Code / LLM tool subscription). Mohammad must review,
understand, and be able to explain and modify this code before describing
it in the application or interviews — and describe the AI assistance
honestly if asked.
