"""Разбор учебного языка и вычисление объявленных констант."""

import json
from pathlib import Path

import yaml
from lark import Discard, Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR = Path(__file__).with_name("config.lark")
PARSER = Lark.open(GRAMMAR, parser="lalr", maybe_placeholders=False)


class ConfigError(ValueError):
    """Ошибка во входной конфигурации."""


class Evaluate(Transformer):
    """Преобразует дерево разбора в значения Python."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, items):
        """Возвращает корневое значение или словарь объявлений."""
        return items[-1] if items else self.constants

    def definition(self, items):
        """Сохраняет значение константы в порядке объявлений."""
        name, value = items
        if name in self.constants:
            raise ConfigError(f"Константа «{name}» уже объявлена.")
        self.constants[str(name)] = value
        return Discard

    def reference(self, items):
        """Подставляет значение ранее объявленной константы."""
        (name,) = items
        try:
            return self.constants[name]
        except KeyError:
            raise ConfigError(f"Константа «{name}» не объявлена.") from None

    def number(self, items):
        """Преобразует десятичное целое со знаком."""
        (token,) = items
        try:
            return int(token)
        except ValueError:
            raise ConfigError("Число превышает допустимую длину.") from None

    def string(self, items):
        """Декодирует строку с экранированием в формате JSON."""
        (token,) = items
        return json.loads(token[1:])

    def array(self, items):
        """Возвращает список элементов в исходном порядке."""
        return items

    def pair(self, items):
        """Возвращает имя и значение поля словаря."""
        name, value = items
        return str(name), value

    def mapping(self, items):
        """Собирает словарь и проверяет уникальность ключей."""
        result = {}
        for name, value in items:
            if name in result:
                raise ConfigError(f"Ключ «{name}» уже задан.")
            result[name] = value
        return result


class ConfigDumper(yaml.SafeDumper):
    """Разворачивает каждую ссылку в самостоятельное значение YAML."""

    def ignore_aliases(self, data):
        """Выводит подстановки без якорей YAML."""
        return True


def translate(source):
    """Преобразует текст конфигурации в YAML."""
    try:
        tree = PARSER.parse(source)
        value = Evaluate().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(source).rstrip()
        raise ConfigError(
            f"Синтаксическая ошибка, строка {error.line}, "
            f"столбец {error.column}.\n{context}"
        ) from None
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
    return yaml.dump(
        value, Dumper=ConfigDumper, allow_unicode=True, sort_keys=False
    )
