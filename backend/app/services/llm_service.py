"""LLM answer generation service grounded in retrieved document chunks."""

from openai import OpenAI, OpenAIError

from app.core.config import settings

NOT_FOUND_MESSAGE = "I could not find the answer in the uploaded documents."
_PLACEHOLDER_KEYS = {"", "replace-with-your-llm-api-key"}


class LLMServiceError(RuntimeError):
    """Raised when the upstream LLM API fails or is unreachable."""


class LLMService:
    """Calls an OpenAI-compatible LLM API to generate grounded answers."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.LLM_API_KEY).strip()
        self.base_url = (base_url if base_url is not None else settings.LLM_BASE_URL).strip()
        self.model = (model if model is not None else settings.LLM_MODEL).strip()

    def _get_client(self) -> OpenAI:
        """Validate the API key from environment variables and return an OpenAI client."""
        if self.api_key in _PLACEHOLDER_KEYS:
            raise ValueError(
                "LLM_API_KEY is not configured. Copy .env.example to .env and set a valid LLM_API_KEY."
            )
        return OpenAI(api_key=self.api_key, base_url=self.base_url)

    def generate_answer(self, question: str, context_chunks: list[dict]) -> str:
        """Generate an answer strictly grounded in the retrieved document chunks."""
        if not context_chunks:
            return NOT_FOUND_MESSAGE

        formatted_context = "\n\n".join(
            f"[Source: {chunk['filename']}, Page {chunk['page_number']}]\n{chunk['text']}"
            for chunk in context_chunks
        )

        system_prompt = (
            "You are DocuMind, a helpful document question-answering assistant. "
            "Answer the user's question using ONLY the provided document excerpts. "
            "Cite the filename and page number for the information you use. "
            f"If the answer is not present in the provided excerpts, reply with exactly: "
            f'"{NOT_FOUND_MESSAGE}"'
        )

        user_prompt = (
            f"Document excerpts:\n{formatted_context}\n\n"
            f"Question: {question}\n\n"
            "Answer based only on the excerpts above:"
        )

        client = self._get_client()
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
            )
        except OpenAIError as exc:
            raise LLMServiceError(
                "Unable to generate an answer from the configured LLM provider. "
                "Please verify LLM_API_KEY, LLM_BASE_URL, and LLM_MODEL."
            ) from exc

        content = response.choices[0].message.content
        return content.strip() if content else NOT_FOUND_MESSAGE
