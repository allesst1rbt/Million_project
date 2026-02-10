import base64

import anthropic

from app.config import settings

IMAGE_ANALYSIS_PROMPT = (
    "Analyze this image in detail. Describe all visible text, diagrams, charts, "
    "tables, and visual content. If there is text, transcribe it exactly. Provide "
    "a comprehensive description suitable for search indexing."
)


class ImageService:
    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model

    async def analyze_image(self, image_bytes: bytes, media_type: str) -> str:
        b64_data = base64.b64encode(image_bytes).decode("utf-8")

        message = await self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": IMAGE_ANALYSIS_PROMPT,
                        },
                    ],
                }
            ],
        )
        return message.content[0].text
