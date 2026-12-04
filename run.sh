#!/usr/bin/env bash
set -e

cd -- "$(dirname -- "$0")"

for example in vector_1 vector_2 vector_3; do
    echo "Запуск $example"
    python3 src/assembler.py "examples/$example.asm" "$example.bin"
    python3 src/interpreter.py "$example.bin" "$example.csv" 130 135
done
