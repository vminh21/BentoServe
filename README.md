# BentoServe

BentoServe là một service hỏi đáp trên tài liệu (RAG), chạy bằng [BentoML](https://github.com/bentoml/BentoML). Bạn đưa vào một thư mục tài liệu Markdown, text hoặc JSONL. Service làm sạch, cắt đoạn, tạo embedding và lưu vào một kho ngữ cảnh. Khi có câu hỏi, service tìm các đoạn liên quan nhất, ghép chúng vào một mẫu câu hỏi phù hợp rồi gửi cho LLM để trả lời, kèm theo đoạn trích làm nguồn.

Cả embedding lẫn sinh câu trả lời đều chạy local qua [Ollama](https://ollama.com):

| Vai trò | Model mặc định | Ghi chú |
|---|---|---|
| Embedding | `embeddinggemma` | 768 chiều, đa ngôn ngữ, tiếng Việt dùng được |
| Sinh câu trả lời | `qwen3:1.7b` | Tắt chế độ thinking để trả lời nhanh |

Không cần GPU, không cần API key, không cần tải model qua Hugging Face. Có sẵn giao diện web ở `/ui` để hỏi đáp, nạp tài liệu và kiểm tra kết quả tìm kiếm.

![Màn hình chính của BentoServe](docs/screenshots/home.jpg)

## Bắt đầu nhanh

Cần Python 3.10 trở lên và Ollama đang chạy.

```bash
ollama pull qwen3:1.7b && ollama pull embeddinggemma

git clone https://github.com/vminh21/BentoServe.git && cd BentoServe
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python scripts/ingest.py data/sample --reset   # dựng index từ 3 tài liệu mẫu
bentoml serve service:RAGService               # mở http://localhost:3000/ui/
```

Các phần dưới giải thích từng bước kỹ hơn.

## Mục lục

- [Kiến trúc](#kiến-trúc)
- [Luồng pipeline](#luồng-pipeline)
- [Các thành phần](#các-thành-phần)
- [Cài đặt](#cài-đặt)
- [Nạp dữ liệu](#nạp-dữ-liệu)
- [Chạy service](#chạy-service)
- [Giao diện web](#giao-diện-web)
- [API](#api)
- [Cấu hình](#cấu-hình)
- [Mở rộng](#mở-rộng)
- [Đóng gói và chạy bằng Docker](#đóng-gói-và-chạy-bằng-docker)
- [Kiểm thử](#kiểm-thử)
- [Xử lý sự cố](#xử-lý-sự-cố)
- [Giới hạn hiện tại](#giới-hạn-hiện-tại)

## Kiến trúc

```
BentoServe/
├── service.py                 # BentoML service: các endpoint HTTP, gắn giao diện ở /ui
├── bentoserve/
│   ├── config.py              # đọc cấu hình từ biến môi trường
│   ├── ollama_client.py       # gọi Ollama: /api/embed và /api/chat
│   ├── rag.py                 # RAGPipeline: nối các bước lại với nhau
│   ├── ui/                    # giao diện web: static/{index.html, app.css, app.js}
│   ├── data/
│   │   ├── loader.py          # đọc .md / .txt / .jsonl thành Document
│   │   ├── cleaner.py         # chuẩn hoá Unicode, bỏ markdown, gom khoảng trắng
│   │   ├── chunker.py         # cắt văn bản thành các đoạn có chồng lấn
│   │   └── pipeline.py        # load -> clean -> chunk
│   ├── templates/
│   │   └── question_templates.py   # mẫu câu hỏi + TemplateRegistry
│   └── context/
│       └── registry.py        # ContextRegistry: lưu vector, tìm kiếm, ghi ra đĩa
├── scripts/ingest.py          # dựng index offline từ một thư mục
├── data/sample/               # vài tài liệu mẫu để thử
├── docs/screenshots/          # ảnh giao diện dùng trong README
└── tests/                     # unit test, không cần Ollama
```

Có bốn phần tách biệt nhau. Phần xử lý dữ liệu không biết gì về model. Context registry chỉ làm việc với vector numpy. Question template chỉ sinh ra danh sách message. `RAGPipeline` nhận hàm embed và hàm sinh câu trả lời từ bên ngoài, nên có thể test bằng hàm giả mà không cần Ollama. `service.py` là lớp mỏng nhất: tạo pipeline với client Ollama thật rồi đưa ra HTTP.

## Luồng pipeline

Pipeline có hai giai đoạn: nạp dữ liệu (offline hoặc qua API) và trả lời câu hỏi (online).

```mermaid
flowchart LR
    subgraph Ingest["Nạp dữ liệu"]
        A[".md / .txt / .jsonl"] --> B["loader<br/>Document"]
        B --> C["cleaner<br/>NFC, bỏ markdown"]
        C --> D["chunker<br/>cửa sổ 120 từ, chồng 30"]
        D --> E["Ollama embed<br/>embeddinggemma"]
        E --> F[("ContextRegistry<br/>index/")]
    end

    subgraph Ask["Trả lời câu hỏi"]
        Q["Câu hỏi"] --> T["TemplateRegistry<br/>chọn mẫu"]
        Q --> QE["Ollama embed"]
        QE --> S["ContextRegistry.search<br/>cosine, top_k, min_score"]
        F -.-> S
        S --> R["template.render<br/>system + ngữ cảnh đánh số"]
        T --> R
        R --> L["Ollama chat<br/>qwen3:1.7b"]
        L --> O["answer + contexts"]
    end
```

### Giai đoạn 1: nạp dữ liệu

1. **Đọc file** (`data/loader.py`). Mỗi file `.md` hoặc `.txt` là một `Document`. File `.jsonl` thì mỗi dòng là một document, bắt buộc có trường `text`, có thể có `id`, `source`, `metadata`. ID được tính bằng SHA-1 của `source` và nội dung, nên nạp lại cùng một file không tạo bản trùng.
2. **Làm sạch** (`data/cleaner.py`). Chuẩn hoá Unicode về NFC. Bước này quan trọng với tiếng Việt, vì cùng một chữ "ệ" có thể được lưu ở hai dạng byte khác nhau, và embedding sẽ coi chúng là hai thứ khác nhau. Sau đó bỏ thẻ HTML, ảnh, cú pháp link, heading, gạch đầu dòng, dấu nhấn mạnh, và gom khoảng trắng thừa. Chỉ thẻ HTML thật bị bỏ; những chuỗi như `<think>` hay `<doc_id>` được giữ lại. Tên biến như `max_batch_size` cũng giữ nguyên.
3. **Cắt đoạn** (`data/chunker.py`). Cắt theo số từ, mặc định 120 từ mỗi đoạn và chồng lấn 30 từ. Phần chồng lấn giúp một ý nằm ở ranh giới hai đoạn vẫn xuất hiện trọn vẹn ở ít nhất một đoạn. ID đoạn có dạng `<doc_id>:<vị trí>`.
4. **Tạo embedding** (`ollama_client.py`). Gửi từng lô 32 đoạn tới `POST /api/embed`, rồi chuẩn hoá L2 từng vector.
5. **Lưu** (`context/registry.py`). Thêm vào `ContextRegistry` và ghi ra thư mục `index/`.

### Giai đoạn 2: trả lời câu hỏi

1. **Chọn mẫu câu hỏi.** Nếu request không chỉ định `template` (hoặc để `auto`), `TemplateRegistry.detect` dò từ khoá trong câu hỏi. "là gì" chọn `factoid`, "so sánh" chọn `compare`, "làm thế nào" chọn `step_by_step`. Khi nhiều mẫu cùng khớp, từ khoá dài hơn thắng. Không khớp mẫu nào thì dùng `default`.
2. **Embed câu hỏi** bằng chính model đã dùng lúc nạp dữ liệu.
3. **Tìm ngữ cảnh.** Tính tích vô hướng giữa vector câu hỏi và toàn bộ ma trận embedding (vì đã chuẩn hoá nên đây chính là cosine). Lọc theo `namespace` nếu có, bỏ các đoạn có điểm dưới `min_score`, lấy `top_k` đoạn cao nhất.
4. **Không có đoạn nào đạt ngưỡng** thì trả về câu "Không tìm thấy thông tin liên quan trong tài liệu đã nạp." và không gọi LLM. Cách này tránh để model tự bịa khi không có dữ liệu.
5. **Dựng prompt.** Mẫu câu hỏi sinh ra hai message: một system prompt yêu cầu chỉ trả lời dựa trên ngữ cảnh và trích số đoạn, và một user message chứa các đoạn được đánh số `[1]`, `[2]`, ..., yêu cầu riêng của mẫu, rồi đến câu hỏi.
6. **Sinh câu trả lời** qua `POST /api/chat` với `think: false`. Nếu model vẫn trả về khối `<think>...</think>` thì khối đó bị cắt bỏ.
7. **Trả kết quả** gồm câu trả lời, tên mẫu đã dùng và danh sách đoạn ngữ cảnh (nội dung, nguồn, điểm).

## Các thành phần

### Xử lý dữ liệu (`bentoserve/data`)

| Hàm | Việc làm |
|---|---|
| `load_file(path)` / `load_directory(dir)` | Đọc file thành `Document(id, text, source, metadata)` |
| `clean_text(text, strip_markdown=True, drop_code=False)` | Làm sạch văn bản. `drop_code=True` bỏ luôn các khối code |
| `split_words(text, chunk_size, overlap)` | Cắt chuỗi thành các cửa sổ từ |
| `chunk_document(doc, ...)` | Cắt một document thành `Chunk` |
| `process_directory(dir, ...)` / `process_documents(docs, ...)` | Chạy cả ba bước load, clean, chunk |

Ví dụ dùng riêng phần này:

```python
from bentoserve.data import process_directory

chunks = process_directory("data/sample", chunk_size=80, overlap=20)
for c in chunks[:3]:
    print(c.id, c.source, c.text[:60])
```

### Question template (`bentoserve/templates`)

Mỗi `QuestionTemplate` gồm tên, mô tả, câu yêu cầu (`instruction`), danh sách từ khoá, system prompt và khuôn user prompt. Có năm mẫu sẵn:

| Tên | Dùng khi | Ví dụ từ khoá |
|---|---|---|
| `default` | Không khớp mẫu nào | |
| `factoid` | Hỏi định nghĩa, con số, thời gian, địa điểm | là gì, bao nhiêu, khi nào, what is |
| `summarize` | Cần tóm tắt | tóm tắt, tổng quan, summary |
| `compare` | So sánh hai hay nhiều thứ | so sánh, khác nhau, vs, difference |
| `step_by_step` | Hỏi cách làm | làm thế nào, hướng dẫn, how to |

Prompt mà mẫu `factoid` sinh ra trông như sau:

```
[system] Bạn là trợ lý hỏi đáp. Chỉ trả lời dựa trên phần NGỮ CẢNH được cung cấp. ...
[user]   NGỮ CẢNH:
         [1] Bento là gói triển khai được tạo bởi lệnh bentoml build. ...
         [2] ...

         YÊU CẦU: Trả lời trực tiếp trong một đến hai câu, nêu đúng thông tin được hỏi.

         CÂU HỎI: Bento là gì?
```

### Context registry (`bentoserve/context/registry.py`)

`ContextRegistry` là kho vector chạy trong bộ nhớ và ghi được ra đĩa.

- `add(chunks, embeddings, namespace="default")`: thêm đoạn. Đoạn nào có ID đã tồn tại thì bị ghi đè chứ không nhân bản. Hàm trả về số đoạn mới thực sự.
- `search(query_embedding, top_k, namespace=None, min_score=None)`: tìm kiếm bằng cosine.
- `clear(namespace=None)`: xoá toàn bộ, hoặc chỉ một namespace.
- `save(dir)` / `load(dir)` / `load_or_create(dir, embedding_model)`: lưu và đọc lại.
- `namespaces()`: đếm số đoạn trong từng namespace.

Namespace dùng để tách các bộ tài liệu trong cùng một index, ví dụ `manual` và `faq`. Khi hỏi có thể giới hạn tìm kiếm trong một namespace.

Cấu trúc thư mục `index/`:

```
index/
├── embeddings.npy   # ma trận float32, mỗi dòng một đoạn, đã chuẩn hoá
├── chunks.jsonl     # thông tin đoạn, cùng thứ tự với ma trận
└── meta.json        # tên model embedding, số chiều, số đoạn, namespace
```

`meta.json` lưu tên model embedding. Nếu đổi `BENTOSERVE_EMBEDDING_MODEL` mà không dựng lại index, service sẽ báo lỗi ngay khi khởi động. Vector của hai model khác nhau không so sánh với nhau được, và lỗi này nếu không chặn sẽ chỉ lộ ra dưới dạng kết quả tìm kiếm sai.

Registry dùng tìm kiếm vét cạn bằng numpy. Với vài chục nghìn đoạn thì tốc độ vẫn ổn. Nhiều hơn thế nên thay bằng FAISS hoặc một vector database.

### RAG pipeline (`bentoserve/rag.py`)

`RAGPipeline` nhận vào registry, template registry, một hàm `embed_fn(list[str]) -> np.ndarray`, một hàm `generate_fn(messages) -> str` và tuỳ chọn một hàm `stream_fn(messages) -> Iterator[str]` để stream. Các phương thức:

| Phương thức | Việc làm |
|---|---|
| `ingest(documents)` / `ingest_texts(items)` | Làm sạch, cắt đoạn, embed rồi thêm vào registry |
| `retrieve(question)` | Chỉ tìm đoạn liên quan |
| `prepare(question)` | Chọn mẫu, embed câu hỏi, tìm đoạn, dựng prompt, ghi lại thời gian từng bước. `ask` và `ask_stream` đều dùng hàm này |
| `ask(question)` | Trả về `Answer` gồm câu trả lời, mẫu, ngữ cảnh, prompt và thời gian |
| `ask_stream(question)` | Phát sự kiện `meta`, nhiều `token`, rồi `done`. Không có `stream_fn` thì gọi `generate_fn` một lần |

Pipeline không import BentoML hay Ollama, nên dùng được trong notebook hoặc script riêng:

```python
from bentoserve.context import ContextRegistry
from bentoserve.ollama_client import OllamaClient
from bentoserve.rag import RAGPipeline
from bentoserve.templates import default_registry

ollama = OllamaClient()
pipe = RAGPipeline(
    registry=ContextRegistry.load("index"),
    templates=default_registry(),
    embed_fn=lambda texts: ollama.embed("embeddinggemma", texts),
    generate_fn=lambda msgs: ollama.chat("qwen3:1.7b", msgs),
)
print(pipe.ask("Adaptive batching là gì?").answer)
```

### BentoML service (`service.py`)

`RAGService` được khai báo bằng `@bentoml.service`, timeout 300 giây. Mỗi phương thức có `@bentoml.api` thành một endpoint `POST`. BentoML dựa vào type hint để kiểm tra dữ liệu vào, và tự sinh trang Swagger UI ở `http://localhost:3000`. Image runtime khai báo bằng `bentoml.images.Image(python_version="3.11").requirements_file("requirements.txt")`, nên không cần `bentofile.yaml`.

Vài điểm đáng chú ý:

- `ask_stream` là một generator, nên BentoML tự trả response dạng stream. Mỗi lần `yield` là một dòng JSON.
- Giao diện web được gắn bằng `@bentoml.asgi_app(ui_app, path="/ui")`. `ui_app` là một app Starlette chỉ phục vụ file tĩnh.
- Khi khởi động, service đọc `index/` bằng `ContextRegistry.load_or_create`. Thư mục này không tồn tại thì bắt đầu với kho rỗng.

Lỗi được chuyển thành mã HTTP rõ ràng: tên template sai hoặc câu hỏi rỗng trả về 400 (`InvalidArgument`), không kết nối được Ollama trả về 503 (`ServiceUnavailable`). Endpoint `/ingest` có khoá ghi, nên hai request nạp dữ liệu đồng thời không làm hỏng file index.

## Cài đặt

Cần có:

- Python 3.10 trở lên (đã thử với 3.12)
- Ollama đang chạy, đã có sẵn hai model:

```bash
ollama list        # cần thấy qwen3:1.7b và embeddinggemma
# nếu chưa có:
ollama pull qwen3:1.7b
ollama pull embeddinggemma
```

Cài thư viện:

```bash
git clone https://github.com/vminh21/BentoServe.git
cd BentoServe
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

Chỉ có bốn thư viện runtime: `bentoml`, `httpx`, `numpy`, `pydantic`. Không cần torch.

## Nạp dữ liệu

Dựng index từ dữ liệu mẫu:

```bash
python scripts/ingest.py data/sample --reset
```

```
Processed 3 documents into 6 chunks
Embedding with embeddinggemma via http://localhost:11434 ...
Added 6 new chunks (0 updated). Index now holds 6 chunks, dim=768. Saved to index in 1.5s
```

Các tuỳ chọn:

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--reset` | Bỏ index cũ, dựng lại từ đầu |
| `--namespace NAME` | Đưa tài liệu vào một namespace riêng |
| `--index-dir DIR` | Thư mục lưu index (mặc định `index`) |
| `--chunk-size N`, `--chunk-overlap N` | Kích thước đoạn và độ chồng lấn, tính theo từ |

Không có `--reset` thì tài liệu mới được cộng thêm vào index hiện có. Chạy lại cùng một thư mục chỉ cập nhật các đoạn đã có, không sinh bản trùng.

Định dạng JSONL, mỗi dòng một document:

```json
{"text": "Nội dung tài liệu...", "source": "faq/123", "metadata": {"lang": "vi"}}
```

## Chạy service

```bash
bentoml serve service:RAGService
```

Service lắng nghe ở `http://localhost:3000`. Giao diện hỏi đáp ở `http://localhost:3000/ui/`, Swagger UI ở `http://localhost:3000/`. Nếu chưa có `index/` thì service vẫn khởi động với kho rỗng, và bạn nạp dữ liệu qua `/ingest`.

## Giao diện web

Khi service đang chạy, mở `http://localhost:3000/ui/`. Giao diện gồm ba file tĩnh trong `bentoserve/ui/static/` (`index.html`, `app.css`, `app.js`): không framework, không bước build, không tải gì từ CDN, nên chạy được khi máy không có mạng. Nó được gắn vào service bằng `@bentoml.asgi_app` qua `StaticFiles` của Starlette, chạy cùng port với API.

**Màn hình chính.** Ô hỏi đặt ở giữa, bên dưới là một lưới thẻ: câu hỏi mẫu (mỗi câu gắn nhãn mẫu câu hỏi sẽ được chọn), số đoạn và số nguồn trong kho, trạng thái hai model, và sơ đồ sáu bước của pipeline.

**Hỏi đáp.** Câu trả lời được stream từng token qua `/ask_stream`.

![Câu trả lời với thẻ nguồn và popover trích dẫn](docs/screenshots/answer-citations.jpg)

Mỗi câu trả lời có:

- Một dải trạng thái hiện pipeline đang chạy tới đâu: mẫu câu hỏi đã chọn, thời gian embedding, số đoạn tìm thấy và điểm cao nhất, rồi bước soạn câu trả lời.
- Một hàng thẻ nguồn phía trên câu trả lời, mỗi thẻ có tên file, đoạn trích và thanh điểm cosine.
- Số trích dẫn `[n]` nằm ngay trong câu. Rê chuột lên thì hiện đoạn trích và tô sáng thẻ nguồn tương ứng; bấm vào thì mở toàn văn đoạn đó ở khung bên phải, các từ trùng với câu hỏi được tô màu. Số trích dẫn không khớp đoạn nào được hiện màu xám để dễ thấy model trích sai.
- Các nút Chép, Thử lại và **Xem prompt**. Xem prompt mở khung chia nhỏ thời gian (embedding, tìm kiếm, chờ token đầu, sinh phần còn lại) và nguyên văn các message đã gửi cho LLM.

Ô nhập có các tuỳ chọn mẫu câu hỏi, namespace, số đoạn, và công tắc **Chỉ tìm kiếm**: bật lên thì chỉ gọi `/retrieve` và hiện danh sách đoạn kèm điểm, không gọi LLM. Khi câu trả lời sai, nên bật chế độ này trước để xem đoạn đúng có được tìm thấy không.

![Khung Xem prompt: thời gian từng bước và prompt gửi cho LLM](docs/screenshots/prompt-inspector.jpg)

**Nguồn tài liệu.** Khung bên phải liệt kê các nguồn theo namespace, kèm số đoạn và số từ của từng nguồn. Ở đây có thể lọc theo tên, xoá một nguồn (có hộp xác nhận), chọn file hoặc dán văn bản để nạp. Ngoài ra có thể kéo thả file `.md`, `.txt`, `.jsonl` vào bất kỳ chỗ nào trên trang.

![Khung quản lý nguồn tài liệu](docs/screenshots/sources.jpg)

**Những thứ khác.**

- Lịch sử hội thoại lưu trong `localStorage` của trình duyệt. Xoá một cuộc trò chuyện thì có nút hoàn tác.
- Có giao diện sáng và tối, mặc định theo cài đặt hệ thống.
- Có banner cảnh báo khi Ollama không chạy hoặc thiếu model.
- Phím tắt: <kbd>⌘K</kbd>/<kbd>Ctrl K</kbd> mở cuộc trò chuyện mới, <kbd>/</kbd> nhảy vào ô hỏi, <kbd>Esc</kbd> dừng câu trả lời đang stream hoặc đóng khung bên phải.

Swagger UI cho từng endpoint vẫn ở `http://localhost:3000/`.

## API

Tất cả endpoint nhận `POST` với body JSON.

| Endpoint | Việc làm | Gọi LLM |
|---|---|---|
| `/ask` | Hỏi đáp, trả về một lần | có |
| `/ask_stream` | Hỏi đáp, stream từng token (NDJSON) | có |
| `/retrieve` | Chỉ tìm đoạn liên quan | không |
| `/ingest` | Nạp tài liệu: làm sạch, cắt đoạn, embed, lưu | không |
| `/sources` | Liệt kê nguồn trong kho | không |
| `/delete_source` | Xoá mọi đoạn của một nguồn | không |
| `/templates` | Liệt kê mẫu câu hỏi | không |
| `/stats` | Số đoạn, namespace, model, trạng thái Ollama | không |

### `/ask` — hỏi đáp

| Trường | Kiểu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `question` | string | bắt buộc | Câu hỏi |
| `template` | string | `auto` | Tên mẫu, hoặc `auto` để tự chọn |
| `top_k` | int | 4 | Số đoạn ngữ cảnh |
| `namespace` | string | tất cả | Chỉ tìm trong namespace này |

```bash
curl -X POST http://localhost:3000/ask \
  -H 'content-type: application/json' \
  -d '{"question": "Bento là gì?"}'
```

```json
{
  "question": "Bento là gì?",
  "answer": "Bento là gói triển khai được tạo bởi lệnh `bentoml build`.",
  "template": "factoid",
  "contexts": [
    {
      "id": "3ce10f7b0085fb10:0",
      "text": "BentoML là gì BentoML là một framework Python ...",
      "source": "data/sample/bentoml_overview.md",
      "score": 0.5658,
      "namespace": "default"
    }
  ],
  "messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}],
  "timings": {"template_ms": 0.1, "embed_ms": 68.2, "search_ms": 0.1, "generate_ms": 1210.4}
}
```

`messages` là nguyên văn prompt đã gửi cho LLM, `timings` là thời gian từng bước tính bằng mili giây.

### `/retrieve` — chỉ tìm ngữ cảnh, không gọi LLM

Dùng để kiểm tra chất lượng tìm kiếm, hoặc khi bạn muốn tự xử lý phần sinh câu trả lời.

```bash
curl -X POST http://localhost:3000/retrieve \
  -H 'content-type: application/json' \
  -d '{"question": "adaptive batching hoạt động thế nào", "top_k": 2}'
```

### `/ingest` — nạp tài liệu qua API

| Trường | Kiểu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `documents` | list | bắt buộc | Mỗi phần tử có `text`, có thể có `source`, `id`, `metadata` |
| `namespace` | string | `default` | Namespace đích |
| `persist` | bool | `true` | Ghi index ra đĩa sau khi nạp |

```bash
curl -X POST http://localhost:3000/ingest \
  -H 'content-type: application/json' \
  -d '{"documents": [{"text": "Ollama chạy model local trên máy.", "source": "note-1"}], "namespace": "notes"}'
```

```json
{"documents": 1, "chunks": 1, "added": 1, "total_chunks": 7}
```

### `/ask_stream` — hỏi đáp dạng stream

Cùng tham số với `/ask`. Kết quả trả về là NDJSON, mỗi dòng một sự kiện:

```
{"type": "meta", "template": "factoid", "contexts": [...], "messages": [...], "timings": {"embed_ms": 68.2, "search_ms": 0.1, ...}}
{"type": "token", "text": "Bento"}
{"type": "token", "text": " là"}
...
{"type": "done", "timings": {..., "first_token_ms": 36.0, "generate_ms": 252.6}, "no_context": false}
```

Nếu có lỗi giữa chừng thì sự kiện cuối là `{"type": "error", "kind": "ollama" | "input", "message": "..."}`.

```bash
curl -N -X POST http://localhost:3000/ask_stream \
  -H 'content-type: application/json' -d '{"question": "Bento là gì?"}'
```

### `/sources` và `/delete_source`

`/sources` trả về danh sách nguồn trong kho, mỗi phần tử gồm `source`, `namespace`, `chunks`, `words`, `title`, `preview`. `/delete_source` nhận `source` và tuỳ chọn `namespace`, xoá mọi đoạn của nguồn đó rồi ghi index ra đĩa.

```bash
curl -X POST http://localhost:3000/delete_source \
  -H 'content-type: application/json' -d '{"source": "data/sample/rag_notes.md"}'
```

### `/templates` và `/stats`

```bash
curl -X POST http://localhost:3000/templates -H 'content-type: application/json' -d '{}'
curl -X POST http://localhost:3000/stats -H 'content-type: application/json' -d '{}'
```

`/stats` trả về số đoạn, số chiều vector, số đoạn theo từng namespace, tên hai model đang dùng, và trường `ollama` cho biết Ollama có kết nối được không và hai model đã được pull chưa.

### Gọi bằng Python

```python
import bentoml

with bentoml.SyncHTTPClient("http://localhost:3000") as client:
    result = client.ask(question="So sánh RAG và fine-tuning", template="compare")
    print(result["answer"])
    for ctx in result["contexts"]:
        print(ctx["score"], ctx["source"])
```

## Cấu hình

Mọi cấu hình đọc từ biến môi trường (`bentoserve/config.py`):

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OLLAMA_HOST_URL` | `http://localhost:11434` | Địa chỉ Ollama |
| `BENTOSERVE_LLM_MODEL` | `qwen3:1.7b` | Model sinh câu trả lời |
| `BENTOSERVE_EMBEDDING_MODEL` | `embeddinggemma` | Model embedding (đổi thì phải dựng lại index) |
| `BENTOSERVE_INDEX_DIR` | `index` | Thư mục index |
| `BENTOSERVE_CHUNK_SIZE` | `120` | Số từ mỗi đoạn |
| `BENTOSERVE_CHUNK_OVERLAP` | `30` | Số từ chồng lấn |
| `BENTOSERVE_TOP_K` | `4` | Số đoạn ngữ cảnh mặc định |
| `BENTOSERVE_MIN_SCORE` | `0.3` | Điểm cosine tối thiểu để một đoạn được dùng |
| `BENTOSERVE_TEMPERATURE` | `0.2` | Nhiệt độ sinh |
| `BENTOSERVE_MAX_TOKENS` | `512` | Số token tối đa của câu trả lời |
| `BENTOSERVE_OLLAMA_TIMEOUT` | `120` | Timeout (giây) mỗi lần gọi Ollama |

Ví dụ đổi sang model lớn hơn:

```bash
ollama pull qwen3:4b
BENTOSERVE_LLM_MODEL=qwen3:4b bentoml serve service:RAGService
```

Nên chỉnh theo thứ tự sau: kích thước đoạn và độ chồng lấn, rồi `top_k`, rồi `min_score`, sau cùng mới sửa prompt. Dùng `/retrieve` để xem đoạn nào được lấy ra trước khi đổ lỗi cho LLM.

## Mở rộng

### Thêm một mẫu câu hỏi

```python
from bentoserve.templates import QuestionTemplate, default_registry

registry = default_registry()
registry.register(QuestionTemplate(
    name="code_example",
    description="Trả lời kèm đoạn code mẫu.",
    instruction="Trả lời ngắn, kèm một đoạn code Python minh hoạ lấy từ ngữ cảnh.",
    keywords=("ví dụ code", "code mẫu", "code example"),
))
```

Muốn service dùng mẫu này, đăng ký nó trong `RAGService.__init__` ngay sau `default_registry()`, hoặc thêm vào `DEFAULT_TEMPLATES`. Tên mẫu chỉ được chứa chữ thường, số và dấu gạch dưới.

### Thêm định dạng dữ liệu

Thêm đuôi file vào `SUPPORTED_SUFFIXES` trong `data/loader.py` và một nhánh xử lý trong `load_file`. Ví dụ với PDF, đọc text bằng `pypdf` rồi trả về `Document` như các định dạng khác. Các bước sau không cần sửa gì.

### Đổi backend LLM hoặc embedding

`RAGPipeline` chỉ cần hai hàm `embed_fn` và `generate_fn`. Muốn dùng một API khác, viết client mới và truyền vào trong `service.py`, không phải sửa pipeline.

## Đóng gói và chạy bằng Docker

```bash
python scripts/ingest.py data/sample --reset   # Bento sẽ mang theo index/ hiện tại
bentoml build
bentoml containerize rag_service:latest
```

Ollama không nằm trong image. Khi chạy container phải trỏ tới Ollama trên máy host:

```bash
docker run --rm -p 3000:3000 \
  -e OLLAMA_HOST_URL=http://host.docker.internal:11434 \
  rag_service:<tag>
```

Trên Linux thêm `--add-host=host.docker.internal:host-gateway`. `.bentoignore` loại `.venv/` và `tests/` khỏi Bento.

## Kiểm thử

```bash
pytest -q
```

Unit test dùng một hàm embedding giả (băm từ vào vector 64 chiều), nên chạy trong chưa tới một giây và không cần Ollama. Các test bao phủ:

- `test_cleaner.py`: chuẩn hoá NFC, bỏ markdown, giữ nguyên tên biến có dấu gạch dưới
- `test_chunker.py`: cửa sổ chồng lấn, ID ổn định, đọc thư mục có lẫn file không hỗ trợ
- `test_templates.py`: tự chọn mẫu theo câu hỏi tiếng Việt và tiếng Anh, render prompt, đăng ký mẫu mới
- `test_registry.py`: thứ tự cosine, ghi đè ID trùng (kể cả trùng trong cùng một lô), lọc namespace, `min_score`, lệch số chiều, lưu và đọc lại, xoá namespace, liệt kê và xoá nguồn
- `test_rag.py`: chạy trọn luồng nạp rồi hỏi, nạp lại không nhân bản, không gọi LLM khi thiếu ngữ cảnh, thứ tự sự kiện và thời gian của `ask_stream`
- `test_ollama_client.py`: lọc khối `<think>` khi stream, kể cả khi thẻ bị cắt giữa hai token

Kiểm tra với Ollama thật: chạy `bentoml serve service:RAGService`, rồi gọi các lệnh `curl` ở phần [API](#api).

## Xử lý sự cố

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Banner đỏ "Ollama không chạy", API trả 503 | Ollama chưa chạy hoặc chạy ở địa chỉ khác | Chạy `ollama serve`, hoặc đặt `OLLAMA_HOST_URL` đúng địa chỉ |
| Banner vàng "Thiếu model" | Chưa pull model | `ollama pull qwen3:1.7b`, `ollama pull embeddinggemma` |
| Service không khởi động, báo index được build bằng model khác | Đã đổi `BENTOSERVE_EMBEDDING_MODEL` sau khi dựng index | `python scripts/ingest.py <thư mục> --reset` |
| Câu nào cũng ra "Không tìm thấy thông tin liên quan" | Kho rỗng, hoặc `min_score` quá cao | Xem `/stats` để biết số đoạn, bật "Chỉ tìm kiếm" xem điểm, hạ `BENTOSERVE_MIN_SCORE` |
| Trả lời sai dù tài liệu có nội dung | Đoạn đúng không được tìm thấy | Bật "Chỉ tìm kiếm" để kiểm tra; thử giảm `BENTOSERVE_CHUNK_SIZE` hoặc tăng số đoạn |
| Trích dẫn hiện màu xám | Model trích số đoạn không tồn tại | Model 1.7B đôi khi trích sai; dùng model lớn hơn qua `BENTOSERVE_LLM_MODEL` |
| `Address already in use` khi serve | Port 3000 đang bị chiếm | `bentoml serve service:RAGService --port 3001` |
| Container báo không kết nối được Ollama | `localhost` trong container không phải máy host | Chạy với `-e OLLAMA_HOST_URL=http://host.docker.internal:11434` |

## Giới hạn hiện tại

- Chọn mẫu câu hỏi bằng từ khoá. Câu hỏi diễn đạt lạ sẽ rơi về mẫu `default`.
- Cắt đoạn theo số từ, chưa theo câu hay theo heading, nên đôi khi một đoạn bắt đầu giữa câu.
- Tìm kiếm vét cạn trong bộ nhớ, toàn bộ index được nạp vào RAM.
- Xoá được theo nguồn (`/delete_source`) nhưng chưa sửa được nội dung một nguồn tại chỗ. Muốn cập nhật một file thì xoá rồi nạp lại.
- Lịch sử hội thoại chỉ nằm trong trình duyệt, chưa lưu phía server và mỗi câu hỏi được trả lời độc lập, không dựa vào các câu trước.
- `qwen3:1.7b` nhỏ, có lúc trích số đoạn chưa đúng chỗ hoặc trả lời dài hơn yêu cầu. Đổi sang model lớn hơn qua `BENTOSERVE_LLM_MODEL` nếu máy đủ RAM.

## Giấy phép

Apache 2.0, giống BentoML.
