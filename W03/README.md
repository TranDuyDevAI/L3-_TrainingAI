# W03 · Trợ lý phân luồng log XRayAI trên máy cá nhân

[CLI](app.py) · [Lượt chạy thật](demo.json) · [Tests](test_app.py) · [Routing](../W01/) · [Đánh giá](../W02/) · [Điều kiện vận hành](../W04/)

Bản thử local-v1 cho kỹ sư theo dõi training. Chủ sở hữu đề xuất TranDuyDevAI. Chỉ xử lý từng dòng log kỹ thuật đã khử định danh. Không nhập ảnh, hồ sơ, khóa hoặc thông tin bệnh nhân. Không sửa dữ liệu hay chạy train. Dùng Python 3.13, Ollama local và đúng digest Qwen3 4B đã ghi trong P02/round4 (tệp P02/xray/round4.json). Gemma chỉ cần cho --dual. Chạy từ gốc repo.

~~~powershell
'CUDA out of memory at step 45' | python -B -m W03.app
python -B -m W03.app --report
python -B -m unittest W01.test_router W02.test_evaluate W03.test_app
~~~

Demo nhận MEMORY và đề nghị kiểm tra GPU, 385 token trong 926 ms. Đối chiếu citation bằng SHA-256 của dòng UTF-8 không gồm xuống dòng. Kết quả chỉ mang tính gợi ý. Xuất hiện từ khóa chưa chứng minh log đúng nghĩa.

## Runbook

- SQLite tại data/workflow/runs.sqlite lưu kết quả mới nhất theo hash phiên bản, chế độ và đầu vào. Không lưu log thô trong DB. Kiểm tra status, trace, digest, thời gian và token bằng --report. Chỉ chạy một tác vụ tại một thời điểm.
- review chuyển kỹ sư xem lại. dead_letter là hàng đợi lỗi logic trong SQLite. Kiểm tra model và Ollama, sửa nguyên nhân rồi gửi lại cùng dòng với --replay. Chỉ thực hiện lại ca lỗi. Không lặp lại tác vụ đã thành công. Giữ đầu vào ở nguồn tin cậy để có thể replay. Tăng mã local-v1 khi đổi bản để tránh cache cũ.
- Tối đa ba lần thử lại lỗi tạm thời với backoff và jitter. Worker có giới hạn 60 giây. Hết hạn ngắt worker, không đảm bảo Ollama ngừng ngay yêu cầu đã nhận. Không tự chạy lại toàn workflow.
- Dừng nhận việc mới bằng cách tạo file trống data/workflow/STOP sau khi thư mục tồn tại. Đợi việc đang chạy kết thúc. Đổi tên STOP để mở lại. Đây là kiểm soát CLI, không phải sandbox.
- Nếu --dual suy giảm, bỏ cờ để quay về Qwen đơn. Nếu bản phát hành lỗi, giữ STOP, chuyển sang bản Git đã duyệt trong checkout riêng, chạy bộ test và demo trước khi mở lại. Bản đầu chưa có release production trước đó nên phương án dự phòng là phân loại thủ công.
- Mục tiêu thử nghiệm đề xuất là p95 dưới 10 giây, trung bình dưới 600 token/tác vụ và 99% yêu cầu có phản hồi hợp lệ. Chưa có dữ liệu dài hạn để xác nhận. Rà soát toàn bộ ca review và lấy mẫu 10% ca done, ghi phản hồi bằng trace ID và nhãn chuẩn. Đề xuất điều tra khi tỷ lệ đúng giảm trên 5 điểm phần trăm trên cùng tập chuẩn. Chưa tự động cảnh báo.


## local-v2 · Research assistant HTTP release

**Mục tiêu W03:** kết nối GenAI vào luồng thật của XRayAI, có monitoring, feedback, runbook, model pin, rollback, security review và E2E. Giữ local-v1 ở trên làm CLI fallback; local-v2 cung cấp API loopback, ba task (triage log, preflight, RAG knowledge) trên code W01, H01/H02, R01/R02. Không đổi training model hay dataset.

[HTTP service](service.py) · [E2E runner](e2e.py) · [E2E evidence](e2e.json) · [Integration tests](test_service.py) · [Evaluation](../R02/) · [Full tests](../G9/test-results.txt).

### Run từ gốc repo (Windows PowerShell)
```powershell
python -m pip install -r W03/requirements-workflow.txt
python -B -m W03.e2e
$env:XRAY_WORKFLOW_TOKEN = [guid]::NewGuid().ToString('N')
# Smoke offline: reference, không inference
python -B -m W03.service --backend reference
# Hoặc kết thúc server reference, đảm bảo Ollama đúng pin rồi:
# python -B -m W03.service --backend ollama
```
Ở terminal server, token nằm trong môi trường; chỉ cung cấp nó cho client operator đáng tin, không copy vào Git. Từ terminal khác đặt cùng secret bằng cơ chế an toàn rồi dùng:
```powershell
$hdr = @{ Authorization = "Bearer $env:XRAY_WORKFLOW_TOKEN" }
$base = 'http://127.0.0.1:8765'
Invoke-RestMethod "$base/health" -Headers $hdr
$body = @{ task='preflight'; audit=@{ pretrained=$false; patient_overlap=0; num_outputs=14 } } | ConvertTo-Json -Depth 4
$r = Invoke-RestMethod "$base/assist" -Method Post -Headers $hdr -Body $body -ContentType 'application/json'
$r
Invoke-RestMethod "$base/metrics" -Headers $hdr
# Operator review: sau khi kiểm kết quả thực, chọn correct/incorrect/unclear
# Invoke-RestMethod "$base/feedback" -Method Post -Headers $hdr -Body (@{trace=$r.trace;rating='correct'} | ConvertTo-Json) -ContentType 'application/json'
```
Các payload khác: `{"task":"knowledge","question":"AUTO_320 plateau dừng sau bao nhiêu vòng?"}`, `{"task":"triage","log":"CUDA out of memory"}`. Chỉ gửi aggregate audit hoặc log đã khử định danh, tuyệt đối không gửi ảnh bệnh nhân. READY là kết quả kiểm audit, không chạy train.

### Production-readiness checklist (local release, chưa production approved)
- Owner proposed: TranDuyDevAI quản lý repo và vận hành local; xác nhận chính thức còn thiếu. Địa chỉ chạy: loopback, không public deploy. Qwen3:4b digest lấy từ P02/xray/round4.json; fail closed nếu mismatch. Reference backend không mô hình.
- Monitoring: /health, /metrics, trace/feedback SQLite data/workflow_v2/service.sqlite. p95, valid response, token proxy và unknown usage riêng. SLO đề xuất p95 ≤10s, avg ≤600 measured tokens, valid ≥99%; smoke gồm intentional blocked/disabled nên valid rate 75%, **không** đạt SLO production. Feedback test chỉ synthetic; không phải người dùng thật. Không quy tiền khi chưa đo điện/giá.
- Kill switch: tạo data/workflow_v2/STOP (chặn request mới, có thể chờ request đang chạy). Giữ STOP khi sửa lỗi, kiểm metrics/trace; chỉ bỏ STOP sau approval. Nếu v2 lỗi thì stop process và chuyển bản checkout Git đã duyệt hoặc CLI local-v1, không reset repo của user. Không rollback tự động model weights. Manual fallback: phân luồng log và audit thủ công.
- Rollback rehearsal: smoke tạo STOP, restart giữ disabled, đổi tên STOP.off, health accepting; persistence xác nhận. Rollback version cần operator diễn tập trên clone khác trước duyệt. Tách service khỏi training đang chạy, không dùng GPU tự động.
- Security review sơ bộ: chỉ 127.0.0.1, bearer token env, JSON 4 KiB strict, cap question/log, allowlist, permissions, no patient data, no raw input DB (hash log và trích nguồn được phê duyệt), no shell/tool tự do, source hash, model digest. Không phải pentest, chưa có RBAC, TLS, OS sandbox, kiểm PHI tự động, retention/rotation do operator quản lý. Không expose service ra LAN/public. Cần review security/stack, alert, real human ratings và live model run trước production.

## Diễn tập vận hành bổ sung
`python -B -m W04.rehearsal` thực hiện HTTP local với thư mục tạm, STOP, restart, đổi bearer token (token cũ bị từ chối), kiểm trace tồn tại và reopen dưới chế độ reference. [Bằng chứng](../W04/rehearsal.json) và [test](../W04/test_rehearsal.py). Phương án fallback khi model lỗi là chuyển reference chỉ đọc với citation hoặc review thủ công, không chạy training. Không phải diễn tập đổi Git revision production. Để rollback code trên máy Duy: giữ STOP, dừng service; dùng worktree sạch riêng với commit đã xác minh, không reset checkout training, chạy test, rồi mới restart sau quyết định của owner. Không tự hạ pin hoặc sửa checkpoint.
