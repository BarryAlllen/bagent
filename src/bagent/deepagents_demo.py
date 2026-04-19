import argparse
from typing import Any

from deepagents import create_deep_agent
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_openai import ChatOpenAI

from bagent.settings import get_settings
from bagent.store import SessionStore, create_session_store

settings = get_settings()


def build_model(
    model: str,
    temperature: float,
) -> ChatOpenAI:
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=settings.model.api_key.get_secret_value(),
        base_url=settings.model.base_url,
        streaming=True,
    )


def build_agent(model: str, temperature: float) -> Any:
    llm = build_model(model=model, temperature=temperature)
    return create_deep_agent(
        name=settings.app.agent_name,
        model=llm,
        system_prompt=settings.chat.system_prompt,
    )


def extract_text(token: Any) -> str:
    content = getattr(token, "content", "")
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "".join(parts)

    text_method = getattr(token, "text", None)
    if callable(text_method):
        text = text_method()
        if text:
            return str(text)

    return ""


def stream_answer(agent: Any, messages: list[dict[str, str]]) -> str:
    answer_parts: list[str] = []

    # 通过 deepagents 的消息流式接口逐段打印回复。
    for chunk in agent.stream(
        {"messages": messages},
        stream_mode="messages",
        subgraphs=True,
        version="v2",
    ):
        if chunk["type"] != "messages":
            continue

        token, _metadata = chunk["data"]
        if not isinstance(token, (AIMessage, AIMessageChunk)):
            continue

        text = extract_text(token)
        if not text:
            continue

        print(text, end="", flush=True)
        answer_parts.append(text)

    print()
    return "".join(answer_parts)


def chat_loop(agent: Any, store: SessionStore, session_id: str) -> None:
    message_history = store.load_messages(session_id)
    print(settings.chat.welcome_message)
    print(f"{settings.chat.exit_hint}\n")
    if message_history:
        turns = len(message_history) // 2
        print(f"Resumed session `{session_id}` with {turns} previous turn(s).\n")

    while True:
        try:
            question = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return

        if not question:
            continue

        if question.lower() in settings.chat.exit_commands:
            print("Bye.")
            return

        store.append_message(session_id, "user", question)
        message_history.append({"role": "user", "content": question})
        print("Assistant> ", end="", flush=True)
        answer = stream_answer(agent, message_history)
        store.append_message(session_id, "assistant", answer)
        message_history.append({"role": "assistant", "content": answer})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="DeepAgents-based streaming QA assistant"
    )
    parser.add_argument(
        "-q",
        "--question",
        help="Ask one question and stream the answer once.",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=settings.model.name,
        help="Model name. Defaults to MODEL_NAME from the active environment.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=settings.model.temperature,
        help="Sampling temperature.",
    )
    parser.add_argument(
        "--session-id",
        default=settings.chat.default_session_id,
        help="Conversation session ID used to load and persist chat history.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    agent = build_agent(model=args.model, temperature=args.temperature)
    store = create_session_store(settings)

    if args.question:
        message_history = store.load_messages(args.session_id)
        store.append_message(args.session_id, "user", args.question)
        message_history.append({"role": "user", "content": args.question})
        answer = stream_answer(agent, message_history)
        store.append_message(args.session_id, "assistant", answer)
        return

    chat_loop(agent, store=store, session_id=args.session_id)


if __name__ == "__main__":
    main()
