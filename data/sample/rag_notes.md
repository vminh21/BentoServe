# Retrieval-Augmented Generation

Retrieval-Augmented Generation (RAG) is a pattern where a language model answers a question using passages retrieved from an external document collection. The pipeline has two phases. In the indexing phase, documents are cleaned, split into chunks and converted to embedding vectors. In the query phase, the question is embedded, the closest chunks are retrieved by cosine similarity, and the chunks are inserted into a prompt template that is sent to the language model.

Compared with fine-tuning, RAG keeps knowledge outside the model, so documents can be updated without retraining. The trade-off is that answer quality depends heavily on retrieval quality: if the right chunk is not retrieved, the model cannot use it.

How to tune a RAG system: first adjust the chunk size and overlap, then the number of retrieved chunks (top_k), then the minimum similarity score, and only after that change the prompt template.
