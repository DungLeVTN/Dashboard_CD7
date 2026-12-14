# Dữ liệu chung của dashboard

Tải tệp **tong-hop.json.gz** (nút Xuất dữ liệu web trên dashboard) vào thư mục này, ghi đè tệp cũ. Trang cũng đọc được `tong-hop.xlsx` nếu không có tệp json.gz. Khi mở link dashboard, trang tự đọc tệp này để mọi người cùng thấy số liệu mới.

Thư mục này công khai: xóa hoặc thay giá trị các cột Mã thuê bao, Lý do tồn, Ghi chú trước khi tải lên.

`chung-loai-onu.json`: số ONU đang dùng theo tỉnh và chủng loại (từ các file BaoCaoChiTietOnu), dùng để tính tỷ lệ sự cố trên 1.000 ONU ở mục Chủng loại thiết bị. Chỉ có số lượng, không có mã thuê bao.
