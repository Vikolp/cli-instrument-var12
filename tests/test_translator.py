"""Проверки грамматики, вложенности и вычисления констант."""

import unittest
from pathlib import Path

import yaml

from translator import ConfigError, translate


ROOT = Path(__file__).resolve().parents[1]


class TranslatorTests(unittest.TestCase):
    """Проверяет допустимые и ошибочные конфигурации."""

    def test_scalars(self):
        for source, expected in [
            ("-18", -18), ("+12", 12), ("0", 0), ("-0", 0),
            ('@"Книги"', "Книги"), (r'@"Кавычки: \"да\""', 'Кавычки: "да"'),
            ('@"true"', "true"), ('@""', ""),
        ]:
            with self.subTest(source=source):
                self.assertEqual(yaml.safe_load(translate(source)), expected)

    def test_nested_values_and_comments(self):
        source = """=begin
Необрабатываемый текст: ([ ; =begin
=cut
def options := ([empty : '(), value : -3,]);
def nested := '( ${options} '(@"текст" ([yes : ([])]) ));
([
  first : ${nested},
  second : ${options}
])
"""
        options = {"empty": [], "value": -3}
        result = yaml.safe_load(translate(source))
        self.assertEqual(result, {
            "first": [options, ["текст", {"yes": {}}]],
            "second": options,
        })
        self.assertIsNot(result["first"][0], result["second"])

    def test_definition_only(self):
        source = "def a := +4; def b := ${a};"
        self.assertEqual(yaml.safe_load(translate(source)), {"a": 4, "b": 4})

    def test_root_reference(self):
        self.assertEqual(yaml.safe_load(translate("def a := 4; ${a}")), 4)

    def test_syntax_errors(self):
        for source in [
            "01", "1abc", "'(1 +02)", "'(1", "([a:1 b:2])",
            '@"без конца', "def a := 1", "([a_b:1])",
            '@"a\tb"', "=begin\nбез конца", "([a:1)", "1 2",
            "defa := 1;",
        ]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка .*столбец"):
                    translate(source)

    def test_semantic_errors(self):
        for source, message in [
            ("${unknown}", "не объявлена"),
            ("def a := ${b}; def b := 1;", "не объявлена"),
            ("def a := 1; def a := 2;", "уже объявлена"),
            ("([a:1,a:2])", "уже задан"),
        ]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    translate(source)

    def test_examples(self):
        greenhouse = ROOT / "examples" / "greenhouse.conf"
        library = ROOT / "examples" / "library.conf"
        greenhouse_yaml = yaml.safe_load(translate(greenhouse.read_text()))
        library_yaml = yaml.safe_load(translate(library.read_text()))
        self.assertEqual(greenhouse_yaml["zones"][1]["temperature"]["min"], 18)
        self.assertEqual(library_yaml["lending"]["books"], 21)
        self.assertEqual(library_yaml["closedCabinets"], [-2, -1])
