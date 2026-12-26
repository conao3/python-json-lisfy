import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import more_itertools

from json_lisfy import reader, rep
from json_lisfy.types import (
    ReaderError,
    Value,
    ValueInteger,
    ValueString,
    ValueSymbol,
)


class ConversionTests(unittest.TestCase):
    def test_existing_output(self):
        fixtures = {
            '0': '(int nil 0)',
            '-42': '(int nil -42)',
            '2.4': '(float nil 2.4)',
            '1e+2': '(float nil 100.0)',
            '-0.0': '(float nil -0.0)',
            'true': '(symbol nil "true")',
            'false': '(symbol nil "false")',
            'null': '(symbol nil "null")',
            '"hello"': '(str nil "hello")',
            '""': '(str nil "")',
            '[]': '(array nil )',
            '{}': '(object nil )',
            '[1, 2, "text", true]': '(array nil (int nil 1) (int nil 2) (str nil "text") (symbol nil "true"))',
            '{"a": 1, "b": 2}': '(object nil (item nil (str nil "a") (int nil 1)) (item nil (str nil "b") (int nil 2)))',
        }

        for source, expected in fixtures.items():
            with self.subTest(source=source):
                self.assertEqual(rep.rep(source), expected)

    def test_multiline_nested_document(self):
        self.assertEqual(
            rep.rep(' \t{\n "a": [1, {"b": null}]\r\n}\t '),
            '(object nil (item nil (str nil "a") (array nil (int nil 1) '
            '(object nil (item nil (str nil "b") (symbol nil "null"))))))',
        )

    def test_string_decoding_and_output_escaping(self):
        self.assertEqual(rep.read(r'"\u00e9\/\ud83d\ude0a"'), ValueString(value='é/😊'))
        self.assertEqual(rep.rep(r'"\u00e9\/\ud83d\ude0a"'), '(str nil "é/😊")')
        self.assertEqual(
            rep.rep(r'"\"\u005c\n\t\b\r\f\u0000"'), r'(str nil "\"\\\n\t\b\r\f\u0000")'
        )
        self.assertEqual(rep.rep(r'"\ud800"'), r'(str nil "\ud800")')

    def test_object_keys_are_decoded_before_resolving_duplicates(self):
        self.assertEqual(
            rep.rep(r'{"\u0061": 1, "b": 3, "a": 2, "a\"b": 4}'),
            r'(object nil (item nil (str nil "a") (int nil 2)) (item nil (str nil "b") (int nil 3)) '
            r'(item nil (str nil "a\"b") (int nil 4)))',
        )

    def test_equal_values_share_a_hash(self):
        for left, right in [
            ('0.0', '-0.0'),
            ('{"a": 1, "b": [0.0]}', '{"b": [-0.0], "a": 1}'),
            ('[{"a": 1, "b": 2}]', '[{"b": 2, "a": 1}]'),
        ]:
            with self.subTest(left=left, right=right):
                self.assertEqual(rep.read(left), rep.read(right))
                self.assertIn(rep.read(right), {rep.read(left)})

    def test_subclasses_with_unhashable_fields_remain_hashable(self):
        class Tagged(Value):
            tags: set[str]

        self.assertIn(Tagged(tags={'a', 'b'}), {Tagged(tags={'b', 'a'})})

    def test_whole_strings_match_the_streaming_reader(self):
        for source in ('"a"', '"a" \t\r\n', r'"\u00e9\n"', r'"\ud800"'):
            with self.subTest(source=source):
                stream = more_itertools.peekable(source)
                self.assertEqual(rep.read(source), reader.read(stream))

        for source, message in [
            ('"a" 1', 'Unexpected trailing data'),
            ('"a"\u00a0', 'Unexpected trailing data'),
            (r'"\q"', 'Invalid JSON string'),
            ('"a\nb"', 'Invalid JSON string'),
            ('"a', 'Unterminated JSON string'),
        ]:
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(ReaderError, message),
            ):
                rep.read(source)

    def test_blank_input_keeps_library_contract(self):
        for source in ('', ' \n\t\r'):
            with self.subTest(source=source):
                self.assertIsNone(rep.read(source))
                self.assertIsNone(rep.rep(source))

    def test_rejects_invalid_json(self):
        cases = [
            '1 2',
            'null{"x":2}',
            '[0]x',
            '\u00a01',
            't rue',
            'fa lse',
            'nul',
            'NULL',
            'NaN',
            'Infinity',
            '+1',
            '01',
            '-01',
            '.5',
            '1.',
            '1e',
            '1e+',
            '--1',
            '1-2',
            '1e999',
            '1.2.3',
            '1_000',
            '[1,]',
            '[1 2]',
            '[',
            ']',
            '{',
            '}',
            '{true: 1}',
            '{[1]: 1}',
            '{"a" 1}',
            '{"a": }',
            '{"a": 1,}',
            '{"a": 1 "b": 2}',
            r'"\q"',
            r'"\u12xz"',
            '"two\nlines"',
            '"unterminated',
        ]

        for source in cases:
            with self.subTest(source=source), self.assertRaises(ReaderError):
                rep.rep(source)

    def test_excessive_nesting_is_reported_as_a_reader_error(self):
        depth = sys.getrecursionlimit()
        with self.assertRaisesRegex(ReaderError, 'nested too deeply'):
            rep.rep('[' * depth + '0' + ']' * depth)

    def test_reader_can_still_consume_multiple_values_from_a_stream(self):
        stream = more_itertools.peekable('1 2 null')
        self.assertEqual(reader.read(stream), ValueInteger(value=1))
        self.assertEqual(reader.read(stream, recursive_p=True), ValueInteger(value=2))
        self.assertEqual(reader.read(stream), ValueSymbol(value='null'))
        sentinel = ValueSymbol(value='EOF')
        self.assertIs(
            reader.read(stream, eof_error_p=False, eof_value=sentinel), sentinel
        )
        with self.assertRaisesRegex(ReaderError, 'Unexpected EOF'):
            reader.read(stream)


class CliTests(unittest.TestCase):
    def setUp(self):
        fixture_dir = TemporaryDirectory()
        self.addCleanup(fixture_dir.cleanup)
        self.fixtures = Path(fixture_dir.name)

    def run_cli(self, *args, input=''):
        return subprocess.run(
            [sys.executable, '-m', 'json_lisfy', *map(str, args)],
            input=input,
            capture_output=True,
            encoding='utf-8',
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'},
            check=False,
            timeout=10,
        )

    def test_help(self):
        result = self.run_cli('--help')
        self.assertEqual(result.returncode, 0)
        self.assertIn('--json-lines', result.stdout)
        self.assertEqual(result.stderr, '')

    def test_repl_recovers_from_invalid_input(self):
        result = self.run_cli(input='false\n1 2\n\ntrue\n')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            result.stdout,
            'json-lisfy> (symbol nil "false")\njson-lisfy> json-lisfy> '
            'json-lisfy> (symbol nil "true")\njson-lisfy> ',
        )
        self.assertIn('Unexpected trailing data', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_single_document_from_a_file_or_standard_input(self):
        source = '[\n  "雪", 3,\n  "\\ud800"\n]\n'
        expected = '(array nil (str nil "雪") (int nil 3) (str nil "\\ud800"))\n'
        fixture = self.fixtures / 'example.json'
        fixture.write_text(source, encoding='utf-8')

        for args, data in [((fixture,), ''), (('-',), source)]:
            with self.subTest(args=args):
                result = self.run_cli(*args, input=data)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, '')

    def test_json_lines_accepts_files_and_standard_input(self):
        source = 'true\r\n\r\n["雪"]\r\nnull'
        expected = (
            '(symbol nil "true")\n(array nil (str nil "雪"))\n(symbol nil "null")\n'
        )
        fixture = self.fixtures / 'records.jsonl'
        fixture.write_bytes(source.encode('utf-8'))

        for args, data in [((fixture,), ''), (('-',), source), ((), source)]:
            with self.subTest(args=args):
                result = self.run_cli('--json-lines', *args, input=data)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, '')

    def test_json_lines_reports_physical_line_and_stops(self):
        fixture = self.fixtures / 'records.jsonl'
        source = '1\n\n{} {}\n3\n'
        fixture.write_text(source, encoding='utf-8')

        for args, data, location in [
            ((fixture,), '', str(fixture)),
            ((), source, '<stdin>'),
        ]:
            with self.subTest(args=args):
                result = self.run_cli('--json-lines', *args, input=data)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, '(int nil 1)\n')
                self.assertIn(f'{location}:3: Unexpected trailing data', result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_bad_documents_and_file_errors_return_nonzero(self):
        invalid_utf8 = self.fixtures / 'invalid.json'
        invalid_utf8.write_bytes(b'"\xff"')
        missing = self.fixtures / 'missing.json'

        for args, data, diagnostic in [
            (('-',), ' \n', 'Expected a JSON value'),
            (('-',), '{"a":1} {"b":2}', 'Unexpected trailing data'),
            ((invalid_utf8,), '', 'utf-8'),
            ((missing,), '', str(missing)),
        ]:
            with self.subTest(args=args, data=data):
                result = self.run_cli(*args, input=data)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, '')
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_standard_input_rejects_undecodable_bytes(self):
        for args in (('-',), ('--json-lines',)):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, '-m', 'json_lisfy', *args],
                    input=b'"\xff"\n',
                    capture_output=True,
                    env={**os.environ, 'PYTHONIOENCODING': 'utf-8:surrogateescape'},
                    check=False,
                    timeout=10,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b'')
                self.assertIn(b"<stdin>: 'utf-8' codec can't decode", result.stderr)
                self.assertNotIn(b'Traceback', result.stderr)

    def test_undecodable_line_does_not_discard_its_neighbors(self):
        source = b'1\n\n"\xff"\n2\n'
        fixture = self.fixtures / 'records.jsonl'
        fixture.write_bytes(source)
        prompt = b'json-lisfy> '

        for args, returncode, stdout, location in [
            (
                (),
                0,
                [prompt + b'(int nil 1)', prompt * 3 + b'(int nil 2)', prompt],
                b'',
            ),
            (('--json-lines',), 1, [b'(int nil 1)'], b'(line 3)'),
            (('--json-lines', str(fixture)), 1, [b'(int nil 1)'], b'(line 3)'),
        ]:
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, '-m', 'json_lisfy', *args],
                    input=source,
                    capture_output=True,
                    env={**os.environ, 'PYTHONIOENCODING': 'utf-8:strict'},
                    check=False,
                    timeout=10,
                )
                self.assertEqual(result.returncode, returncode)
                self.assertEqual(result.stdout.splitlines(), stdout)
                self.assertIn(b"'utf-8' codec can't decode byte 0xff", result.stderr)
                self.assertIn(location, result.stderr)
                self.assertNotIn(b'Traceback', result.stderr)

    def test_repl_recovers_from_unencodable_output(self):
        result = subprocess.run(
            [sys.executable, '-m', 'json_lisfy'],
            input=b'"\\u96ea"\n1\n',
            capture_output=True,
            env={**os.environ, 'PYTHONIOENCODING': 'ascii'},
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'(int nil 1)', result.stdout)
        self.assertIn(b"'ascii' codec can't encode", result.stderr)
        self.assertNotIn(b'Traceback', result.stderr)
