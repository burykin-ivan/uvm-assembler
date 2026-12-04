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

COMMAND_SIZE = 10

FIELD_OFFSETS = {
    LOAD_CONSTANT: {"A": 0, "B": 4, "C": 24},
    READ_MEMORY: {"A": 0, "B": 4, "C": 24},
    WRITE_MEMORY: {"A": 0, "B": 4, "C": 24, "D": 44},
    POWER: {"A": 0, "B": 4, "C": 18, "D": 38, "E": 58},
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

def encode_instruction(fields):
    """Упаковка поля команды в десять байт."""
    instruction = 0
    for name, offset in FIELD_OFFSETS[fields["A"]].items():
        instruction |= fields[name] << offset
    return instruction.to_bytes(COMMAND_SIZE, byteorder="little")

def main():
    """Собираю  исходную программу и сохраняю машинный код."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ варианта 6")
    parser.add_argument("source", type=Path, help="путь к тексту программы")
    parser.add_argument("output", type=Path, help="путь к двоичному файлу")
    parser.add_argument("--test", action="store_true", help="показать байты")
    args = parser.parse_args()

    try:
        source = args.source.read_text(encoding="utf-8")
        instructions = parse_program(source)
        commands = [encode_instruction(fields) for fields in instructions]
        args.output.write_bytes(b"".join(commands))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")

    print(f"Собрано команд: {len(commands)}")
    if args.test:
        for command in commands:
            print(", ".join(f"0x{byte:02X}" for byte in command))
if __name__ == "__main__":
    main()
