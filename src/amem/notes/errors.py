"""Errors the package raises. A wrong argument raises `ValueError` or `TypeError` instead."""

__all__ = ["AmemError", "EncoderError", "ModelCallError", "ModelReplyError", "StoreConflictError", "StoreError"]


class AmemError(Exception):
    """Any failure of the package that is not a wrong argument."""


class ModelCallError(AmemError):
    """The language model could not be reached or refused the call."""


class ModelReplyError(AmemError):
    """The language model answered, but the reply is empty, cut off or not in the asked form."""


class EncoderError(AmemError):
    """The text encoder returned vectors that cannot be used."""


class StoreError(AmemError):
    """The store cannot be read or written, or belongs to another encoder."""


class StoreConflictError(StoreError):
    """Another writer changed the store meanwhile; nothing was written."""
