"""Ask a real model what the memory holds, through the OpenAI API."""

from amem import AgenticMemory
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder

memory = AgenticMemory(OpenAIModel("gpt-4o-mini"), SentenceEncoder())
memory.add("Nora says: I have started taking photos.", time="3 October, 2023")
memory.add("Nora says: One of my photos won a prize!", time="14 November, 2023")
print(memory.answer("Which hobby did Nora start?").text)
