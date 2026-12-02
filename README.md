# Quan-ly-luc-tra-sua

Hệ thống Web quản lý bán hàng tại quầy (POS), theo dõi trạng thái pha chế, quản lý kho nguyên liệu theo định lượng và thống kê doanh thu cho quán lục trà sữa.

## Chức năng chính
- **Bán hàng tại quầy (POS):** Chọn món (Lục trà, Trà sữa, Topping), tùy chỉnh Size (M/L), mức đường, mức đá, thêm nhiều topping, tính tiền tự động và xuất hóa đơn.
- **Theo dõi pha chế:** Cập nhật trạng thái đơn hàng (*Chờ pha chế* → *Đang pha chế* → *Hoàn thành*).
- **Quản lý thực đơn:** Thêm, sửa, xóa món và topping; bật/tắt trạng thái còn/hết hàng.
- **Quản lý kho & Định lượng:** Nhập nguyên liệu, thiết lập công thức pha chế và tự động trừ tồn kho khi thanh toán đơn hàng.
- **Phân quyền & Nhân sự:** Quản lý (Admin), Thu ngân (Cashier), Pha chế (Barista).
- **Báo cáo & Thống kê:** Doanh thu theo ngày/tháng, món bán chạy nhất và cảnh báo nguyên liệu sắp hết.

## Cấu trúc thư mục dự án
```text
Quan-ly-luc-tra-sua/
├── docs/                  # Tài liệu phân tích, sơ đồ Use Case, ERD
├── database/              # Script tạo bảng (schema.sql) và dữ liệu mẫu (seed.sql)
├── backend/               # Mã nguồn API và xử lý nghiệp vụ
├── frontend/              # Giao diện Web (POS bán hàng & trang quản trị)
└── README.md
