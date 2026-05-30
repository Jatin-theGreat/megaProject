"""Objective 3: retrieval-augmented command suggestion engine."""

from __future__ import annotations

from collections import Counter
import math

from inlinecli.cache import PrefixCache
from inlinecli.domain import (
    CommandRecord,
    RetrievedCommand,
    ShellContext,
    SuggestionResult,
)
from inlinecli.kb import CommandKnowledgeBase
from inlinecli.text import command_tool, completion_for, normalize_space, tokenize


class PurePythonTfidfIndex:
    """Small pure-Python vector index suitable for offline Kali demos."""

    def __init__(self, records: list[CommandRecord]):
        if not records:
            raise ValueError("at least one command record is required")

        self.records = records
        self.idf = self._build_idf(records)
        self.vectors = [self._vectorize(record.searchable_text()) for record in records]

    def search(self, query: str, top_k: int = 3) -> list[RetrievedCommand]:
        """Return the top-K records ranked by cosine similarity."""

        query_vector = self._vectorize(query)
        scored: list[RetrievedCommand] = []

        for record, vector in zip(self.records, self.vectors):
            score = self._cosine(query_vector, vector)
            if score > 0:
                scored.append(RetrievedCommand(record=record, score=score))

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def _build_idf(self, records: list[CommandRecord]) -> dict[str, float]:
        document_frequency: Counter[str] = Counter()
        for record in records:
            document_frequency.update(set(tokenize(record.searchable_text())))

        doc_count = len(records)
        return {
            token: math.log((1 + doc_count) / (1 + freq)) + 1.0
            for token, freq in document_frequency.items()
        }

    def _vectorize(self, text: str) -> dict[str, float]:
        tokens = tokenize(text)
        if not tokens:
            return {}

        counts = Counter(tokens)
        total = float(sum(counts.values()))
        return {
            token: (count / total) * self.idf.get(token, 1.0)
            for token, count in counts.items()
        }

    def _cosine(self, left: dict[str, float], right: dict[str, float]) -> float:
        if not left or not right:
            return 0.0

        dot = sum(value * right.get(token, 0.0) for token, value in left.items())
        if dot == 0:
            return 0.0

        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return dot / (left_norm * right_norm)


class RetrievalAugmentedCommandEngine:
    """Two-tier suggestion engine: cache first, retrieval generation second."""

    def __init__(
        self,
        knowledge_base: CommandKnowledgeBase,
        cache: PrefixCache | None = None,
        top_k: int = 3,
        minimum_score: float = 0.01,
    ) -> None:
        self.knowledge_base = knowledge_base
        self.cache = cache
        self.top_k = top_k
        self.minimum_score = minimum_score
        self.index = PurePythonTfidfIndex(knowledge_base.records)

    def get_suggestion(self, ctx: ShellContext) -> SuggestionResult | None:
        """Return a suggestion using cache first and RAG retrieval second."""

        if self.cache:
            cached = self.cache.lookup(ctx.partial_cmd)
            if cached:
                return SuggestionResult(
                    suggestion=cached.suggested_command,
                    completion=self.cache.completion_for_prefix(ctx.partial_cmd, cached),
                    source="cache",
                    confidence=cached.confidence_score,
                    retrieved=[],
                )

        retrieved = self.retrieve(ctx)
        if not retrieved or retrieved[0].score < self.minimum_score:
            return None

        suggestion = self.generate(ctx, retrieved)
        if not suggestion:
            return None

        confidence = self._confidence(ctx.partial_cmd, suggestion, retrieved[0].score)
        return SuggestionResult(
            suggestion=suggestion,
            completion=completion_for(ctx.partial_cmd, suggestion),
            source="rag",
            confidence=confidence,
            retrieved=retrieved,
        )

    def retrieve(self, ctx: ShellContext) -> list[RetrievedCommand]:
        """Retrieve top-K command records for the current context."""

        query = self._build_query(ctx)
        retrieved = self.index.search(query, self.top_k * 4)
        return self._rerank_for_prefix(ctx.partial_cmd, retrieved)[: self.top_k]

    def generate(
        self, ctx: ShellContext, retrieved: list[RetrievedCommand]
    ) -> str | None:
        """Generate a grounded suggestion from retrieved command patterns."""

        partial = normalize_space(ctx.partial_cmd)
        if not retrieved:
            return None

        partial_tool = command_tool(partial)
        for item in retrieved:
            candidate = normalize_space(item.record.command)
            if not candidate:
                continue
            if partial and candidate.startswith(partial):
                return candidate
            if partial_tool and command_tool(candidate) == partial_tool:
                return candidate

        if partial:
            return normalize_space(retrieved[0].record.command)
        return normalize_space(retrieved[0].record.command)

    def _build_query(self, ctx: ShellContext) -> str:
        return ctx.to_query_text()

    def _rerank_for_prefix(
        self, partial: str, retrieved: list[RetrievedCommand]
    ) -> list[RetrievedCommand]:
        partial_norm = normalize_space(partial)
        partial_tool = command_tool(partial_norm)

        reranked: list[RetrievedCommand] = []
        for item in retrieved:
            command = normalize_space(item.record.command)
            bonus = 0.0
            if partial_norm and command.startswith(partial_norm):
                bonus += 1.0
            elif partial_tool and command_tool(command) == partial_tool:
                bonus += 0.45

            reranked.append(
                RetrievedCommand(record=item.record, score=item.score + bonus)
            )

        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked

    def _confidence(self, partial: str, suggestion: str, retrieval_score: float) -> float:
        confidence = min(0.99, max(0.05, retrieval_score))
        if suggestion.startswith(str(partial)):
            confidence = min(0.99, confidence + 0.25)
        return round(confidence, 4)
