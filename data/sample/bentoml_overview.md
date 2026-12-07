# BentoML là gì

BentoML là một framework Python mã nguồn mở dùng để đóng gói và phục vụ (serve) mô hình học máy dưới dạng API. Lập trình viên viết một class Python, đánh dấu bằng decorator `@bentoml.service`, và mỗi phương thức gắn `@bentoml.api` sẽ trở thành một endpoint HTTP.

## Service và API

Một Service là đơn vị triển khai cơ bản. Mỗi Service có thể khai báo tài nguyên như CPU, GPU, bộ nhớ, và cấu hình traffic như timeout hay số request đồng thời. Kiểu dữ liệu vào và ra của API được suy ra từ type hint, BentoML dùng Pydantic để kiểm tra dữ liệu.

## Bento

Bento là gói triển khai được tạo bởi lệnh `bentoml build`. Một Bento chứa mã nguồn, danh sách thư viện Python, tham chiếu tới model và cấu hình runtime. Từ một Bento có thể tạo Docker image bằng lệnh `bentoml containerize`.
