# Cut-validation gate: 4 ứng viên

Dữ liệu fixture của bài 7; giữ nguyên baseline eval=0.92, cost=$0.00819/resolved.
SLO: eval ≥ 0.90; giảm eval ≤ 0.02; p95 latency ≤ 4,000 ms; p95 TTFT ≤ 800 ms; cost phải giảm.

| Ứng viên | Eval | USD/resolved | Tiết kiệm | p95 latency ms | p95 TTFT ms | Gate | Exit |
|---|---:|---:|---:|---:|---:|---|---:|
| cut_cascade_th06.json | 0.905 | 0.00199 | 75.70% | 3900 | 700 | PASS | 0 |
| cut_haiku_only.json | 0.818 | 0.00049 | 94.02% | 1900 | 300 | FAIL | 1 |
| cut_scale_to_zero.json | 0.920 | 0.00680 | 16.97% | 9400 | 8900 | FAIL | 1 |
| cut_prefix_order_id_first.json | 0.920 | 0.00910 | -11.11% | 3350 | 560 | FAIL | 1 |

Ba exit code 1 là kết quả FAIL mong đợi của các phương án không đạt gate.

## cut_cascade_th06.json

```text
Ứng viên: cascade Haiku → Sonnet, ngưỡng 0.6
  eval 0.905 (baseline 0.920) | p95 latency 3900 ms | p95 TTFT 700 ms | cost thay đổi -76%
  => PASS
exit=0
```

## cut_haiku_only.json

```text
Ứng viên: 100% Haiku 5.5
  eval 0.818 (baseline 0.920) | p95 latency 1900 ms | p95 TTFT 300 ms | cost thay đổi -94%
  - FAIL [eval_below_min] eval score dưới ngưỡng tối thiểu
  - FAIL [eval_regression] eval score giảm quá mức cho phép so với baseline
exit=1
```

## cut_scale_to_zero.json

```text
Ứng viên: self-hosted, scale-to-zero ban đêm
  eval 0.920 (baseline 0.920) | p95 latency 9400 ms | p95 TTFT 8900 ms | cost thay đổi -17%
  - FAIL [latency_p95] p95 latency vượt SLO
  - FAIL [ttft_p95] p95 time-to-first-token vượt SLO
exit=1
```

## cut_prefix_order_id_first.json

```text
Ứng viên: bật prompt cache nhưng đặt order ID lên đầu prompt
  eval 0.920 (baseline 0.920) | p95 latency 3350 ms | p95 TTFT 560 ms | cost thay đổi +11%
  - FAIL [no_savings] cost per resolved ticket không giảm
exit=1
```
