import os
from pathlib import Path


class Settings:
    ROOT_DIR = Path(__file__).resolve().parents[2]
    ENVIRONMENT = os.getenv("APP_ENV", "development")

    AGENT_NAME = "qa_assistant"
    DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DEFAULT_MODEL = "qwen-plus"
    DEFAULT_TEMPERATURE = 0.2
    DEFAULT_SYSTEM_PROMPT = (
        "You are a helpful AI question answering assistant. "
        "Answer clearly, accurately, and concisely in Chinese unless the user asks otherwise."
    )
    EXIT_COMMANDS = {"exit", "quit", "q"}
    WELCOME_MESSAGE = "DeepAgents assistant is ready. Input your question."
    EXIT_HINT = "Type `exit`, `quit`, or `q` to leave."

    @classmethod
    def bootstrap(cls) -> None:
        # 先读通用配置，再让环境专属配置覆盖它。
        for env_file in cls.env_files():
            cls.load_env_file(env_file)

    @classmethod
    def env_files(cls) -> list[Path]:
        return [
            cls.ROOT_DIR / ".env",
            cls.ROOT_DIR / f".env.{cls.environment()}",
        ]

    @classmethod
    def load_env_file(cls, env_file: Path) -> None:
        if not env_file.exists():
            return

        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("\"'")
            os.environ.setdefault(key, value)

    @classmethod
    def environment(cls) -> str:
        return os.getenv("APP_ENV", cls.ENVIRONMENT)

    @classmethod
    def api_key(cls) -> str:
        # 优先读取通用变量，同时兼容现有的 Qwen / DashScope 配置。
        api_key = (
            os.getenv("MODEL_API_KEY")
            or os.getenv("QWEN_API_KEY")
            or os.getenv("DASHSCOPE_API_KEY")
        )
        if not api_key:
            raise ValueError(
                "Missing API key. Please set MODEL_API_KEY, QWEN_API_KEY, "
                "or DASHSCOPE_API_KEY in your environment or .env file."
            )
        return api_key

    @classmethod
    def base_url(cls) -> str:
        return (
            os.getenv("MODEL_BASE_URL")
            or os.getenv("QWEN_BASE_URL")
            or cls.DEFAULT_BASE_URL
        )

    @classmethod
    def model_name(cls) -> str:
        return os.getenv("MODEL_NAME") or os.getenv("QWEN_MODEL") or cls.DEFAULT_MODEL

    @classmethod
    def system_prompt(cls) -> str:
        return os.getenv("SYSTEM_PROMPT") or cls.DEFAULT_SYSTEM_PROMPT
