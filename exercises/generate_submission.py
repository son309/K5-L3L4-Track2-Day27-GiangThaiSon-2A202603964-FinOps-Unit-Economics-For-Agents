"""Xuất bằng chứng offline của cả 7 bài; chạy từ bất kỳ thư mục nào.

    python exercises/generate_submission.py
    python exercises/generate_submission.py --plot  # cần requirements-plot.txt
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

from _loader import load_impl

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def save_text(path, text):
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def save_json(path, value):
    save_text(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_cli(script, *args):
    result = subprocess.run(
        [sys.executable, str(ROOT / script), *map(str, args)],
        cwd=ROOT,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode not in (0, 1) or result.stderr:
        raise RuntimeError(f"{script}: exit={result.returncode}\n{result.stderr}")
    return result


def cost_ledger():
    module = load_impl("ex01_unit_economics", "cost_calculator")
    ledger, summaries = [], []
    for name, model, calls, resolved in (
        ("A", "claude-sonnet-5-5", 3, 92),
        ("B", "claude-haiku-5-5", 4, 70),
    ):
        tickets = module.build_scenario(model, calls_per_ticket=calls, resolved_count=resolved)
        rows = [{
            "scenario": name,
            "ticket_id": ticket.ticket_id,
            "resolved_by_agent": ticket.resolved_by_agent,
            "model_cost_usd": sum(module.request_cost(m, usage) for m, usage in ticket.calls),
            "tool_cost_usd": ticket.tool_cost_usd,
            "human_cost_usd": ticket.human_escalation_cost_usd,
            "total_cost_usd": module.ticket_cost(ticket),
        } for ticket in tickets]
        ledger.extend(rows)
        summaries.append({
            "scenario": name,
            "tickets": len(tickets),
            "resolved": resolved,
            "model_cost_usd": sum(row["model_cost_usd"] for row in rows),
            "tool_cost_usd": sum(row["tool_cost_usd"] for row in rows),
            "human_cost_usd": sum(row["human_cost_usd"] for row in rows),
            "total_cost_usd": sum(row["total_cost_usd"] for row in rows),
            "cost_per_resolved": module.cost_per_resolved_ticket(tickets),
        })
    save_csv(RESULTS / "cost_ledger.csv", ledger)
    save_json(RESULTS / "cost_summary.json", summaries)
    lines = [
        "# Cost ledger per resolved ticket",
        "", "Mỗi cấu hình có 100 ticket; human escalation giả định $1.50/ticket không được agent giải quyết.",
        "", "| Cấu hình | Resolved | Model | Tool | Human | Tổng USD | USD/resolved |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        lines.append(
            f"| {row['scenario']} | {row['resolved']} | {row['model_cost_usd']:.4f} | "
            f"{row['tool_cost_usd']:.4f} | {row['human_cost_usd']:.4f} | "
            f"{row['total_cost_usd']:.4f} | {row['cost_per_resolved']:.6f} |"
        )
    lines.extend(["", "Chi tiết từng ticket: [cost_ledger.csv](cost_ledger.csv). Tổng cost gồm cả ticket thất bại; mẫu số chỉ gồm ticket agent giải quyết."])
    save_text(RESULTS / "cost_ledger.md", "\n".join(lines))


def cascade_scenarios():
    module = load_impl("ex03_cascade_pareto", "cascade")
    tickets = module.generate_eval_dataset()
    thresholds = [round(step / 10, 1) for step in range(11)]
    scenarios = []
    for human_cost in (0.0, 1.5):
        baseline = module.large_only(tickets, human_cost_usd=human_cost)
        results = module.sweep(tickets, thresholds, human_cost_usd=human_cost)
        selected = module.choose_threshold(results, min_resolution=0.90)
        scenarios.append({
            "human_cost_usd": human_cost,
            "baseline": baseline,
            "selected": selected,
            "saving_per_resolved": 1 - selected["cost_per_resolved"] / baseline["cost_per_resolved"],
            "frontier_thresholds": [point["threshold"] for point in module.pareto_frontier(results)],
        })
        filename = "pareto.csv" if human_cost == 0 else "results/pareto_human.csv"
        module.write_csv(results, str(ROOT / filename))
    save_json(RESULTS / "cascade_scenarios.json", scenarios)


def cache_and_sampling_metrics():
    trap = load_impl("ex05_semantic_cache_trap", "trap")
    scored = trap.score_pairs(trap.load_pairs())
    save_json(RESULTS / "semantic_cache_metrics.json", {
        "scored_pairs": scored,
        "plain": trap.sweep(scored, [0.80, 0.85, 0.90, 0.95]),
        "guarded": trap.sweep(scored, [0.80, 0.85, 0.90, 0.95], guard=trap.entity_guard),
    })
    sampler = load_impl("ex06_log_sampling", "sampler")
    traces = sampler.generate_traces()
    summary = sampler.summarize(traces)
    summary["must_keep_traces"] = sum(sampler.must_keep_trace(trace) for trace in traces)
    summary["total_traces"] = len(traces)
    summary["log_cost_daily_before"] = sampler.log_cost(1_000_000, 4.0)
    summary["log_cost_daily_after"] = sampler.log_cost(1_000_000 / summary["reduction"], 4.0)
    save_json(RESULTS / "log_sampling_metrics.json", summary)


def gate_report():
    module = load_impl("ex07_cut_gate", "gate")
    data = ROOT / "ex07_cut_gate" / "data"
    baseline = module.load_json(data / "baseline.json")
    slo = module.load_json(data / "slo.json")
    reports, details = [], []
    expected = {
        "cut_cascade_th06.json": [],
        "cut_haiku_only.json": ["eval_below_min", "eval_regression"],
        "cut_scale_to_zero.json": ["latency_p95", "ttft_p95"],
        "cut_prefix_order_id_first.json": ["no_savings"],
    }
    for filename, expected_reasons in expected.items():
        candidate = module.load_json(data / filename)
        passed, reasons = module.validate_cut(baseline, candidate, slo)
        result = run_cli("ex07_cut_gate/gate.py", data / "baseline.json", data / filename)
        expected_exit = 0 if not expected_reasons else 1
        if reasons != expected_reasons or passed != (expected_exit == 0) or result.returncode != expected_exit:
            raise RuntimeError(f"Gate không khớp kết quả mong đợi: {filename}")
        row = {
            "file": filename,
            "name": candidate["name"],
            "eval_score": candidate["eval_score"],
            "cost_per_resolved": candidate["cost_per_resolved"],
            "saving": 1 - candidate["cost_per_resolved"] / baseline["cost_per_resolved"],
            "p95_latency_ms": module.percentile(candidate["latency_ms"], 95),
            "p95_ttft_ms": module.percentile(candidate["ttft_ms"], 95),
            "passed": passed, "reasons": reasons, "exit_code": result.returncode,
        }
        reports.append(row)
        details.extend([f"## {filename}", "", "```text", result.stdout.strip(), f"exit={result.returncode}", "```", ""])
    lines = [
        "# Cut-validation gate: 4 ứng viên", "",
        "Dữ liệu fixture của bài 7; giữ nguyên baseline eval=0.92, cost=$0.00819/resolved.",
        "SLO: eval ≥ 0.90; giảm eval ≤ 0.02; p95 latency ≤ 4,000 ms; p95 TTFT ≤ 800 ms; cost phải giảm.", "",
        "| Ứng viên | Eval | USD/resolved | Tiết kiệm | p95 latency ms | p95 TTFT ms | Gate | Exit |",
        "|---|---:|---:|---:|---:|---:|---|---:|",
    ]
    for row in reports:
        lines.append(
            f"| {row['file']} | {row['eval_score']:.3f} | {row['cost_per_resolved']:.5f} | "
            f"{row['saving']:.2%} | {row['p95_latency_ms']} | {row['p95_ttft_ms']} | "
            f"{'PASS' if row['passed'] else 'FAIL'} | {row['exit_code']} |"
        )
    lines.extend(["", "Ba exit code 1 là kết quả FAIL mong đợi của các phương án không đạt gate.", "", *details])
    save_text(ROOT / "gate_results.md", "\n".join(lines))
    save_json(RESULTS / "gate_results.json", reports)


def plot_pareto():
    # Matplotlib chỉ là dependency cho biểu đồ tuỳ chọn, không cần để làm 7 bài.
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT.parent / ".venv" / "matplotlib-cache"))
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    module = load_impl("ex03_cascade_pareto", "cascade")
    tickets = module.generate_eval_dataset()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    for ax, human_cost in zip(axes, (0.0, 1.5)):
        results = module.sweep(tickets, [round(step / 10, 1) for step in range(11)], human_cost)
        frontier = module.pareto_frontier(results)
        base = module.large_only(tickets, human_cost)
        best = module.choose_threshold(results, 0.90)
        ax.plot([r["cost_per_resolved"] for r in frontier], [r["resolution_rate"] * 100 for r in frontier], "o-", label="Cascade frontier")
        for row in results[3:]:
            ax.annotate(f"{row['threshold']:.1f}", (row["cost_per_resolved"], row["resolution_rate"] * 100), xytext=(4, -12), textcoords="offset points", fontsize=8)
        ax.scatter([base["cost_per_resolved"]], [base["resolution_rate"] * 100], marker="s", label="Sonnet only", zorder=3)
        ax.scatter([best["cost_per_resolved"]], [best["resolution_rate"] * 100], marker="*", s=160, label=f"Selected: {best['threshold']:.1f}", zorder=4)
        ax.axhline(90, color="gray", linestyle="--", label="Eval gate: 90%")
        ax.set(title=f"Human escalation: ${human_cost:.2f}/unresolved", xlabel="Cost per resolved ticket (USD)", ylabel="Resolution rate (%)")
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8, loc="lower right")
    fig.suptitle("Lab 27 - synthetic evaluation, 1,000 tickets, seed=42")
    fig.savefig(RESULTS / "pareto.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="Xuất thêm results/pareto.png bằng matplotlib")
    args = parser.parse_args()
    RESULTS.mkdir(exist_ok=True)
    for script, target in (
        ("ex01_unit_economics/cost_calculator.py", "results/unit_economics.txt"),
        ("ex02_attribution/attribution.py", "showback.md"),
        ("ex03_cascade_pareto/cascade.py", "results/cascade.txt"),
        ("ex04_prompt_caching/caching.py", "results/prompt_caching.txt"),
        ("ex05_semantic_cache_trap/trap.py", "results/semantic_cache.txt"),
        ("ex06_log_sampling/sampler.py", "results/log_sampling.txt"),
    ):
        result = run_cli(script)
        if result.returncode:
            raise RuntimeError(f"{script} thất bại:\n{result.stdout}")
        save_text(ROOT / target, result.stdout)
    cost_ledger()
    attribution = load_impl("ex02_attribution", "attribution")
    save_json(RESULTS / "focus_rows.json", [attribution.to_focus_row(log) for log in attribution.load_spend_logs()])
    cascade_scenarios()
    cache_and_sampling_metrics()
    gate_report()
    if args.plot:
        plot_pareto()
    print("Đã xuất cost ledger, Pareto CSV, showback, cache/sampling metrics và gate của 4 ứng viên.")


if __name__ == "__main__":
    main()
