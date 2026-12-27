<p align="center"><img src="docs/assets/banner.png" alt="json-lisfy: Converts JSON data into Lisp-style S-expressions in Python" width="880"></p>
<p align="center"><strong>Converts JSON data into Lisp-style S-expressions in Python</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-json-lisfy" alt="License"></a> <a href="https://github.com/conao3/python-json-lisfy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-json-lisfy?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#output-format">Output Format</a> | <a href="#license">License</a></p>

Working with JSON payloads inside Lisp-oriented workflows or inspecting deeply nested structures as uniform S-expressions usually requires ad-hoc conversion scripts. `json-lisfy` converts JSON values into Lisp-style S-expressions using a typed Pydantic reader in Python. It supports single documents, newline-delimited JSON streams, an interactive REPL, and direct Python imports.

## Installation

Install from PyPI:

```bash
pip install json-lisfy
```

## Usage

Start the interactive REPL, convert a file, or pipe JSON over standard input:

```bash
json-lisfy
json-lisfy data.json
echo '{"name": "conao3", "items": [1, true, null]}' | json-lisfy
```

Process newline-delimited JSON with `--json-lines`:

```bash
printf '{"id": 1}\n{"id": 2}\n' | json-lisfy --json-lines
```

Use the reader from Python:

```python
from json_lisfy.rep import rep

result = rep('{"name": "conao3", "count": 3, "active": true}')
print(result)
```

## Output Format

JSON values map consistently to S-expression forms:

```lisp
(object
  ("name" "conao3")
  ("items" (array 1 true null)))
```

- JSON objects serialize as tagged key-value lists.
- JSON arrays serialize as ordered S-expression lists.
- Strings, numbers, booleans, and `null` retain unambiguous literal representations.
- Pydantic models back the internal representation before formatting.

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright (c) conao3.
