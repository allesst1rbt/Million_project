import io
import logging

import pdfplumber
from pdf2image import convert_from_bytes

from app.services.image_service import ImageService

logger = logging.getLogger(__name__)


class PdfService:
    def __init__(self):
        self.image_service = ImageService()

    async def extract_text(
        self, file_bytes: bytes
    ) -> tuple[str, list[str], int]:
        """Extract text from PDF.

        Returns:
            Tuple of (full_text, page_texts, page_count).
        """
        page_texts: list[str] = []

        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            page_count = len(pdf.pages)

            for i, page in enumerate(pdf.pages):
                text = page.extract_text()

                if text and text.strip():
                    page_texts.append(text.strip())
                else:
                    logger.info(
                        "Page %d has no extractable text, using Claude Vision",
                        i + 1,
                    )
                    page_image = self._page_to_image(file_bytes, i)
                    if page_image:
                        description = await self.image_service.analyze_image(
                            page_image, "image/png"
                        )
                        page_texts.append(description)
                    else:
                        page_texts.append("")

        full_text = "\n\n".join(page_texts)
        return full_text, page_texts, page_count

    def _page_to_image(self, pdf_bytes: bytes, page_index: int) -> bytes | None:
        try:
            images = convert_from_bytes(
                pdf_bytes,
                first_page=page_index + 1,
                last_page=page_index + 1,
                dpi=200,
            )
            if images:
                buf = io.BytesIO()
                images[0].save(buf, format="PNG")
                return buf.getvalue()
        except Exception:
            logger.exception("Failed to convert PDF page %d to image", page_index + 1)
        return None
