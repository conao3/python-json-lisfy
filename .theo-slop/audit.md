# Stage 1 audit

All nine files under src/json_lisfy and tests/test_json_lisfy.py are in scope.
Each of the 16 tests checks observable behavior. No unconditional passes or fixed sleeps appear.
The 10 second subprocess timeouts bound hangs. All 160 test executions passed.
The median process wall time was 5.216 s, including interpreter startup.
See baseline.json for the locked dependency versions and per-run measurements.
The VM uses Python 3.12.14 and CI targets 3.14.

## Findings for independent review

Locations are relative to src/json_lisfy. Public compatibility needs review before any removal.

### 1. Bug in types.py:24-25

Value.__hash__ hashes dictionary text. rep.read('0.0') and rep.read('-0.0') compare equal but have different hashes. A set containing the first misses the second. Mutable fields can also change a key's hash.

### 2. Bug in __main__.py:12-24

With PYTHONIOENCODING=utf-8:strict, feed the REPL bytes b'"\xff"\n1\n'. input() raises UnicodeDecodeError outside the conversion handler. The process exits 1 with a traceback and loses the next record.

### 3. Bug in __main__.py:27-35,77-89

Feed --json-lines stdin bytes b'1\n"\xff"\n' in one write under strict UTF-8. Text decoding reads ahead and fails before yielding line 1. Exit 1 has empty stdout and no physical line number for line 2, contrary to the README's record handling.

### 4. Redundant wrapper in rep.py:22-23,36

eval returns its argument unchanged on every conversion. It is importable and may serve as an extension point.

### 5. Legacy helpers in subr/__init__.py:1-3

No production or test caller outside subr uses takewhile_inclusive, trap or the subr reader helpers. The re-exports make external use possible. subr accepts Unicode whitespace where reader.peek_token limits whitespace to JSON.

### 6. Duplicate logic in subr/reader.py:16-47

skip_whitespace_and_ensure and ensure_char with default EOF handling both skip whitespace, check the next character, raise on EOF or mismatch and consume a match. Only ensure_char offers optional EOF handling.

### 7. Unused option in reader.py:101,123,140 and subr/reader.py:35-37,55

recursive_p is passed into read and peek_char but neither inspects it. The stream test at tests/test_json_lisfy.py:119 explicitly uses this keyword.

### 8. Unused option in types.py:21-78

Container lisfy methods forward minify and every scalar ignores it. Both settings produce identical output for built-in values. External subclasses may inspect it.

### 9. Comment in subr/reader.py:47

The skip ensure_char comment repeats the single consumption immediately after the match check. In contrast the main parser's opening delimiter comments identify implicit stream state.
