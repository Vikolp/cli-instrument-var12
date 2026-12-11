"""Проверки запуска конвертера из командной строки."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    """Проверяет код завершения и потоки CLI."""

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "src" / "main.py"), *args],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_success(self):
        result = self.run_cli("--input", str(ROOT / "examples/library.conf"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(yaml.safe_load(result.stdout)["lending"]["books"], 21)

    def test_bad_content(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "некорректный файл.conf"
            path.write_text("([key:])", encoding="utf-8")
            result = self.run_cli("-i", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Синтаксическая ошибка", result.stderr)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_cli("-i", str(Path(directory) / "отсутствует"))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Не удалось прочитать", result.stderr)

    def test_help_and_required_input(self):
        help_result = self.run_cli("--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--input", help_result.stdout)
        error = self.run_cli()
        self.assertEqual(error.returncode, 2)
        self.assertIn("Ошибка аргументов", error.stderr)
