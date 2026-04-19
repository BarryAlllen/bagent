class B:
    def __init__(self, name: str):
        self.name = name

    def say_hello(self) -> str:
        return f"Hello, I am {self.name}!"


def main() -> None:
    b = B("B")
    print(b.say_hello())


if __name__ == "__main__":
    main()
