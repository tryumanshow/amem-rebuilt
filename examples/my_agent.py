"""Put the memory around your own function: look something up before the answer, store the turn after it."""

from datetime import UTC, datetime

from amem import AgenticMemory, SqliteNoteStore
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder


def my_agent(prompt: str) -> str:
    """Your own code goes here. This stand-in only shows what it was given."""
    print(prompt)
    return "I see."


def chat(memory: AgenticMemory, question: str) -> str:
    notes = "\n".join(f"- {found.note.content}" for found in memory.retrieve(question, k=5))
    answer = my_agent(f"{question}\nNotes:\n{notes}")
    memory.add(f"User: {question} Assistant: {answer}", time=f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
    return answer


memory = AgenticMemory(OpenAIModel("gpt-4o-mini"), SentenceEncoder(), SqliteNoteStore("agent.db"))
chat(memory, "I have a border collie called Rex.")
chat(memory, "What breed is my dog?")
