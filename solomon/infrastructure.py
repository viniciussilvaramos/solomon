from typing import Any, Literal
import tiktoken
from agent_framework import (
    TokenizerProtocol,
    TruncationStrategy,
    SlidingWindowStrategy,
    SelectiveToolCallCompactionStrategy,
    TokenBudgetComposedStrategy,
    SummarizationStrategy, SupportsChatGetResponse, CompactionStrategy,
)
from solomon.config import Config


class TiktokenTokenizer(TokenizerProtocol):
    """TokenizerProtocol implementation backed by tiktoken's o200k_base (gpt-4.1 and up default) encoding."""

    def __init__(self, *, encoding_name: str = "o200k_base", model: str | None = None) -> None:
        if model is not None:
            self._encoding = tiktoken.encoding_for_model(model)
        else:
            self._encoding: Any = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text: str) -> int:
        return len(self._encoding.encode(text))


def get_compaction_strategy(
        strategy_type: Literal["budget", "truncation", "sliding_window", "tool_selective", "summarization"],
        tokenizer: TokenizerProtocol,
        client: SupportsChatGetResponse[Any] = None,
        **kwargs: Any,
) -> Any:
    """Returns a compaction strategy using the provided tokenizer."""

    match strategy_type:
        case "budget":
            strategies: list[CompactionStrategy] = [
                SelectiveToolCallCompactionStrategy(keep_last_tool_call_groups=kwargs.get("keep_last_tools", 1)),
            ]

            # Inject summarization into the budget sequence if enabled and client provided
            if kwargs.get("summarization_enabled", False) and client is not None:
                strategies.append(
                    SummarizationStrategy(
                        client=client,
                        target_count=kwargs.get("summarization_target", 4),
                        threshold=kwargs.get("summarization_threshold", 2),
                    )
                )

            strategies.append(
                SlidingWindowStrategy(keep_last_groups=kwargs.get("keep_last_groups", 10), preserve_system=True)
            )

            return TokenBudgetComposedStrategy(
                token_budget=kwargs.get("token_budget", 30000),
                tokenizer=tokenizer,
                strategies=strategies,
            )

        case "summarization":
            if client is None:
                raise ValueError("SummarizationStrategy requires a client.")
            return SummarizationStrategy(
                client=client,
                target_count=kwargs.get("summarization_target", 4),
                threshold=kwargs.get("summarization_threshold", 2),
            )

        case "truncation":
            return TruncationStrategy(
                max_n=kwargs.get("max_n", 10),
                compact_to=kwargs.get("compact_to", 5),
                tokenizer=tokenizer,
                preserve_system=True,
            )

        case "sliding_window":
            return SlidingWindowStrategy(
                keep_last_groups=kwargs.get("keep_last_groups", 10),
                preserve_system=True,
            )

        case "tool_selective":
            return SelectiveToolCallCompactionStrategy(
                keep_last_tool_call_groups=kwargs.get("keep_last_tools", 0)
            )

        case _:
            raise ValueError(f"Unsupported strategy_type: {strategy_type}")


def get_tokenizer() -> TiktokenTokenizer:
    """Returns the default TiktokenTokenizer instance."""
    return TiktokenTokenizer()


def get_strategy_from_config(client: Any) -> Any:
    """
    Resolves the compaction strategy by reading parameters from the global Config.
    Returns None if compaction is disabled.
    """
    if not Config.get("compaction_enabled", True):
        return None

    tokenizer = get_tokenizer()
    strategy_type = Config.get("compaction_strategy", "summarization")

    params = {
        "token_budget": Config.get("compaction_token_budget", 30000),
        "keep_last_tools": Config.get("compaction_keep_last_tools", 1),
        "keep_last_groups": Config.get("compaction_keep_last_groups", 10),
        "max_n": Config.get("compaction_max_n", 10),
        "compact_to": Config.get("compaction_compact_to", 5),
        "summarization_enabled": Config.get("summarization_enabled", True),
        "summarization_target": Config.get("summarization_target", 10),
        "summarization_threshold": Config.get("summarization_threshold", 5),
    }

    return get_compaction_strategy(strategy_type, tokenizer, client=client, **params)
