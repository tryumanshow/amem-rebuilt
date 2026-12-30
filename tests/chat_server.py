"""A chat completions service on this machine that answers from a list."""

import json
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


def make_completion(content: str | None, finish_reason: str = "stop", refusal: str | None = None) -> dict[str, Any]:
    message = {"role": "assistant", "content": content, "refusal": refusal}
    return {
        "id": "c1",
        "object": "chat.completion",
        "created": 1,
        "model": "served-model",
        "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 11, "completion_tokens": 5, "total_tokens": 16},
    }


@dataclass
class ChatServer:
    url: str = ""
    bodies: list[dict[str, Any]] = field(default_factory=list)


@contextmanager
def run_chat_server(*answers: tuple[int, dict[str, Any]], delay_seconds: float = 0.0) -> Iterator[ChatServer]:
    """Answer the n-th request with the n-th status and body; the last one repeats."""
    chat_server = ChatServer()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            chat_server.bodies.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            status, payload = answers[min(len(chat_server.bodies), len(answers)) - 1]
            time.sleep(delay_seconds)
            encoded = json.dumps(payload).encode()
            try:
                self.send_response(status)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
            except OSError:
                self.close_connection = True

        def log_message(self, *arguments: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    chat_server.url = f"http://127.0.0.1:{server.server_port}/v1"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield chat_server
    finally:
        server.shutdown()
        server.server_close()
