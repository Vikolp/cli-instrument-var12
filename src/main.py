"""Интерфейс командной строки варианта 12."""

import argparse
import sys
from pathlib import Path

from translator import ConfigError, translate


class Parser(argparse.ArgumentParser):
    """Формирует справку и ошибки аргументов на русском языке."""

    def error(self, message):
        """Завершает работу при неверных аргументах."""
        self.print_usage(sys.stderr)
        self.exit(2, "Ошибка аргументов. Используйте --help.\n")


def main():
    """Читает UTF-8-файл и выводит результат или сообщение об ошибке."""
    parser = Parser(
        description="Преобразование учебной конфигурации в YAML.",
        usage="%(prog)s -i ФАЙЛ",
        add_help=False,
    )
    options = parser.add_argument_group("параметры")
    options.add_argument(
        "-h", "--help", action="help", help="показать справку"
    )
    options.add_argument(
        "-i", "--input", type=Path, required=True, metavar="ФАЙЛ",
        help="путь к входной конфигурации в UTF-8",
    )
    args = parser.parse_args()
    try:
        source = args.input.read_text(encoding="utf-8")
        result = translate(source)
    except ConfigError as error:
        print(f"Ошибка в файле «{args.input}». {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError):
        print(f"Не удалось прочитать «{args.input}» как UTF-8.",
              file=sys.stderr)
        return 1
    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
