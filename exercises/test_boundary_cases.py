"""Các biên gate và Pareto bổ sung; giữ nguyên toàn bộ test gốc của đề."""

from _loader import load_impl
from common.paths import data_path

gate = load_impl("ex07_cut_gate", "gate")
cascade = load_impl("ex03_cascade_pareto", "cascade")


def test_gate_accepts_exact_slo_limits_despite_float_subtraction():
    baseline = gate.load_json(data_path("ex07_cut_gate", "baseline.json"))
    slo = gate.load_json(data_path("ex07_cut_gate", "slo.json"))
    candidate = dict(baseline, eval_score=0.90, cost_per_resolved=0.008,
                     latency_ms=[4000] * 20, ttft_ms=[800] * 20)
    assert gate.validate_cut(baseline, candidate, slo) == (True, [])
    candidate["eval_score"] = 0.899999
    assert gate.validate_cut(baseline, candidate, slo) == (
        False, ["eval_below_min", "eval_regression"])


def test_gate_reports_all_failures_in_contract_order():
    baseline = gate.load_json(data_path("ex07_cut_gate", "baseline.json"))
    slo = gate.load_json(data_path("ex07_cut_gate", "slo.json"))
    candidate = dict(baseline, eval_score=0.8, latency_ms=[4001], ttft_ms=[801])
    assert gate.validate_cut(baseline, candidate, slo) == (
        False, ["eval_below_min", "eval_regression", "latency_p95", "ttft_p95", "no_savings"])


def test_pareto_keeps_equal_points_and_threshold_tie_prefers_quality():
    low = {"threshold": 0.4, "resolution_rate": 0.90, "cost_per_resolved": 0.01}
    high = {"threshold": 0.5, "resolution_rate": 0.95, "cost_per_resolved": 0.01}
    equal = dict(high, threshold=0.6)
    assert cascade.pareto_frontier([low, high, equal]) == [high, equal]
    assert cascade.choose_threshold([low, high], 0.90) == high
