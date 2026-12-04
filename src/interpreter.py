"""Интерпретатор учебной виртуальной машины"""

import argparse
import csv
from pathlib import Path

from assembler import (
    ADDRESS_BITS,
    COMMAND_SIZE,
    FIELD_BITS,
    FIELD_OFFSETS,
    LOAD_CONSTANT,
    READ_MEMORY,
    WRITE_MEMORY,
    POWER,
)


OPCODE_BITS = 4
OPCODE_MASK = (1 << OPCODE_BITS) - 1
MEMORY_SIZE = 1 << ADDRESS_BITS


def load_program(binary):
    """Загружаем машинные команды в память с адреса 0."""
    command_count, remainder = divmod(len(binary), COMMAND_SIZE)
    if remainder:
        raise ValueError("размер файла должен быть кратен размеру команды")
    if command_count > MEMORY_SIZE:
        raise ValueError("программа превышает объём памяти")

    memory = [0] * MEMORY_SIZE
    for address in range(command_count):
        start = address * COMMAND_SIZE
        command = binary[start:start + COMMAND_SIZE]
        memory[address] = int.from_bytes(command, byteorder="little")

    return memory, command_count


def decode_instruction(instruction):
    """Извлекаем код операции и поля из машинной команды."""
    opcode = instruction & OPCODE_MASK
    if opcode not in FIELD_BITS:
        raise ValueError(f"неизвестный код операции {opcode}")

    fields = {"A": opcode}
    for name, bits in FIELD_BITS[opcode].items():
        offset = FIELD_OFFSETS[opcode][name]
        mask = (1 << bits) - 1
        fields[name] = (instruction >> offset) & mask

    return fields


def checked_address(address):
    """Проверяем, что адрес находится в пределах памяти УВМ."""
    if not 0 <= address < MEMORY_SIZE:
        raise ValueError(f"адрес {address} выходит за пределы памяти")
    return address


def load_constant(memory, fields):
    """Запись константы в указанную ячейку памяти."""
    memory[fields["B"]] = fields["C"]


def read_memory(memory, fields):
    """Чтение значения по адресу из ячейки B и запись его в C."""
    source = checked_address(memory[fields["B"]])
    memory[fields["C"]] = memory[source]


def write_memory(memory, fields):
    """Запись значения из B по адресу из ячейки C со смещением D."""
    destination = checked_address(memory[fields["C"]] + fields["D"])
    memory[destination] = memory[fields["B"]]

def power(memory, fields):
    """Возвести значение в степень и записать результат в память."""
    base = memory[fields["C"]]
    exponent_address = checked_address(memory[fields["D"]] + fields["B"])
    exponent = memory[exponent_address]
    memory[fields["E"]] = pow(base, exponent)

OPERATIONS = {
    LOAD_CONSTANT: load_constant,
    READ_MEMORY: read_memory,
    WRITE_MEMORY: write_memory,
    POWER: power,
}


def execute_program(memory, command_count):
    """Последовательный счет, декодирование и выполнение команды."""
    for address in range(command_count):
        try:
            fields = decode_instruction(memory[address])
            operation = OPERATIONS.get(fields["A"])
            if operation is None:
                raise ValueError(f"операция {fields['A']} ещё не реализована")
            operation(memory, fields)
        except ValueError as error:
            raise ValueError(f"команда по адресу {address}: {error}") from error


def write_dump(path, memory, start, end):
    """Сохранение в CSV ячейки от начального до конечного адреса."""
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("address", "value"))
        for address in range(start, end + 1):
            writer.writerow((address, memory[address]))


def main():
    """Выполнение двоичной программы и запись дамп памяти."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ варианта 6")
    parser.add_argument("program", type=Path, help="путь к двоичной программе")
    parser.add_argument("dump", type=Path, help="путь к дампу памяти в CSV")
    parser.add_argument("start", type=int, help="начальный адрес дампа")
    parser.add_argument("end", type=int, help="конечный адрес дампа")
    args = parser.parse_args()

    try:
        checked_address(args.start)
        checked_address(args.end)
        if args.start > args.end:
            raise ValueError("начальный адрес дампа больше конечного")

        memory, command_count = load_program(args.program.read_bytes())
        execute_program(memory, command_count)
        write_dump(args.dump, memory, args.start, args.end)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")

    print(f"Выполнено команд: {command_count}")
    print(f"Дамп памяти сохранён в {args.dump}")


if __name__ == "__main__":
    main()
