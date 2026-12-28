"""Smoke tests: python3 -m pytest test_funneltrace.py  (or run directly)."""
from funneltrace import SCENARIOS, NaiveCPLAgent, OracleAgent, simulate


def test_deterministic_for_same_seed():
    sc = SCENARIOS[0]
    a = simulate(sc, NaiveCPLAgent(len(sc.ad_sets)), seed=7)
    b = simulate(sc, NaiveCPLAgent(len(sc.ad_sets)), seed=7)
    assert a == b


def test_oracle_beats_naive_on_qualified_leads():
    for sc in SCENARIOS:
        naive = [simulate(sc, NaiveCPLAgent(len(sc.ad_sets)), s) for s in range(20)]
        oracle = [simulate(sc, OracleAgent(sc), s) for s in range(20)]
        assert (sum(r["qualified_leads"] for r in oracle)
                > sum(r["qualified_leads"] for r in naive))


if __name__ == "__main__":
    test_deterministic_for_same_seed()
    test_oracle_beats_naive_on_qualified_leads()
    print("All tests passed.")
