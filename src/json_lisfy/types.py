import json
from typing import Any, Literal

import pydantic

## Exceptions


class LisfyError(Exception):
    pass


class ReaderError(LisfyError):
    pass


## Values


def _hash(value: Any) -> int:
    """Hash plain containers by content so that equal values hash equally."""
    if isinstance(value, dict):
        return hash(frozenset((key, _hash(item)) for key, item in value.items()))
    if isinstance(value, list):
        return hash(tuple(_hash(item) for item in value))
    try:
        return hash(value)
    except TypeError:
        return 0  # Subclass fields may hold any unhashable type.


class Value(pydantic.BaseModel):
    def lisfy(self, minify: bool = False) -> str:
        raise NotImplementedError

    def __hash__(self) -> int:
        state = self.__dict__
        fields = type(self).__pydantic_fields__
        return hash(tuple([_hash(state.get(name)) for name in fields]))


class ValueObject(Value):
    value: dict[Value, Value]

    def lisfy(self, minify: bool = False) -> str:
        res = [
            (k.lisfy(minify=minify), v.lisfy(minify=minify))
            for k, v in self.value.items()
        ]
        return '(object nil ' + ' '.join(f'(item nil {k} {v})' for k, v in res) + ')'


class ValueArray(Value):
    value: list[Value]

    def lisfy(self, minify: bool = False) -> str:
        res = [x.lisfy(minify=minify) for x in self.value]
        return '(array nil ' + ' '.join(res) + ')'


class ValueString(Value):
    value: str

    def lisfy(self, minify: bool = False) -> str:
        quoted = json.dumps(self.value, ensure_ascii=False)
        # Keep Unicode readable without emitting lone surrogates to UTF-8 streams.
        quoted = quoted.encode('utf-8', errors='backslashreplace').decode('utf-8')
        return f'(str nil {quoted})'


class ValueInteger(Value):
    value: int

    def lisfy(self, minify: bool = False) -> str:
        return f'(int nil {self.value!s})'


class ValueFloat(Value):
    value: float

    def lisfy(self, minify: bool = False) -> str:
        return f'(float nil {self.value!s})'


class ValueSymbol(Value):
    value: Literal['EOF', 'null', 'true', 'false']

    def lisfy(self, minify: bool = False) -> str:
        if self.value == 'EOF':
            raise LisfyError('Cannot lisfy EOF')

        return f'(symbol nil "{self.value}")'
