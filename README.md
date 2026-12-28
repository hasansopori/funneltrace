# FunnelTrace (mini-prototype)

A small closed-loop simulator for one question I keep running into in performance marketing: if an AI agent ran a lead-generation funnel for a month, would it make money, or would it chase cheap leads and waste the budget?

The agent allocates a fixed daily budget across ad sets for 30 simulated days. It sees reported leads quickly, but whether a lead is actually qualified only shows up 2–4 days later, after follow-up. It is graded on qualified leads and profit, not on cost per lead.

## Run it

```bash
python3 funneltrace.py
python3 -m pytest test_funneltrace.py   # or run the test file directly
```

Outputs land in `results/`: `RESULTS.md`, `results.csv`, `summary.json`, and `chart.png`.

## What's inside

- 3 scenarios (dental clinic, Kashmir travel, real estate), each with 4 ad sets, a fixed daily budget, and hidden true cost-per-lead and qualification rates that the agent never sees.
- The trap: the cheapest ad set produces mostly junk leads. Optimising reported CPL wins on lead volume and loses on qualified leads and profit.
- Things that go wrong in real accounts: qualified outcomes mature late (CRM/WhatsApp follow-up), tracking breaks so reporting collapses while real leads continue, junk-traffic spikes make leads cheaper and worse, CPM spikes, creative fatigue, and small audiences saturate past a capacity spend.
- 4 policies compared over 40 simulated months each: a naive CPL chaser, equal split, a qualified-lead optimiser (recent-window cost per qualified lead, an exploration floor, no panic swings), and an oracle that knows the hidden truth and acts as an upper bound.

## Headline result

Parameters are synthetic, so treat this as a proof of concept, not a claim about any real advertiser. In all three scenarios the naive CPL chaser got the most leads at the lowest CPL, and the fewest qualified leads and lowest profit. The qualified-lead optimiser beat equal split, and the oracle showed roughly 7–9% more profit available to a policy that knew the truth. That gap is the headroom a frontier LLM agent would be measured against.

Dental clinic example, mean of 40 runs: naive got 316 leads at ₹285 CPL, 45 qualified, ₹114k profit. The optimiser got 232 leads at ₹388 CPL, 50 qualified, ₹135k profit. Oracle: ₹148k profit.

## Limitations, honestly

- Parameters are synthetic and hand-set, not calibrated on real campaign data.
- The policies are rule-based, not LLM agents. The next step is plugging frontier models into this environment through tool calls and grading their trajectories, not just final profit.
- Only 3 scenarios. A full version would need 60–100 across several verticals, expert-reviewed, with held-out parameter ranges so agents can't memorise the grader.

## About me and this code

I'm Mohammad Hasan, a performance marketer (MBA, Marketing & IT) from Srinagar. The scenario design and failure modes here come from lead-generation campaigns I've run on Meta and Google Ads. I don't have a coding background yet and I'm learning Python, so this code was built with AI coding assistance. I'd rather say that plainly than pretend otherwise.

This prototype supports my proposal for the Halluminate Research Fellowship: turning FunnelTrace into a proper benchmark and RL environment for lead-generation agents.
