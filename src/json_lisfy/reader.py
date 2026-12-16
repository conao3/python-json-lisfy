from __future__ import annotations

import json
import math
import re

import more_itertools

from . import types

JSON_WHITESPACE = ' \t\r\n'
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?')
_NUMBER_CHARS = '0123456789-+.eE'
_SYMBOLS = {'t': 'true', 'f': 'false', 'n': 'null'}


def peek_token(input_stream: more_itertools.peekable[str]) -> str | None:
    """Peek at the next character after skipping JSON whitespace."""
    while (char := input_stream.peek(None)) is not None and char in JSON_WHITESPACE:
        next(input_stream)
    return char


def read_string(input_stream: more_itertools.peekable[str]) -> types.ValueString:
    token = [next(input_stream)]  # Opening quote.
    escaped = False

    for char in input_stream:
        token.append(char)
        if escaped:
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == '"':
            try:
                value = json.loads(''.join(token))
            except json.JSONDecodeError as exc:
                raise types.ReaderError(f'Invalid JSON string: {exc.msg}') from exc
            return types.ValueString(value=value)

    raise types.ReaderError('Unterminated JSON string')


def read_number(
    input_stream: more_itertools.peekable[str],
) -> types.ValueInteger | types.ValueFloat:
    chars = []
    while (char := input_stream.peek(None)) is not None and char in _NUMBER_CHARS:
        chars.append(next(input_stream))

    token = ''.join(chars)
    if _NUMBER.fullmatch(token) is None:
        raise types.ReaderError('Invalid JSON number')

    if not any(marker in token for marker in '.eE'):
        try:
            return types.ValueInteger(value=int(token))
        except ValueError as exc:
            raise types.ReaderError(
                'JSON integer exceeds the configured digit limit'
            ) from exc

    value = float(token)
    if not math.isfinite(value):
        raise types.ReaderError(
            'JSON number exceeds the supported floating-point range'
        )
    return types.ValueFloat(value=value)


def read_symbol(input_stream: more_itertools.peekable[str]) -> types.ValueSymbol:
    char = peek_token(input_stream)
    symbol = _SYMBOLS.get(char) if char is not None else None
    if symbol is None:
        raise types.ReaderError(f'Unexpected character: {char!r}')

    for expected in symbol:
        if input_stream.peek(None) != expected:
            raise types.ReaderError(f'Expected JSON literal {symbol!r}')
        next(input_stream)

    return types.ValueSymbol(value=symbol)


def read_object(input_stream: more_itertools.peekable[str]) -> types.ValueObject:
    next(input_stream)  # Opening brace.
    value: dict[types.Value, types.Value] = {}

    if peek_token(input_stream) == '}':
        next(input_stream)
        return types.ValueObject(value=value)

    while True:
        if peek_token(input_stream) != '"':
            raise types.ReaderError('Expected a quoted JSON object key')

        key = read_string(input_stream)
        if peek_token(input_stream) != ':':
            raise types.ReaderError('Expected a colon after the JSON object key')
        next(input_stream)
        value[key] = read(input_stream, recursive_p=True)

        char = peek_token(input_stream)
        if char == '}':
            next(input_stream)
            return types.ValueObject(value=value)
        if char != ',':
            raise types.ReaderError(
                'Expected a comma or closing brace in the JSON object'
            )
        next(input_stream)


def read_array(input_stream: more_itertools.peekable[str]) -> types.ValueArray:
    next(input_stream)  # Opening bracket.
    value: list[types.Value] = []

    if peek_token(input_stream) == ']':
        next(input_stream)
        return types.ValueArray(value=value)

    while True:
        value.append(read(input_stream, recursive_p=True))

        char = peek_token(input_stream)
        if char == ']':
            next(input_stream)
            return types.ValueArray(value=value)
        if char != ',':
            raise types.ReaderError(
                'Expected a comma or closing bracket in the JSON array'
            )
        next(input_stream)


def read(
    input_stream: more_itertools.peekable[str],
    eof_error_p: bool = True,
    eof_value: types.Value | None = None,
    recursive_p: bool = False,
) -> types.Value:
    """Read a single value from a stream without consuming later values."""
    char = peek_token(input_stream)

    if char is None:
        if eof_error_p:
            raise types.ReaderError('Unexpected EOF')
        if eof_value is None:
            raise ValueError('eof_value must be provided if eof_error_p is False')
        return eof_value

    if char == '{':
        return read_object(input_stream)
    if char == '[':
        return read_array(input_stream)
    if char == '"':
        return read_string(input_stream)
    if char in '0123456789-':
        return read_number(input_stream)

    return read_symbol(input_stream)
