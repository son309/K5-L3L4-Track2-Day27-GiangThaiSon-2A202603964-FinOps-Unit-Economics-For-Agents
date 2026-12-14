# Bài nộp Lab 27

Giang Thái Sơn · 2A202603964 · ngày 14/12/2026.

Đã hoàn thành 7 bài offline và toàn bộ câu hỏi bắt buộc trong [ANSWERS.md](ANSWERS.md).
Giá model và dịch vụ là tham số trong đề; kết quả không phải số đo production hay giá provider hiện hành.

| Deliverable | File |
|---|---|
| Cost ledger per resolved ticket | [Bảng tổng hợp](results/cost_ledger.md), [200 ticket CSV](results/cost_ledger.csv), [JSON](results/cost_summary.json) |
| Router Pareto | [pareto.csv](pareto.csv), [kịch bản human=$1.50](results/pareto_human.csv), [so sánh baseline](results/cascade_scenarios.json), [biểu đồ](results/pareto.png) |
| Showback Markdown | [showback.md](showback.md), [FOCUS rút gọn](results/focus_rows.json) |
| Cut-validation gate | [gate_results.md](gate_results.md), [JSON gồm exit code](results/gate_results.json), [script](ex07_cut_gate/gate.py) |
| Output bài 1, 3, 4, 5, 6 | [unit economics](results/unit_economics.txt), [cascade](results/cascade.txt), [prompt caching](results/prompt_caching.txt), [semantic cache](results/semantic_cache.txt), [log sampling](results/log_sampling.txt) |
| Metrics chi tiết | [Semantic cache](results/semantic_cache_metrics.json), [log sampling](results/log_sampling_metrics.json) |
| Kiểm tra | [Kết quả pytest](results/pytest.txt), [test biên bổ sung](test_boundary_cases.py), [phiên bản môi trường](results/environment.txt) |

Kết quả kiểm tra: **58 test pass**, gồm 55 test gốc giữ nguyên và 3 test bổ sung cho biên SLO, thứ tự mã lỗi và Pareto/tie-break. Môi trường ảo độc lập: Python 3.13.2, pytest 9.2.0, numpy 2.5.5, matplotlib 3.11.2; `pip check` không phát hiện dependency hỏng. Hai demo offline ở thư mục gốc cũng chạy thành công. Đã chạy generator với cwd là `.venv/` để kiểm tra việc tự xác định đường dẫn.

## Chạy lại bằng PowerShell từ thư mục gốc repo

```powershell
python -m venv .venv
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m pip install -r exercises/requirements.txt
.\.venv\Scripts\python.exe -m pytest exercises -q
.\.venv\Scripts\python.exe exercises/generate_submission.py
```

Muốn xuất lại biểu đồ tuỳ chọn:

```powershell
.\.venv\Scripts\python.exe -m pip install -r exercises/requirements-plot.txt
.\.venv\Scripts\python.exe exercises/generate_submission.py --plot
```

Generator chạy sáu demo bằng subprocess, xuất cost ledger/CSV/JSON UTF-8, chạy thật CLI gate cho cả bốn ứng viên và kiểm exit code cùng mã lỗi mong đợi. Lỗi sinh artifact hoặc sai kết quả gate sẽ làm generator thất bại; ba candidate bị gate loại là kết quả đúng của đề. Script tự xác định đường dẫn nên cũng chạy được khi cwd không phải repo.

## Kết quả chính

- Bài 1: Sonnet $0.165217/resolved; Haiku $0.648571/resolved khi phí human là $1.50; model rẻ per call chưa chắc rẻ per ticket.
- Bài 3: gate tối thiểu 90% chọn 0.6, tiết kiệm 75.64% cost/resolved. Với human=$1.50 chọn 1.0 trong nhóm cascade, nhưng Sonnet-only vẫn rẻ hơn.
- Bài 4: cache hit 80% giảm $64,200 xuống $30,120/tháng theo quy mô giả định.
- Bài 5: threshold 0.85 có 7/8 hit sai (87.5%); entity guard còn 1 hit và 0 false hit trên tập mẫu.
- Bài 6: 50,000 log còn 8,538 (giảm 5.856×), giữ 98/98 ERROR.
- Bài 7: cascade PASS/exit=0; Haiku-only, scale-to-zero và order-ID-first FAIL/exit=1 vì các lý do trong báo cáo.

Baseline bài 3 (98.3%) và baseline fixture bài 7 (92.0%) thuộc hai kịch bản khác nhau. Không dùng kết quả PASS của fixture làm bằng chứng router bài 3 đạt giới hạn regression 2 điểm phần trăm trên dữ liệu production.

Đã xuất biểu đồ Pareto. Hai thí nghiệm tuỳ chọn llama.cpp và Gemini embedding thật chưa chạy; lý do và cách đo được nêu ở câu 4 bài 4/5. Toàn bộ phần bắt buộc chạy offline, không dùng API trả phí.
