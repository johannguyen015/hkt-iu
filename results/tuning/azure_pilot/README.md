# Azure self-hosted benchmark pilot

Ngày kiểm tra: 2026-12-17 (Asia/Saigon). Branch local: `codex/azure-benchmark-pilot`, từ commit `e759fdda8b40550e28b2d1c938e0d845638e63d5`.

## Quyết định

**NO-GO cho pilot và fleet.** Compute qua preflight quota và SKU. Hai điều kiện triển khai còn thiếu: số dư Azure for Students đã được xác minh cùng cơ chế giới hạn chi phí, và một nơi đăng ký runner mà GitHub có thể giới hạn chỉ cho workflow benchmark tin cậy.

| Hạng mục | Kết quả |
| --- | --- |
| Preflight Azure và GitHub | Hoàn thành các kiểm tra đọc. Số dư tín dụng chưa xác minh. |
| Azure VM và runner | Dừng trước khi cấp phát hoặc đăng ký. |
| Workflow integration | Chưa sửa workflow. Điểm tích hợp và điều kiện để mở Azure backend được ghi bên dưới. |
| Calibration | Đã chốt 50 input và xác minh 100 kết quả đối chứng GitHub-hosted. Smoke và lượt Azure chưa chạy. |
| Paired comparison giữa hai môi trường | Chưa có dữ liệu Azure để tính chênh lệch, uncertainty hoặc kết luận tương đương. |
| Chi phí, scaling và cleanup | Đã lập dự toán, kế hoạch mở rộng và kiểm tra sau preflight. |

## Preflight

- ARM xác thực thành công trên `Azure for Students`, subscription `519c4963-3031-432e-9544-7abe2b600614`, trạng thái `Enabled`, spending limit `On`, provider `Microsoft.Compute` là `Registered`.
- `malaysiawest` có 0/6 Total Regional vCPUs, 0/4 Dsv4 Family vCPUs và 0/3 Spot vCPUs. `Standard_D4s_v4` có 4 vCPU, 16 GiB, x86-64; ARM trả về hạn chế ở zone 3. Image Azure đã tra cứu là `Canonical:ubuntu-24_04-lts:server:24.04.202612110`, Linux x64 Gen 2. Capacity cấp phát của zone 1 và 2 còn chưa được thử.
- Endpoint `Microsoft.Consumption/balances` đã thử trả về `Not Found`. Cổng Azure Sponsorship chuyển sang màn hình Microsoft Sign in. Số dư và ngày hết hạn tín dụng vẫn chưa có bằng chứng. [Cách kiểm tra tín dụng Azure for Students](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/azurestudents-subscription-disabled)
- GitHub CLI xác thực thành công qua Windows keyring. API ghi nhận `viewerPermission=ADMIN`, Actions bật, repository `PUBLIC` thuộc tài khoản cá nhân (`owner.type=User`). API liệt kê 0 self-hosted runner. Hai workflow hiện có chỉ khai báo `workflow_dispatch`. Nhãn riêng và đăng ký JIT giới hạn định tuyến hoặc vòng đời runner. Quyền chạy theo workflow phải được thực thi từ phía GitHub, vì một workflow khác vẫn có thể yêu cầu nhãn của runner cấp repository. Cơ chế runner group giới hạn workflow thuộc phạm vi organization hoặc enterprise. Để giữ nguyên repo public, cần một repo điều phối private được chấp thuận với quyền chạy giới hạn theo workflow/ref đã duyệt. [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) · [Chính sách truy cập runner group](https://docs.github.com/en/rest/actions/self-hosted-runner-groups)
- [R04, run 50005736808](https://github.com/johannguyen015/hkt-iu/actions/runs/50005736808) giữ nguyên SHA và attempt 1. Tại lần đọc sau cùng, endpoint run trả về `queued`; endpoint jobs chi tiết báo 1 job hoàn tất, 40 đang chạy và 105 đang chờ. Không có thao tác ghi lên run hoặc repo remote.

### Hợp đồng benchmark hiện tại

[`tune_limits.yml`](../../../.github/workflows/tune_limits.yml) chạy ba job `plan → run → aggregate` trên `ubuntu-24.04`. Planner kiểm tra input và giới hạn tài nguyên, tạo manifest bất biến và matrix shard. Executor kiểm tra SHA của checkout với manifest, rồi gọi `limits_bench run`. Mỗi shard tải artifact riêng theo run, attempt và shard ID. Aggregator giữ riêng thư mục theo attempt khi tải artifacts, kiểm tra coverage và xuất báo cáo, kể cả dữ liệu lỗi.

- Workflow dùng `uv sync --frozen` và CPython 3.12. Log một shard R03 xác nhận CPython 3.12.3, runner 2.338.2 và image `20261129.29.1`. Image này là Ubuntu 24.04.5 LTS, có GNU C++ 12.4.0 / 13.3.0 / 14.2.0. Workflow Limits cài wheel `spyrrow==0.10.0` theo lock và chạy `python -m nesting_core solve`. Log không ghi compiler dùng để build wheel upstream. Bước Cargo build trong `bench.yml` thuộc workflow khác. [Danh mục phần mềm của image R03](https://github.com/actions/runner-images/blob/ubuntu24/20261129.29/images/ubuntu/Ubuntu2404-Readme.md)
- Wheel CPython 3.12 Linux x86-64 trong `uv.lock`: SHA-256 `08e7e4f4c3b07a42af270fe1071edcbb3de87d494d91e64afadf2cddbafa5af0`. Engine `003`, strategy `009`. Solver fingerprint checkout trùng với R03: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`.
- Hợp đồng là `HKT-Limits-10000-v1`, dataset hash `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`, seed 0, 100 giây solver, CPU budget 4. Executor đặt `NESTING_CPUS=4` và đặt mỗi biến OMP, OpenBLAS, MKL bằng 1. Baseline được chọn có bảy CPU model trên Intel và AMD ở mỗi cấu hình. CPU affinity, kernel và CPU model trên Azure cần được ghi khi pilot thực sự chạy.
- `task_id` dựa trên cấu hình, input, dataset, solver, seed và budget. `runner_profile` được kiểm tra riêng trong `result_error`, dùng cho cả reuse và aggregate. Cùng task ID vẫn có thể thuộc hai môi trường. Giữ manifest và artifacts riêng theo profile để bảo toàn provenance.

### Điểm tích hợp khi đủ điều kiện

Giữ `plan` và `aggregate` trên GitHub-hosted. Bổ sung lựa chọn backend có mặc định hosted; chỉ shard executor dùng runner group đã được GitHub giới hạn khi Azure được chọn. Từ chối gọi Azure khi repo/ref chưa được cho phép. Dùng profile Azure riêng, chẳng hạn `azure:malaysiawest:Standard_D4s_v4:4cpu`. Chặn `import_run_id` ở pilot và giữ kiểm tra profile hiện có trong planner/aggregator. Không đưa PR head hoặc input shell tự do tới runner.

Planner hiện chỉ hỗ trợ chọn smoke hoặc full theo family; chưa có tham số danh sách input. Bổ sung danh sách input tường minh dựa trên CSV đã chốt và xác minh cả path, SHA-256, family, cùng cặp cấu hình trước khi shard. Kỳ vọng manifest pilot có đúng 100 task, mỗi cặp input/config có một task, sau đó chạy bằng executor và aggregator hiện có. Kiểm thử hosted mặc định, Azure khi không có runner group hợp lệ, từ chối import chéo profile, danh sách input lỗi và đường dẫn/số task chính xác trước khi dispatch.

## Baseline calibration

[calibration_hosted_baseline.csv](calibration_hosted_baseline.csv) chứa 50 input và 100 kết quả đối chứng ghép theo input/config. SHA-256 của CSV là `b15b600a5226b674dd03951e224e0992d2ccce4e9755c88cfd94ca60568966bc`.

Đã tải `limits-report` của [R03](https://github.com/johannguyen015/hkt-iu/actions/runs/49896316119), đối chiếu SHA-256 của manifest, raw JSONL và coverage với bản trong workspace. Coverage R03 đầy đủ. Raw JSONL khớp `f9feea84e059834e2a2a0a454cee1ab9e9c02b0f9c26f60ddc81dff2a47e289c`. Baseline G25 được R03 reuse từ [R01](https://github.com/johannguyen015/hkt-iu/actions/runs/49613561629). Đã kiểm tra provenance và các trường kết quả với bản ghi R01. S70 là lượt thực thi R03. Cả 50 file input được đối chiếu SHA-256 trực tiếp với dataset và hai bản ghi kết quả.

Chọn 25 concave và 25 max_polygon từ 1.200 và 599 input tương ứng có cặp kết quả hợp lệ, không outer timeout và không crash. Trong mỗi family, phân thành ba nhóm theo tổng số đỉnh, lấy 9/8/8 mẫu. Mỗi family có một trường hợp dễ và một trường hợp khó nhưng vẫn cho `n > 0`, theo trung bình `n/n_area` của G25 và S70. Max polygon có thêm hai trường hợp được chọn vì supervisor timeout và hai trường hợp được chọn vì `n = 0` không có supervisor timeout. Phần còn lại được chọn theo thứ tự SHA-256 cố định với tiền tố `azure-pilot-v1:`. Mẫu có chủ đích cho calibration nên tỷ lệ của nó không đại diện cho toàn dataset.

| Baseline GitHub-hosted | Total n | Normalized score | Median solver runtime | n = 0 | Supervisor timeout |
| --- | ---: | ---: | ---: | ---: | ---: |
| G25 | 557 | 0.508676 | 93.06 s | 6 | 2 |
| S70 | 609 | 0.556164 | 92.57 s | 7 | 5 |

Normalized score dùng `sum(n) / sum(n_area)`. Khi pilot được phép, smoke trước rồi chạy hai cấu hình trên đúng 50 input seed 0. So sánh từng cặp theo task ID và profile: total n, phân phối delta n, WA, normalized score, median/p95 runtime, attempts có sẵn, invalid, supervisor timeout, outer timeout và crash. Báo riêng số cặp hợp lệ và các kết quả lỗi. Bootstrap theo input, giữ nguyên cả cặp môi trường và cặp G25/S70 trong mỗi lần lấy mẫu. Báo thêm chênh lệch của hiệu ứng S70–G25 giữa hai môi trường, mức nhạy theo nhóm CPU và giới hạn do dùng một VM Azure. Chốt biên sai khác có ý nghĩa cho tuning trước khi xem kết quả Azure. Không suy ra tương đương từ CI chứa 0.

## Dự toán pilot

| Meter Malaysia West | Đơn giá niêm yết | Kịch bản 8 giờ |
| --- | ---: | ---: |
| `Standard_D4s_v4` On-demand Linux | $0.216/giờ | $1.728 |
| Standard SSD E6 LRS 64 GiB, giá dung lượng | $4.80/tháng | khoảng $0.053 |
| Standard public IPv4 nếu cần outbound | $0.005/giờ | $0.040 |
| Tổng phần đã định giá | | khoảng $1.821 |

Đĩa tính quy đổi 730 giờ/tháng. Phần còn lại của trần $3 khoảng $1.179 dành cho giao dịch SSD, outbound, và chi phí hỗ trợ/cleanup nếu có. Đây là kịch bản lập ngân sách, chưa phải trần cưỡng chế đã được kiểm thử. Tổng thời gian solver đối chứng cho 100 task là khoảng 2.47 giờ; 100 budget × 100 giây là 2.78 giờ solver. Với watchdog 130 giây và checker tối đa 60 giây mỗi task, các giới hạn này cộng lại là khoảng 5.28 giờ trước bootstrap, smoke, vận chuyển artifact và thời gian cắt tài nguyên. [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) · [Cách tính phí managed disk](https://learn.microsoft.com/en-us/azure/virtual-machines/disks-understand-billing)

Trước khi tạo VM cần xác nhận credit còn đủ, chốt cấu hình outbound/disk và phạm vi lưu lượng, rồi chứng minh ít nhất hai đường dừng: Azure auto-shutdown và watchdog độc lập có quyền deallocate/xóa đúng nhóm theo deadline. Watchdog phải hoạt động khi VM hoặc máy điều phối gặp lỗi; sau upload cần xóa disk/IP chứ không chỉ dừng VM. Dùng ngưỡng dừng nhận task sớm để còn thời gian upload. Budget alert dùng để theo dõi, không bảo đảm trần $3. [Trạng thái VM và tính phí](https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing)

## Kế hoạch mở rộng sau calibration

1. Sau quyết định GO riêng, bắt đầu từ một VM rồi thêm region theo kết quả capacity và phần cứng, tối đa 17 VM cùng SKU. Danh sách 17 region theo khảo sát quota/SKU là `australiasoutheast`, `belgiumcentral`, `brazilsouth`, `centralindia`, `chilecentral`, `eastasia`, `eastus`, `indonesiacentral`, `japaneast`, `koreacentral`, `koreasouth`, `malaysiawest`, `mexicocentral`, `newzealandnorth`, `spaincentral`, `westcentralus`, `westus3`. Kiểm tra lại quota và zone trước mỗi đợt. Khi pilot gặp lỗi allocation ở Malaysia West, chỉ xem xét Japan East rồi East Asia, sau khi xác minh lần thử cũ đã được dọn sạch.
2. Provision theo khóa cố định `pilot/run + region`, gắn tag owner/deadline, nhận lại tài nguyên cùng khóa khi cấu hình khớp, báo lỗi khi có tài nguyên trùng cấu hình hoặc ngoài quyền sở hữu. Một VM/region. SSH key, chặn inbound mặc định, không đưa token vào Git/artifact. Đăng ký JIT/ephemeral trong group đã giới hạn; tái đăng ký sạch sau từng job nếu dùng JIT một job/runner. Chụp OS/image, kernel, CPU model, CPU affinity thực tế, RAM, interpreter, wheel và solver fingerprint trước khi nhận shard.
3. Phân shard bằng planner hiện có, giới hạn `max_parallel` bằng số runner đã kiểm tra. Khi một region hết capacity, giảm concurrency và chuyển shard chưa chạy sang region đủ điều kiện cùng profile được phê duyệt. Tách artifacts theo attempt, kiểm tra coverage, retry có giới hạn cho lỗi hạ tầng/mất shard. Giữ nguyên lỗi solver để báo cáo. So sánh dữ liệu theo CPU cohort khi cùng SKU có khác biệt phần cứng.
4. Tạo deadline và ngân sách từng đợt. Chủ động dừng dispatch trước deadline, xác minh upload và coverage, deregister runner, xóa nhóm tài nguyên và xác minh nhóm biến mất. Đối chiếu usage sau khi dữ liệu billing cập nhật. Giá compute của 17 region kiểm ngày 2026-12-17 là $0.192–$0.306 mỗi VM-giờ, cả 17 VM là $3.949/giờ. Kịch bản 1.000 task chia đều, trung bình 100–150 giây/task tính cả overhead mỗi task, cho khoảng 408–612 task/giờ, 1.63–2.45 giờ và $6.45–$9.68 tiền compute. Chưa gồm startup, đuôi shard, thời gian chờ, đĩa hoặc mạng. Thay giả định bằng số đo pilot trước khi duyệt fleet.

## Cleanup verification

Không có VM, disk, NIC, public IP hoặc runner do phiên này tạo. Lần đọc cuối, Azure không trả về resource group `rg-sparrow-azure-pilot` hoặc group có tag `purpose=sparrow-azure-pilot`; GitHub trả về 0 self-hosted runner. Không có artifact Azure để upload hoặc runner/resource group để xóa. `main` và workflow đang chạy giữ nguyên; branch local chỉ chứa báo cáo và baseline mới, chưa commit hoặc push. R04 không bị dừng, sửa hoặc restart. R05 và fleet chưa dispatch.
