"""Constants of the paper and the settings of a memory."""

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, get_args

__all__ = [
    "DEFAULT_K",
    "EMBEDDING_MODEL",
    "RETRIEVAL_K",
    "Category",
    "Fidelity",
    "MemorySettings",
    "NeighborUpdates",
    "Variant",
    "retrieval_k",
]

logger = logging.getLogger(__name__)

Category = Literal["multi_hop", "temporal", "open_domain", "single_hop", "adversarial"]
Variant = Literal["full", "without_evolution", "without_links_and_evolution"]
NeighborUpdates = Literal["by_position", "complete_only"]
Fidelity = Literal["paper", "official_links", "official"]

# Paper Table 3: whether a variant generates links, and whether it evolves notes.
VARIANT_STEPS: Mapping[Variant, tuple[bool, bool]] = {
    "full": (True, True),
    "without_evolution": (True, False),
    "without_links_and_evolution": (False, False),
}

# Paper §4.2: k=10 is the general number of memories to select.
DEFAULT_K: int = 10

# Paper §4.2: the text encoder of all experiments.
EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

# Paper Table 8: k per model and question category.
RETRIEVAL_K: Mapping[str, Mapping[Category, int]] = {
    "GPT-4o-mini": {
        "multi_hop": 40,  # Paper Table 8, GPT-4o-mini, multi hop
        "temporal": 40,  # Paper Table 8, GPT-4o-mini, temporal
        "open_domain": 50,  # Paper Table 8, GPT-4o-mini, open domain
        "single_hop": 50,  # Paper Table 8, GPT-4o-mini, single hop
        "adversarial": 40,  # Paper Table 8, GPT-4o-mini, adversarial
    },
    "GPT-4o": {
        "multi_hop": 40,  # Paper Table 8, GPT-4o, multi hop
        "temporal": 40,  # Paper Table 8, GPT-4o, temporal
        "open_domain": 50,  # Paper Table 8, GPT-4o, open domain
        "single_hop": 50,  # Paper Table 8, GPT-4o, single hop
        "adversarial": 40,  # Paper Table 8, GPT-4o, adversarial
    },
    "Qwen2.5-1.5b": {
        "multi_hop": 10,  # Paper Table 8, Qwen2.5-1.5b, multi hop
        "temporal": 10,  # Paper Table 8, Qwen2.5-1.5b, temporal
        "open_domain": 10,  # Paper Table 8, Qwen2.5-1.5b, open domain
        "single_hop": 10,  # Paper Table 8, Qwen2.5-1.5b, single hop
        "adversarial": 10,  # Paper Table 8, Qwen2.5-1.5b, adversarial
    },
    "Qwen2.5-3b": {
        "multi_hop": 10,  # Paper Table 8, Qwen2.5-3b, multi hop
        "temporal": 10,  # Paper Table 8, Qwen2.5-3b, temporal
        "open_domain": 50,  # Paper Table 8, Qwen2.5-3b, open domain
        "single_hop": 10,  # Paper Table 8, Qwen2.5-3b, single hop
        "adversarial": 10,  # Paper Table 8, Qwen2.5-3b, adversarial
    },
    "Llama3.2-1b": {
        "multi_hop": 10,  # Paper Table 8, Llama3.2-1b, multi hop
        "temporal": 10,  # Paper Table 8, Llama3.2-1b, temporal
        "open_domain": 10,  # Paper Table 8, Llama3.2-1b, open domain
        "single_hop": 10,  # Paper Table 8, Llama3.2-1b, single hop
        "adversarial": 10,  # Paper Table 8, Llama3.2-1b, adversarial
    },
    "Llama3.2-3b": {
        "multi_hop": 10,  # Paper Table 8, Llama3.2-3b, multi hop
        "temporal": 20,  # Paper Table 8, Llama3.2-3b, temporal
        "open_domain": 10,  # Paper Table 8, Llama3.2-3b, open domain
        "single_hop": 10,  # Paper Table 8, Llama3.2-3b, single hop
        "adversarial": 10,  # Paper Table 8, Llama3.2-3b, adversarial
    },
}


def retrieval_k(model_name: str, category: Category) -> int:
    """Number of notes to retrieve for a question category with a model (Table 8).

    Args:
        model_name: Name of the language model as in Table 8; upper and lower case are the same.
        category: Question category.

    Returns:
        The k of Table 8, or 10 for a model or category the table does not list. An unlisted model logs a warning.

    Raises:
        TypeError: If `model_name` or `category` is not text.
    """
    if not isinstance(model_name, str):
        raise TypeError(f"model_name must be text, not {type(model_name).__name__}")
    if not isinstance(category, str):
        raise TypeError(f"category must be text, not {type(category).__name__}")
    for listed_name, k_by_category in RETRIEVAL_K.items():
        if listed_name.lower() == model_name.strip().lower():
            return k_by_category.get(category, DEFAULT_K)
    logger.warning("%r is not a model name of Table 8 (%s): k is %d", model_name, ", ".join(RETRIEVAL_K), DEFAULT_K)
    return DEFAULT_K


@dataclass(frozen=True)
class MemorySettings:
    """How a memory is built.

    Attributes:
        variant: The full method or one of the two reduced configurations of Table 3.
        neighbor_count: How many existing notes a new note is compared with (k of Eq. 5).
        neighbor_updates: What to do with updates that are not one per neighbor, so that nothing says which neighbor
            each one is for. `by_position` gives the first to the nearest neighbor and so on; `complete_only` leaves
            all neighbors as they are.

    Raises:
        TypeError: If `neighbor_count` is not a whole number.
        ValueError: If `variant` or `neighbor_updates` is unknown or `neighbor_count` is below 1.
    """

    variant: Variant = "full"
    # Our choice: 10 neighbors for a new note. Eq. 5 leaves k open, and 10 is the general value of §4.2.
    neighbor_count: int = DEFAULT_K
    # Our choice: updates go to the neighbors by position, also when there are too few or too many. The paper does not
    # say what to do then, and nothing in the reply names the neighbor.
    neighbor_updates: NeighborUpdates = "by_position"

    @property
    def has_links(self) -> bool:
        """Whether new notes are linked."""
        has_links, _ = VARIANT_STEPS[self.variant]
        return has_links

    @property
    def has_evolution(self) -> bool:
        """Whether the neighbors of new notes evolve."""
        _, has_evolution = VARIANT_STEPS[self.variant]
        return has_evolution

    def __post_init__(self) -> None:
        """Check the settings."""
        for field_name, choices in (("variant", get_args(Variant)), ("neighbor_updates", get_args(NeighborUpdates))):
            if getattr(self, field_name) not in choices:
                raise ValueError(f"{field_name} must be one of {', '.join(choices)}, not {getattr(self, field_name)!r}")
        if isinstance(self.neighbor_count, bool) or not isinstance(self.neighbor_count, int):
            raise TypeError(f"neighbor_count must be a whole number, not {type(self.neighbor_count).__name__}")
        if self.neighbor_count < 1:  # a search needs at least one neighbor
            raise ValueError(f"neighbor_count must be at least 1, not {self.neighbor_count}")
