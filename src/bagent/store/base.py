from typing import Protocol


Message = dict[str, str]


class SessionStore(Protocol):
    def load_messages(self, session_id: str) -> list[Message]:
        ...

    def append_message(self, session_id: str, role: str, content: str) -> None:
        ...
