"""Разбор текстовых команд УВМ"""

import argparse
import re
from pathlib import Path


LOAD_CONSTANT = 15
READ_MEMORY = 4
WRITE_MEMORY = 2
POWER = 7

ADDRESS_BITS = 20
CONSTANT_BITS = 11
OFFSET_BITS = 14

NUMBER = r"([0-9]+)"
DIRECT = rf"mem\[\s*{NUMBER}\s*\]"
INDIRECT = rf"mem\[\s*{DIRECT}\s*\]"
INDEXED = rf"mem\[\s*{DIRECT}\s*\+\s*{NUMBER}\s*\]"

# Порядок групп в строке и порядок полей команды могут различаться.
INSTRUCTIONS = (
    (rf"{DIRECT}\s*=\s*{NUMBER}", LOAD_CONSTANT, "BC"),
    (rf"{DIRECT}\s*=\s*{INDIRECT}", READ_MEMORY, "CB"),
    (rf"{INDEXED}\s*=\s*{DIRECT}", WRITE_MEMORY, "CDB"),
    (rf"{DIRECT}\s*=\s*pow\(\s*{DIRECT}\s*,\s*{INDEXED}\s*\)",
     POWER, "ECDB"),
)

FIELD_BITS = {
    LOAD_CONSTANT: {"B": ADDRESS_BITS, "C": CONSTANT_BITS},
    READ_MEMORY: {"B": ADDRESS_BITS, "C": ADDRESS_BITS},
    WRITE_MEMORY: {
        "B": ADDRESS_BITS, "C": ADDRESS_BITS, "D": OFFSET_BITS,
    },
    POWER: {
        "B": OFFSET_BITS, "C": ADDRESS_BITS,
        "D": ADDRESS_BITS, "E": ADDRESS_BITS,
    },
}


def parse_instruction(line):
    """Преобразование одной команды в словарь полей УВМ."""
    for pattern, opcode, field_order in INSTRUCTIONS:
        match = re.fullmatch(pattern, line)
        if match is None:
            continue

        operands = dict(zip(field_order, map(int, match.groups())))
        fields = {"A": opcode}
        for name, bits in FIELD_BITS[opcode].items():
            value = operands[name]
            maximum = (1 << bits) - 1
            if value > maximum:
                raise ValueError(f"поле {name} должно быть от 0 до {maximum}")
            fields[name] = value
        return fields

    raise ValueError("неизвестный синтаксис команды")


def parse_program(source):
    instructions = []
    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        line = raw_line.partition("#")[0].strip()
        if not line:
            continue
        try:
            instructions.append(parse_instruction(line))
        except ValueError as error:
            raise ValueError(f"строка {line_number}: {error}") from error
    return instructions


def main():
    """Читка  исходника и вывод поля команд в тестовом режиме."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("source", type=Path, help="путь к тексту программы")
    parser.add_argument("output", type=Path, help="путь к двоичному файлу")
    parser.add_argument("--test", action="store_true", help="показать поля")
    args = parser.parse_args()

    try:
        instructions = parse_program(args.source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")

    if args.test:
        for fields in instructions:
            print(", ".join(f"{name}={value}" for name, value in fields.items()))


if __name__ == "__main__":
    main()
