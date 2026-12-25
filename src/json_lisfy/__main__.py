import argparse
import io
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import TextIO

from . import rep
from .types import ReaderError


def _repl() -> int:
    while True:
        try:
            text = input('json-lisfy> ')
        except (EOFError, KeyboardInterrupt):
            return 0

        try:
            value = rep.rep(text)
            if value is not None:
                print(value)
        except (ReaderError, UnicodeEncodeError) as exc:
            print(f'json-lisfy: {exc}', file=sys.stderr)


def _convert_lines(lines: Iterable[str], source: str) -> None:
    for line_number, line in enumerate(lines, start=1):
        try:
            value = rep.rep(line)
        except ReaderError as exc:
            raise ReaderError(f'{source}:{line_number}: {exc}') from exc

        if value is not None:
            print(value)


def _convert_document(text: str, source: str) -> None:
    try:
        value = rep.rep(text)
        if value is None:
            raise ReaderError('Expected a JSON value')
    except ReaderError as exc:
        raise ReaderError(f'{source}: {exc}') from exc

    print(value)


def _convert_stream(stream: TextIO, source: str, json_lines: bool) -> None:
    if json_lines:
        _convert_lines(stream, source)
    else:
        _convert_document(stream.read(), source)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='json-lisfy',
        description='Convert JSON data into Lisp-style S-expressions.',
    )
    parser.add_argument(
        'file', nargs='?', help="UTF-8 input file, or '-' for standard input"
    )
    parser.add_argument(
        '--json-lines',
        action='store_true',
        help='convert each nonblank line separately (defaults to standard input)',
    )
    args = parser.parse_args(argv)

    if args.file is None and not args.json_lines:
        return _repl()

    filename = '-' if args.file is None else args.file
    source = '<stdin>' if filename == '-' else filename
    try:
        if filename == '-':
            # C and POSIX locales default to surrogateescape, which hides bad bytes.
            if isinstance(sys.stdin, io.TextIOWrapper) and sys.stdin.errors != 'strict':
                sys.stdin.reconfigure(errors='strict')
            _convert_stream(sys.stdin, source, args.json_lines)
        else:
            with Path(filename).open(encoding='utf-8') as stream:
                _convert_stream(stream, source, args.json_lines)
    except ReaderError as exc:
        print(f'json-lisfy: {exc}', file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as exc:
        print(f'json-lisfy: {source}: {exc}', file=sys.stderr)
        return 1

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
