import argparse
import contextlib
import io
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from . import rep
from .types import ReaderError

_ESCAPED_BYTE = re.compile(r'[\udc80-\udcff]')


def _escape_bad_bytes(stream: io.TextIOWrapper) -> None:
    """Defer decoding errors so that one bad line cannot discard its neighbors."""
    # A stream that has already been read keeps its original error handler.
    with contextlib.suppress(io.UnsupportedOperation):
        stream.reconfigure(errors='surrogateescape')


def _check_bad_bytes(line: str, stream: TextIO) -> None:
    """Raise the UnicodeDecodeError that _escape_bad_bytes deferred."""
    if isinstance(stream, io.TextIOWrapper) and _ESCAPED_BYTE.search(line):
        line.encode(stream.encoding, 'surrogateescape').decode(stream.encoding)


def _repl() -> int:
    strict = isinstance(sys.stdin, io.TextIOWrapper) and sys.stdin.errors == 'strict'
    if strict:
        _escape_bad_bytes(sys.stdin)

    while True:
        try:
            text = input('json-lisfy> ')
        except (EOFError, KeyboardInterrupt):
            return 0

        try:
            if strict:
                _check_bad_bytes(text, sys.stdin)
            value = rep.rep(text)
            if value is not None:
                print(value)
        except (ReaderError, UnicodeError) as exc:
            print(f'json-lisfy: {exc}', file=sys.stderr)


def _convert_lines(stream: TextIO, source: str) -> None:
    if isinstance(stream, io.TextIOWrapper):
        _escape_bad_bytes(stream)

    for line_number, line in enumerate(stream, start=1):
        try:
            _check_bad_bytes(line, stream)
            value = rep.rep(line)
        except ReaderError as exc:
            raise ReaderError(f'{source}:{line_number}: {exc}') from exc
        except UnicodeDecodeError as exc:
            raise ReaderError(f'{source}: {exc} (line {line_number})') from exc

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
