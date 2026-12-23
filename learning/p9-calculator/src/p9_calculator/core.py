def parse_number(text):
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{text!r} is not a number") from None


def calculate(a, op, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "**":
        return a ** b
    if op == "/":
        if b == 0:
            raise ValueError("cannot divide by zero")
        return a / b
    raise ValueError(f"unknown operator {op!r}")


if __name__ == "__main__":
    while True:
        try:
            a = parse_number(input("First number: "))
            op = input("Operator (+ - * / **): ").strip()
            b = parse_number(input("Second number: "))
            print(calculate(a, op, b))
        except ValueError as e:
            print(f"Error: {e}")
        if input("Again? (y/n): ").strip().lower() != "y":
            break
