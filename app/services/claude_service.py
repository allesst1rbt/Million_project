import anthropic

from app.config import settings

IDEA_EXPANSION_SYSTEM_PROMPT = (
    "You are a research assistant. Given a brief concept or idea, expand it into "
    "a detailed 2-3 paragraph description that covers related concepts, terminology, "
    "themes, and implications. This description will be used for semantic search, "
    "so be thorough and use varied vocabulary. Write in the same language as the "
    "user's input."
)


class ClaudeService:
    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model

    async def expand_idea(self, idea: str) -> str:
        message = await self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=IDEA_EXPANSION_SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": idea},
            ],
        )
        return message.content[0].text
