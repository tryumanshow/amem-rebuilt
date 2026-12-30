"""SBERT similarity (Eq. 24 and 25)."""

from amem.language._encoding import encode_texts
from amem.language.contracts import TextEncoder
from amem.notes._checks import check_text
from amem.notes.similarity import cosine_similarity

__all__ = ["sbert_similarity"]


# Our choice: the encoder is an argument, because the paper does not name the one it used for this score.
def sbert_similarity(prediction: str, reference: str, encoder: TextEncoder) -> float:
    """Cosine similarity of the sentence embeddings of two texts.

    Args:
        prediction: The predicted answer.
        reference: The reference answer.
        encoder: The sentence encoder.

    Returns:
        The similarity from -1 to 1.

    Raises:
        TypeError: If a text is not text or `encoder` cannot encode.
        EncoderError: If the encoder fails or returns unusable vectors.
    """
    texts = [check_text("prediction", prediction), check_text("reference", reference)]
    if isinstance(encoder, str) or not callable(getattr(encoder, "encode", None)):
        raise TypeError("encoder must be a TextEncoder")
    left, right = encode_texts(encoder, texts)
    return cosine_similarity(left, right)
