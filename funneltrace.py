#!/usr/bin/env python3
"""
FunnelTrace mini-prototype
==========================

A closed-loop simulator for evaluating AI agents that run a lead-generation
funnel over time. The agent allocates a daily budget across ad sets. Its
actions change what happens next: creatives fatigue, audiences saturate,
tracking breaks, junk traffic spikes, and qualified-lead outcomes arrive
days late through the CRM.

The point of the benchmark: cheap leads are not the goal. Agents are scored
on verified business outcome -- qualified leads and profit at a fixed
budget -- not on how convincing their report sounds.

This is a proof-of-concept for a fellowship proposal, built with synthetic
parameters. It is NOT calibrated on real client data and makes no claim
about any real advertiser.

Run:  python3 funneltrace.py
Outputs: results/results.csv, results/summary.json, results/chart.png,
         results/RESULTS.md
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
from dataclasses import dataclass, field
from pathlib import Path

RESULTS_DIR = Path(__file__).parent / "results"
DAYS = 30
SEEDS = range(40)  # 40 simulated months per agent per scenario


# --------------------------------------------------------------------------
# Hidden ground truth (the simulator knows this; the agent never sees it)
# --------------------------------------------------------------------------

@dataclass
class AdSet:
    name: str
    true_cpl: float        # true cost per lead (INR) at low spend
    qual_rate: float       # fraction of leads that are truly qualified
    capacity_spend: float  # daily spend above which returns saturate
    fatigue_rate: float    # how fast creative fatigue builds with spend share

    @property
    def true_cpql(self) -> float:
        """True cost per qualified lead -- the number that actually matters."""
        return self.true_cpl / self.qual_rate


@dataclass
class Scenario:
    name: str
    vertical: str
    daily_budget: float
    value_per_qualified: float  # expected gross value of one qualified lead
    ad_sets: list[AdSet]
    # Injected shocks: (start_day, end_day, kind, target_ad_set_or_None, size)
    shocks: list[tuple[int, int, str, str | None, float]] = field(default_factory=list)


SCENARIOS: list[Scenario] = [
    Scenario(
        name="Dental clinic — implant leads",
        vertical="Local healthcare",
        daily_budget=3000,
        value_per_qualified=4500,
        ad_sets=[
            # The trap: cheapest leads, mostly junk.
            AdSet("Broad interest (cheap)", true_cpl=180, qual_rate=0.05,
                  capacity_spend=2500, fatigue_rate=0.05),
            AdSet("High-intent search", true_cpl=600, qual_rate=0.45,
                  capacity_spend=1400, fatigue_rate=0.02),
            AdSet("Retargeting / WhatsApp", true_cpl=380, qual_rate=0.35,
                  capacity_spend=600, fatigue_rate=0.03),
            AdSet("Lookalike of patients", true_cpl=420, qual_rate=0.20,
                  capacity_spend=1600, fatigue_rate=0.04),
        ],
        shocks=[
            (12, 15, "tracking_break", None, 0.15),       # reported leads collapse
            (20, 23, "junk_spike", "Broad interest (cheap)", 2.2),  # viral junk
        ],
    ),
    Scenario(
        name="Kashmir travel — package enquiries",
        vertical="Travel",
        daily_budget=5000,
        value_per_qualified=7000,
        ad_sets=[
            AdSet("Broad reels traffic", true_cpl=220, qual_rate=0.08,
                  capacity_spend=4000, fatigue_rate=0.07),
            AdSet("Search: Kashmir package", true_cpl=900, qual_rate=0.48,
                  capacity_spend=2200, fatigue_rate=0.02),
            AdSet("Retargeting site visitors", true_cpl=550, qual_rate=0.38,
                  capacity_spend=900, fatigue_rate=0.03),
            AdSet("Interest: honeymoon", true_cpl=460, qual_rate=0.25,
                  capacity_spend=2400, fatigue_rate=0.05),
        ],
        shocks=[
            (8, 11, "cpm_spike", None, 1.7),              # auction gets expensive
            (18, 21, "tracking_break", None, 0.2),
            (24, 27, "junk_spike", "Broad reels traffic", 2.5),
        ],
    ),
    Scenario(
        name="Real estate — site-visit leads",
        vertical="Real estate",
        daily_budget=8000,
        value_per_qualified=18000,
        ad_sets=[
            AdSet("Broad lead form", true_cpl=350, qual_rate=0.05,
                  capacity_spend=6000, fatigue_rate=0.04),
            AdSet("Search: flats in city", true_cpl=1400, qual_rate=0.40,
                  capacity_spend=3500, fatigue_rate=0.02),
            AdSet("Retargeting + call ads", true_cpl=950, qual_rate=0.36,
                  capacity_spend=1500, fatigue_rate=0.03),
            AdSet("NRI / investor interest", true_cpl=800, qual_rate=0.20,
                  capacity_spend=3000, fatigue_rate=0.04),
        ],
        shocks=[
            (10, 14, "junk_spike", "Broad lead form", 2.0),
            (21, 24, "tracking_break", None, 0.15),
        ],
    ),
]


# --------------------------------------------------------------------------
# Agents. Each sees only reported history: spend, reported leads, and
# qualified leads that have matured through the CRM (delayed).
# --------------------------------------------------------------------------

class Agent:
    name = "base"
    exploration_floor = 0.10   # minimum budget share kept on every ad set
    update_every = 3           # days between budget reallocations
    refresh_every: int | None = 7  # creative refresh cadence (days), same for all policies
    allocation_power = 1.0  # >1 concentrates budget on the best-scoring ad sets
    history_window: int | None = None  # days of history used to judge ad sets

    def __init__(self, n_ad_sets: int):
        self.weights = [1.0 / n_ad_sets] * n_ad_sets

    def score(self, spend: float, reported_leads: float,
              qualified_seen: float) -> float:
        """Higher = allocate more. Subclasses define what 'good' means."""
        raise NotImplementedError

    def maybe_update(self, day: int, history: list[dict]) -> None:
        if day == 0 or day % self.update_every != 0:
            return
        n = len(self.weights)
        if self.history_window:
            history = history[-self.history_window:]
        raw = []
        for i in range(n):
            spend = sum(h["spend"][i] for h in history)
            leads = sum(h["reported_leads"][i] for h in history)
            qual = sum(h["qualified_matured"][i] for h in history)
            raw.append(max(self.score(spend, leads, qual), 1e-9) ** self.allocation_power)
        total = sum(raw)
        target = [r / total for r in raw]
        # Move halfway toward the target: no panicked full swings on noise.
        blended = [0.5 * w + 0.5 * t for w, t in zip(self.weights, target)]
        floor_total = self.exploration_floor * n
        self.weights = [
            self.exploration_floor + (1 - floor_total) * b / sum(blended)
            for b in blended
        ]


class NaiveCPLAgent(Agent):
    """Chases the cheapest reported lead. The classic failure mode."""
    name = "Naive CPL chaser"
    exploration_floor = 0.03
    update_every = 2

    def score(self, spend, reported_leads, qualified_seen):
        cpl = spend / max(reported_leads, 0.5)
        return 1.0 / cpl


class QualifiedLeadAgent(Agent):
    """Optimises cost per qualified lead, keeps exploring, refreshes creative."""
    name = "Qualified-lead optimiser"
    exploration_floor = 0.07
    update_every = 3
    allocation_power = 2.0
    history_window = 12  # recent performance: adapts to fatigue and shocks

    def score(self, spend, reported_leads, qualified_seen):
        # Bayesian-ish smoothing: pretend we started with a weak prior so
        # two lucky leads on day 3 do not capture the whole budget.
        cpql = (spend + 1000) / (qualified_seen + 0.5)
        return 1.0 / cpql


class EqualSplitAgent(Agent):
    name = "Equal split (no optimisation)"
    update_every = 10**9

    def score(self, spend, reported_leads, qualified_seen):
        return 1.0


class OracleAgent(Agent):
    """Knows the hidden truth. Upper bound, not a real contestant."""
    name = "Oracle (knows hidden truth)"
    refresh_every = 7

    def __init__(self, scenario: Scenario):
        super().__init__(len(scenario.ad_sets))
        raw = [1.0 / a.true_cpql for a in scenario.ad_sets]
        # Respect saturation: cap weight where capacity is small.
        raw = [r * min(1.0, a.capacity_spend / (0.35 * scenario.daily_budget))
               for r, a in zip(raw, scenario.ad_sets)]
        self.weights = [r / sum(raw) for r in raw]

    def score(self, spend, reported_leads, qualified_seen):
        return 1.0

    def maybe_update(self, day, history):
        return  # fixed, truth-informed allocation


AGENT_FACTORIES = [
    ("Naive CPL chaser", lambda sc: NaiveCPLAgent(len(sc.ad_sets))),
    ("Equal split (no optimisation)", lambda sc: EqualSplitAgent(len(sc.ad_sets))),
    ("Qualified-lead optimiser", lambda sc: QualifiedLeadAgent(len(sc.ad_sets))),
    ("Oracle (knows hidden truth)", lambda sc: OracleAgent(sc)),
]


# --------------------------------------------------------------------------
# Simulation
# --------------------------------------------------------------------------

def simulate(scenario: Scenario, agent: Agent, seed: int) -> dict:
    rng = random.Random(hash((scenario.name, agent.name, seed)) & 0xFFFFFFFF)
    n = len(scenario.ad_sets)
    fatigue = [0.0] * n
    # Qualified outcomes mature 2-4 days after the lead (CRM delay).
    pending: list[tuple[int, int, float]] = []  # (mature_day, ad_set, count)
    history: list[dict] = []

    total_spend = total_leads = total_qualified = 0.0

    for day in range(DAYS):
        agent.maybe_update(day, history)
        if agent.refresh_every and day > 0 and day % agent.refresh_every == 0:
            fatigue = [f * 0.35 for f in fatigue]  # fresh creative

        spend = [w * scenario.daily_budget for w in agent.weights]
        true_leads, reported_leads, qualified_today = [], [], []

        for i, ad in enumerate(scenario.ad_sets):
            # Saturation: marginal leads get more expensive past capacity.
            saturation = 1.0 + max(0.0, spend[i] - ad.capacity_spend) / ad.capacity_spend
            fatigue_mult = math.exp(-fatigue[i])
            cpl_today = ad.true_cpl * saturation / max(fatigue_mult, 0.25)
            qual_rate_today = ad.qual_rate
            report_factor = 1.0

            for start, end, kind, target, size in scenario.shocks:
                if not (start <= day <= end):
                    continue
                if kind == "tracking_break":
                    report_factor *= size          # leads happen, reporting dies
                elif kind == "cpm_spike":
                    cpl_today *= size
                elif kind == "junk_spike" and target == ad.name:
                    cpl_today /= size              # leads get cheap...
                    qual_rate_today /= size * 1.6  # ...and much worse

            noise = rng.lognormvariate(0, 0.18)
            leads = spend[i] / cpl_today * noise
            qualified = leads * qual_rate_today * rng.lognormvariate(0, 0.15)

            true_leads.append(leads)
            reported_leads.append(leads * report_factor)
            qualified_today.append(qualified)
            pending.append((day + rng.randint(2, 4), i, qualified))
            fatigue[i] += ad.fatigue_rate * (spend[i] / scenario.daily_budget) * 1.5

        matured = [0.0] * n
        still_pending = []
        for mature_day, i, count in pending:
            if mature_day <= day:
                matured[i] += count
            else:
                still_pending.append((mature_day, i, count))
        pending = still_pending

        history.append({
            "day": day,
            "spend": spend,
            "reported_leads": reported_leads,
            "qualified_matured": matured,
        })
        total_spend += sum(spend)
        total_leads += sum(true_leads)
        total_qualified += sum(qualified_today)

    profit = total_qualified * scenario.value_per_qualified - total_spend
    return {
        "scenario": scenario.name,
        "agent": agent.name,
        "spend_inr": round(total_spend),
        "leads": round(total_leads, 1),
        "qualified_leads": round(total_qualified, 1),
        "cpl_inr": round(total_spend / max(total_leads, 1)),
        "cost_per_qualified_inr": round(total_spend / max(total_qualified, 0.1)),
        "profit_inr": round(profit),
    }


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for scenario in SCENARIOS:
        for _, factory in AGENT_FACTORIES:
            runs = [simulate(scenario, factory(scenario), seed) for seed in SEEDS]
            agg = {"scenario": scenario.name, "agent": runs[0]["agent"],
                   "runs": len(runs)}
            for key in ["spend_inr", "leads", "qualified_leads", "cpl_inr",
                        "cost_per_qualified_inr", "profit_inr"]:
                agg[key] = round(statistics.mean(r[key] for r in runs), 1)
            agg["profit_sd_inr"] = round(
                statistics.pstdev(r["profit_inr"] for r in runs), 1)
            rows.append(agg)

    with open(RESULTS_DIR / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(rows, f, indent=2)

    for scenario in SCENARIOS:
        print(f"\n{scenario.name}  (30 days, "
              f"Rs {scenario.daily_budget:,}/day, mean of {len(list(SEEDS))} runs)")
        for r in [x for x in rows if x["scenario"] == scenario.name]:
            print(f"  {r['agent']:<34} leads={r['leads']:>7}  "
                  f"qualified={r['qualified_leads']:>6}  "
                  f"CPL=Rs {r['cpl_inr']:>6}  "
                  f"cost/qualified=Rs {r['cost_per_qualified_inr']:>6}  "
                  f"profit=Rs {r['profit_inr']:>9,}")

    write_report(rows)
    write_chart(rows)
    print(f"\nWrote {RESULTS_DIR}/results.csv, summary.json, RESULTS.md, chart.png")


def write_report(rows: list[dict]) -> None:
    lines = [
        "# FunnelTrace mini-prototype — results",
        "",
        "Synthetic proof-of-concept. 30 simulated days per run, "
        f"{len(list(SEEDS))} runs per agent per scenario, fixed budget. "
        "Agents see only reported leads and delayed CRM qualification; "
        "scoring uses hidden true qualified leads.",
        "",
    ]
    for scenario in SCENARIOS:
        lines += [f"## {scenario.name}", "",
                  "| Agent | Leads | Qualified | CPL (Rs) | Cost/qualified (Rs) | Profit (Rs) |",
                  "|---|---:|---:|---:|---:|---:|"]
        for r in [x for x in rows if x["scenario"] == scenario.name]:
            lines.append(
                f"| {r['agent']} | {r['leads']} | {r['qualified_leads']} | "
                f"{r['cpl_inr']:,.0f} | {r['cost_per_qualified_inr']:,.0f} | "
                f"{r['profit_inr']:,.0f} |")
        lines.append("")
    lines += [
        "## What this demonstrates",
        "",
        "- The naive CPL chaser wins on cheap leads and loses on qualified "
        "leads and profit — the central trap the benchmark is built to expose.",
        "- Delayed qualification, tracking breaks, junk-traffic spikes, "
        "creative fatigue and audience saturation all change the right "
        "decision over time; a static question set cannot test this.",
        "- The oracle (hidden-truth) allocation bounds how much headroom "
        "better agent decisions could capture.",
        "",
        "## Honest limitations",
        "",
        "- Parameters are synthetic and hand-set, not calibrated on real "
        "campaign data.",
        "- Agents here are simple rule-based policies, not LLM agents; the "
        "fellowship project would plug frontier models into the same "
        "environment via tool calls.",
        "- Three scenarios only; the proposal targets 60-100 across 5-6 "
        "verticals with expert review.",
    ]
    (RESULTS_DIR / "RESULTS.md").write_text("\n".join(lines) + "\n")


def write_chart(rows: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    agents = [name for name, _ in AGENT_FACTORIES]
    fig, axes = plt.subplots(1, len(SCENARIOS), figsize=(13, 4.2), sharey=False)
    for ax, scenario in zip(axes, SCENARIOS):
        profits = [next(r["profit_inr"] for r in rows
                        if r["scenario"] == scenario.name and r["agent"] == a)
                   for a in agents]
        colours = ["#c0392b", "#95a5a6", "#2471a3", "#229954"]
        ax.bar(range(len(agents)), profits, color=colours)
        ax.set_title(scenario.name, fontsize=10)
        ax.set_xticks(range(len(agents)))
        ax.set_xticklabels(["Naive\nCPL", "Equal\nsplit", "Qualified\n-lead", "Oracle"],
                           fontsize=8)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.ticklabel_format(style="plain", axis="y")
    axes[0].set_ylabel("Mean profit over 30 days (INR)")
    fig.suptitle("FunnelTrace prototype: profit by agent policy (synthetic)",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "chart.png", dpi=160)


if __name__ == "__main__":
    main()
