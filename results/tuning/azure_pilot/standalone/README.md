# Standalone Azure pilot · kết quả preflight

**NO-GO tại Malaysia West.** Ngày 2026-12-17, Azure ARM từ chối cấu hình VM và mạng với `RequestDisallowedByAzure`. Dừng trước khi cấp phát VM.

## Dữ liệu và dry-run

- Số dư theo xác minh thủ công của người dùng: $100/$100, còn 355 ngày, chi phí tháng 12 $0.00. Phiên này dùng trực tiếp số liệu đó.
- Dry-run tạo hai manifest bằng planner hiện có. Đã xác minh commit `e759fdda8b40550e28b2d1c938e0d845638e63d5`, fingerprint, dataset hash, SHA-256 của input, task ID và cấu hình G25/S70 so với baseline. Mỗi task có seed 0, CPU budget 4 và time budget 100 giây. Profile là `azure:malaysiawest:Standard_D4s_v4:4cpu`, số kết quả reuse là 0.
- [Smoke manifest](smoke_manifest.json): 4 task, 1 shard, SHA-256 `263d348a1901b4f080e18ff6962b86db62770d26ac7ad01347b9836dde190b4a`.
- [Calibration manifest](calibration_manifest.json): 100 task, 10 shard chạy tuần tự trên một VM, SHA-256 `64e9dfe55560115dce3b170599b124587d9c55fc51ee5ae9063bc0a583568bf1`.
- Dự toán 6 giờ: VM $1.296, Premium SSD P6 LRS 64 GiB khoảng $0.084 (giá $10.21/tháng), IPv4 $0.030. Tổng các meter đã định giá khoảng $1.41, chưa gồm dữ liệu truyền ra và các khoản phụ. Dự toán dùng Azure Automation Free nếu có region đã được xác minh. [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)

## Bằng chứng chặn triển khai

- Policy assignment `sys.regionrestriction` ở subscription, tên `Allowed resource deployment regions`, cho phép đúng `eastasia`, `koreacentral`, `uaenorth`, `centralindia`, `indonesiacentral`. `malaysiawest` vắng trong danh sách.
- ARM validation ở Malaysia West trả `RequestDisallowedByAzure` cho cả năm resource: VM, NIC, VNet, NSG, và public IP. Quota và SKU metadata chỉ phản ánh giới hạn Compute; policy này được áp dụng ở bước cấu hình deployment.
- Đã thử tạo Azure Automation Free ở Southeast Asia trước khi provision VM. Azure từ chối bằng cùng policy. Không có Automation account hoặc quyền RBAC được tạo. Azure DevTestLab cũng báo `LocationNotAvailableForResourceType` cho auto-shutdown schedule tại Malaysia West. Đã loại schedule đó khỏi cấu hình validation để xác minh riêng VM và mạng; kết quả vẫn là bị policy từ chối. [Giới hạn region của Azure Automation trên gói Students](https://learn.microsoft.com/en-us/azure/automation/automation-subscription-limits-faq)
- [Mẫu VM](../vm.template.json) và [runbook watchdog](../watchdog.ps1) được lưu để kiểm tra. Chưa có watchdog cloud hoặc lịch cleanup được kích hoạt. Smoke, calibration và phân tích paired trên Azure chưa chạy.

## Phạm vi và bước tiếp theo

Không có VM nào được cấp phát, không đăng ký GitHub self-hosted runner, không tạo fleet và không dispatch R05. R04 được đọc lại ở đúng SHA và attempt 1; API jobs ghi nhận 40 job đang chạy tại lần kiểm tra. Workflow, solver và cấu hình tuning không có thay đổi.

Đã kiểm tra tag sở hữu và danh sách tài nguyên trước khi cleanup. `az group exists` trả về `false` cho cả hai resource group pilot `rg-sparrow-azure-p261217a` và `rg-sparrow-azure-p261217b`. Danh sách tài nguyên còn lại theo tag `purpose=sparrow-azure-pilot` là `[]`. Khóa SSH tạm đã được xóa và kiểm tra lại. Ba resource provider đăng ký phục vụ preflight (`Microsoft.Network`, `Microsoft.Automation`, `Microsoft.DevTestLab`) ở trạng thái `Registered`.

Malaysia West là region duy nhất được phép provision theo yêu cầu hiện tại. Để tiếp tục cần Microsoft cho phép region này trên subscription hiện tại, hoặc người dùng đổi region được phép provision. Trong danh sách policy cho phép, `indonesiacentral` là ứng viên có cùng đơn giá Compute đã khảo sát trước đó; cần chạy ARM validation và xác minh watchdog hoàn chỉnh ở region mới trước khi cấp phát.
