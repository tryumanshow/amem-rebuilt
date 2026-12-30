"""Checks of the arguments of public functions; every message names the argument."""

import math
from collections.abc import Sequence

__all__ = ["check_count", "check_seconds", "check_text", "check_texts"]


def check_text(argument_name: str, text: object, *, may_be_blank: bool = True) -> str:
    """Accept text that can be stored.

    Args:
        argument_name: Name of the argument, for the message.
        text: The argument.
        may_be_blank: Whether text without a visible character is accepted.

    Returns:
        The same text.

    Raises:
        TypeError: If the argument is not text.
        ValueError: If it is blank and may not be, or holds half of a surrogate pair.
    """
    if not isinstance(text, str):
        raise TypeError(f"{argument_name} must be text, not {type(text).__name__}")
    if not may_be_blank and not text.strip():
        raise ValueError(f"{argument_name} must not be blank")
    try:
        text.encode()
    except UnicodeEncodeError as error:
        raise ValueError(f"{argument_name} holds a character that is not valid Unicode text") from error
    return text


def check_texts(argument_name: str, texts: object) -> tuple[str, ...]:
    """Accept a sequence of texts.

    Args:
        argument_name: Name of the argument, for the message.
        texts: The argument.

    Returns:
        The texts.

    Raises:
        TypeError: If the argument is a single text, no sequence, or holds something else than text.
    """
    if isinstance(texts, str) or not isinstance(texts, Sequence):
        raise TypeError(f"{argument_name} must be a sequence of texts, not {type(texts).__name__}")
    return tuple(check_text(argument_name, text) for text in texts)


def check_count(argument_name: str, count: object, minimum: int = 1) -> int:
    """Accept a whole number from a minimum on.

    Args:
        argument_name: Name of the argument, for the message.
        count: The argument.
        minimum: The smallest number accepted.

    Returns:
        The number.

    Raises:
        TypeError: If the argument is not a whole number.
        ValueError: If it is below the minimum.
    """
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{argument_name} must be a whole number, not {type(count).__name__}")
    if count < minimum:
        raise ValueError(f"{argument_name} must be at least {minimum}, not {count}")
    return count


def check_seconds(argument_name: str, seconds: object) -> float:
    """Accept a length of time.

    Args:
        argument_name: Name of the argument, for the message.
        seconds: The argument.

    Returns:
        The seconds.

    Raises:
        TypeError: If the argument is not a number.
        ValueError: If it is not above 0 and finite.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int | float):
        raise TypeError(f"{argument_name} must be a number, not {type(seconds).__name__}")
    if not 0 < seconds < math.inf:
        raise ValueError(f"{argument_name} must be above 0 and finite, not {seconds}")
    return float(seconds)
