from dataclasses import dataclass


@dataclass(frozen=True)
class TranslationProposal:
    text: str
    provider: str
    confidence: float | None = None


class TranslationProvider:
    name = "abstract"

    def propose(self, text: str, source_language: str, target_language: str, context_key: str = "") -> TranslationProposal:
        raise NotImplementedError


class ManualTranslationProvider(TranslationProvider):
    """Safe default used until an AI provider is explicitly configured."""

    name = "manual"

    def propose(self, text, source_language, target_language, context_key=""):
        return TranslationProposal(text=text, provider=self.name)
