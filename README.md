# BentoServe

BentoServe là một service hỏi đáp trên tài liệu (RAG), chạy bằng [BentoML](https://github.com/bentoml/BentoML). Bạn đưa vào một thư mục tài liệu Markdown, text hoặc JSONL. Service làm sạch, cắt đoạn, tạo embedding và lưu vào một kho ngữ cảnh. Khi có câu hỏi, service tìm các đoạn liên quan nhất, ghép chúng vào một mẫu câu hỏi phù hợp rồi gửi cho LLM để trả lời, kèm theo đoạn trích làm nguồn.

Cả embedding lẫn sinh câu trả lời đều chạy local qua [Ollama](https://ollama.com):

| Vai trò | Model mặc định | Ghi chú |
|---|---|---|
| Embedding | `embeddinggemma` | 768 chiều, đa ngôn ngữ, tiếng Việt dùng được |
| Sinh câu trả lời | `qwen3:1.7b` | Tắt chế độ thinking để trả lời nhanh |

Không cần GPU, không cần API key, không cần tải model qua Hugging Face.

## Mục lục

- [Kiến trúc](#kiến-trúc)
- [Luồng pipeline](#luồng-pipeline)
- [Các thành phần](#các-thành-phần)
- [Cài đặt](#cài-đặt)
- [Nạp dữ liệu](#nạp-dữ-liệu)
- [Chạy service](#chạy-service)
- [API](#api)
- [Cấu hình](#cấu-hình)
- [Mở rộng](#mở-rộng)
- [Đóng gói và chạy bằng Docker](#đóng-gói-và-chạy-bằng-docker)
- [Kiểm thử](#kiểm-thử)
- [Giới hạn hiện tại](#giới-hạn-hiện-tại)

## Kiến trúc

```
BentoServe/
├── service.py                 # BentoML service: các endpoint HTTP
├── bentoserve/
│   ├── config.py              # đọc cấu hình từ biến môi trường
│   ├── ollama_client.py       # gọi Ollama: /api/embed và /api/chat
│   ├── rag.py                 # RAGPipeline: nối các bước lại với nhau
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
2. **Làm sạch** (`data/cleaner.py`). Chuẩn hoá Unicode về NFC. Bước này quan trọng với tiếng Việt, vì cùng một chữ "ệ" có thể được lưu ở hai dạng byte khác nhau, và embedding sẽ coi chúng là hai thứ khác nhau. Sau đó bỏ thẻ HTML, ảnh, cú pháp link, heading, gạch đầu dòng, dấu nhấn mạnh, và gom khoảng trắng thừa. Tên biến như `max_batch_size` được giữ nguyên.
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

`RAGPipeline` nhận vào registry, template registry, một hàm `embed_fn(list[str]) -> np.ndarray` và một hàm `generate_fn(messages) -> str`. Có ba phương thức chính: `ingest`/`ingest_texts`, `retrieve` và `ask`. Pipeline không import BentoML hay Ollama, nên dùng được trong notebook hoặc script riêng:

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

Service lắng nghe ở `http://localhost:3000`. Mở trình duyệt vào địa chỉ đó để xem Swagger UI. Nếu chưa có `index/` thì service vẫn khởi động với kho rỗng, và bạn nạp dữ liệu qua `/ingest`.

## API

Tất cả endpoint nhận `POST` với body JSON.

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
  ]
}
```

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

### `/templates` và `/stats`

```bash
curl -X POST http://localhost:3000/templates -H 'content-type: application/json' -d '{}'
curl -X POST http://localhost:3000/stats -H 'content-type: application/json' -d '{}'
```

`/stats` trả về số đoạn, số chiều vector, số đoạn theo từng namespace và tên hai model đang dùng.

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
- `test_registry.py`: thứ tự cosine, ghi đè ID trùng (kể cả trùng trong cùng một lô), lọc namespace, `min_score`, lệch số chiều, lưu và đọc lại, xoá namespace
- `test_rag.py`: chạy trọn luồng nạp rồi hỏi, nạp lại không nhân bản, không gọi LLM khi thiếu ngữ cảnh

Kiểm tra với Ollama thật: chạy `bentoml serve service:RAGService`, rồi gọi các lệnh `curl` ở phần [API](#api).

## Giới hạn hiện tại

- Chọn mẫu câu hỏi bằng từ khoá. Câu hỏi diễn đạt lạ sẽ rơi về mẫu `default`.
- Cắt đoạn theo số từ, chưa theo câu hay theo heading, nên đôi khi một đoạn bắt đầu giữa câu.
- Tìm kiếm vét cạn trong bộ nhớ, toàn bộ index được nạp vào RAM.
- Chưa có xoá tài liệu qua API. Hiện chỉ xoá được bằng `ContextRegistry.clear(namespace)` trong code, hoặc dựng lại bằng `--reset`.
- `qwen3:1.7b` nhỏ, có lúc trích số đoạn chưa đúng chỗ hoặc trả lời dài hơn yêu cầu. Đổi sang model lớn hơn qua `BENTOSERVE_LLM_MODEL` nếu máy đủ RAM.

## Giấy phép

Apache 2.0, giống BentoML.
