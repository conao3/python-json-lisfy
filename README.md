<p align="center"><img src="docs/assets/banner.png" alt="json-lisfy: Converts JSON data into Lisp-style S-expressions in Python" width="880"></p>
<p align="center"><strong>Converts JSON data into Lisp-style S-expressions in Python</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-json-lisfy" alt="License"></a> <a href="https://github.com/conao3/python-json-lisfy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-json-lisfy?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#output-format">Output Format</a> | <a href="#license">License</a></p>
<h1>json-lisfy</h1>

A Python tool that converts JSON into S-expression (Lisp-like) syntax.

## Overview

json-lisfy parses JSON input and transforms it into a structured S-expression format, making it suitable for processing with Lisp-based tools or for applications that benefit from a uniform, parenthesized representation of data.

## Installation

```bash
pip install json-lisfy
```

Or with Poetry:

```bash
poetry add json-lisfy
```

## Usage

### Command Line

Run the interactive REPL with no arguments. Enter one JSON value per prompt; a malformed line prints an error and leaves the REPL open. Use Ctrl-D (EOF) or Ctrl-C to exit.

```bash
json-lisfy
```

To convert one complete document, pass a UTF-8 file or use `-` for standard input. Documents can span multiple lines, and the CLI writes only the resulting S-expression to standard output.

```bash
json-lisfy data.json
printf '%s\n' '{"count": 3}' | json-lisfy -
```

Use `--json-lines` to convert one value per nonblank line. Without a filename, this mode reads standard input. On the first invalid record, it reports the source and line number on standard error and exits with status 1. Any earlier results remain on standard output.

```bash
json-lisfy --json-lines records.jsonl
printf '%s\n' 'true' 'null' | json-lisfy --json-lines
```

`python -m json_lisfy` accepts the same arguments as `json-lisfy`.

### Python

```python
from json_lisfy.rep import rep

assert rep('[1, true]') == '(array nil (int nil 1) (symbol nil "true"))'
```

`rep()` returns `None` for blank input and raises `json_lisfy.types.ReaderError` for malformed JSON or extra text after the value.

### Examples

```
json-lisfy> 1
(int nil 1)

json-lisfy> 2.4
(float nil 2.4)

json-lisfy> true
(symbol nil "true")

json-lisfy> null
(symbol nil "null")

json-lisfy> "hello"
(str nil "hello")

json-lisfy> {"a": 1, "b": 2}
(object nil (item nil (str nil "a") (int nil 1)) (item nil (str nil "b") (int nil 2)))

json-lisfy> [1, 2, "text", true]
(array nil (int nil 1) (int nil 2) (str nil "text") (symbol nil "true"))
```

## Output Format

Each JSON value is converted to an S-expression with the following structure:

| JSON Type | S-expression Format |
|-----------|---------------------|
| Integer | `(int nil <value>)` |
| Float | `(float nil <value>)` |
| String | `(str nil "<value>")` |
| Boolean | `(symbol nil "<true\|false>")` |
| Null | `(symbol nil "null")` |
| Array | `(array nil <elements...>)` |
| Object | `(object nil (item nil <key> <value>)...)` |

Strings and object keys use JSON-style escapes for quotes, backslashes, and control characters. Ordinary Unicode characters stay readable. Object keys retain input order; if a key appears more than once, its last value wins. Numbers with a decimal point or exponent use Python floats; values beyond the finite float range are rejected.

## Development

```bash
poetry install
poetry run python -m unittest discover -s tests -v
```

## Requirements

- Python 3.11+

## License

Apache-2.0
