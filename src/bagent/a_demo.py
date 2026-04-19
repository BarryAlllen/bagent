from bagent.b_demo import B


class A:
    def __init__(self, name: str):
        self.name = name
        self.b = B("B")

    def say_hello(self) -> str:
        return f"Hello, I am {self.name}! {self.b.say_hello()}"


def main() -> None:
    a = A("A")
    print(a.say_hello())


if __name__ == "__main__":
    main()
