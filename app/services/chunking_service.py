import re

import tiktoken

from app.config import settings

PAGE_SEPARATOR = "\n\n--- PAGE BREAK ---\n\n"


class ChunkingService:
    def __init__(self):
        self.encoding = tiktoken.get_encoding("cl100k_base")
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap

    def chunk_text(
        self, text: str, page_texts: list[str] | None = None
    ) -> list[dict]:
        page_map = self._build_page_map(page_texts) if page_texts else None
        sentences = re.split(r"(?<=[.!?])\s+", text)
        chunks: list[dict] = []
        current_sentences: list[str] = []
        current_tokens = 0

        for sentence in sentences:
            sentence_tokens = len(self.encoding.encode(sentence))

            if current_tokens + sentence_tokens > self.chunk_size and current_sentences:
                chunk_text = " ".join(current_sentences)
                chunks.append(
                    {
                        "content": chunk_text,
                        "token_count": current_tokens,
                        "chunk_index": len(chunks),
                        "page_number": self._find_page(chunk_text, page_map),
                    }
                )

                overlap_sentences: list[str] = []
                overlap_tokens = 0
                for s in reversed(current_sentences):
                    s_tokens = len(self.encoding.encode(s))
                    if overlap_tokens + s_tokens > self.chunk_overlap:
                        break
                    overlap_sentences.insert(0, s)
                    overlap_tokens += s_tokens

                current_sentences = overlap_sentences
                current_tokens = overlap_tokens

            current_sentences.append(sentence)
            current_tokens += sentence_tokens

        if current_sentences:
            chunk_text = " ".join(current_sentences)
            chunks.append(
                {
                    "content": chunk_text,
                    "token_count": current_tokens,
                    "chunk_index": len(chunks),
                    "page_number": self._find_page(chunk_text, page_map),
                }
            )

        return chunks

    def _build_page_map(self, page_texts: list[str]) -> list[tuple[int, str]]:
        return [(i + 1, text) for i, text in enumerate(page_texts)]

    def _find_page(
        self, chunk_text: str, page_map: list[tuple[int, str]] | None
    ) -> int | None:
        if not page_map:
            return None
        first_sentence = chunk_text[:100]
        for page_num, page_text in page_map:
            if first_sentence in page_text:
                return page_num
        return None
