import json

import more_itertools

from . import reader, types


def read(x: str) -> types.Value | None:
    """Read one complete JSON document, or return None for blank input."""
    if type(x) is str and x.startswith('"'):
        # Decode a whole string at once; the reader below diagnoses failures.
        try:
            return types.ValueString(value=json.loads(x))
        except json.JSONDecodeError:
            pass

    stream = more_itertools.peekable(x)
    if reader.peek_token(stream) is None:
        return None

    try:
        value = reader.read(stream)
    except RecursionError as exc:
        raise types.ReaderError('JSON document is nested too deeply') from exc

    if reader.peek_token(stream) is not None:
        raise types.ReaderError('Unexpected trailing data after the JSON value')
    return value


def eval(x: types.Value | None) -> types.Value | None:
    return x


def print(x: types.Value | None) -> str | None:
    if x is None:
        return None

    return x.lisfy()


def rep(x: str) -> str | None:
    """Convert one complete JSON document to an S-expression."""
    try:
        return print(eval(read(x)))
    except RecursionError as exc:
        raise types.ReaderError('JSON document is nested too deeply') from exc
