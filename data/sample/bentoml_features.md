# Các tính năng chính của BentoML

## Adaptive batching

Adaptive batching gom nhiều request nhỏ thành một batch để tận dụng GPU hoặc CPU tốt hơn. Bật bằng tham số `batchable=True` trong `@bentoml.api`. Có thể giới hạn kích thước batch bằng `max_batch_size` và độ trễ tối đa bằng `max_latency_ms`.

## Kết hợp nhiều Service

Một Service có thể gọi Service khác thông qua `bentoml.depends()`. Mỗi Service chạy trong tiến trình riêng và có thể scale độc lập. Ví dụ phổ biến là tách bước tiền xử lý chạy trên CPU khỏi bước suy luận chạy trên GPU.

## Quản lý model

BentoML có model store cục bộ để lưu model theo tag và phiên bản. Với model trên Hugging Face, có thể khai báo `bentoml.models.HuggingFaceModel("model-id")`; BentoML sẽ tải model khi build hoặc khi service khởi động.
