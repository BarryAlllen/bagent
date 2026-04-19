import argparse
from typing import Any

from deepagents import create_deep_agent
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_openai import ChatOpenAI

from bagent.settings import Settings

Settings.bootstrap()


def build_model(
    model: str,
    temperature: float,
) -> ChatOpenAI:
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=Settings.api_key(),
        base_url=Settings.base_url(),
        streaming=True,
    )


def build_agent(model: str, temperature: float) -> Any:
    llm = build_model(model=model, temperature=temperature)
    return create_deep_agent(
        name=Settings.AGENT_NAME,
        model=llm,
        system_prompt=Settings.system_prompt(),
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


def stream_answer(agent: Any, question: str) -> str:
    answer_parts: list[str] = []

    # 通过 deepagents 的消息流式接口逐段打印回复。
    for chunk in agent.stream(
        {"messages": [{"role": "user", "content": question}]},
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


def chat_loop(agent: Any) -> None:
    print(Settings.WELCOME_MESSAGE)
    print(f"{Settings.EXIT_HINT}\n")

    while True:
        try:
            question = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return

        if not question:
            continue

        if question.lower() in Settings.EXIT_COMMANDS:
            print("Bye.")
            return

        print("Assistant> ", end="", flush=True)
        stream_answer(agent, question)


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
        default=Settings.model_name(),
        help=f"Model name. Defaults to {Settings.DEFAULT_MODEL}.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=Settings.DEFAULT_TEMPERATURE,
        help="Sampling temperature.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    agent = build_agent(model=args.model, temperature=args.temperature)

    if args.question:
        stream_answer(agent, args.question)
        return

    chat_loop(agent)


if __name__ == "__main__":
    main()
