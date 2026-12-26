# Stage 2 independent review

Reviewed e88d7272c951983c80a265b2090ca9919f34670c against the public API inventory, source, tests, README and CI configuration.

CPython 3.12.14 with all six baseline versions. All 16 unmodified tests passed. CLI probes used PYTHONIOENCODING=utf-8:strict. No fixed sleeps or victim children found. Keep all 10-second subprocess timeouts.

## Nine audit findings

3 survived, 2 disproved, 4 vetoed for compatibility.

### 1. Equal values can miss in a set (survived)

Value.__hash__ uses dictionary text. Both signed zeros and objects with reversed key order compared equal, had unequal hashes and missed set membership. The parser uses ValueString keys, so this is a model bug, not a duplicate JSON key failure. Preserve hashability, equality, output order and signed-zero rendering. Changing mutable fields is a separate concern.

### 2. Malformed bytes terminate the REPL (survived)

Under strict UTF-8, hex 22 ff 22 0a 31 0a produced only the prompt, a UnicodeDecodeError traceback and exit 1. The input call precedes the conversion handler. Catching the exception alone may lose buffered lines. Verify that the following 1 still prints. Existing tests cover syntax errors and output encoding.

### 3. JSON Lines loses earlier output (survived)

With --json-lines, hex 31 0a 22 ff 22 0a returned 1 with empty stdout and a source-only decoding error. Text iteration can fail before enumerate yields line 1. A syntax error on line 3 after a blank line retained the first result and reported line 3. Both files and stdin use this loop. Preserve the tested first-line '<stdin>' codec diagnostic while adding physical location information.

### 4. Keep rep.eval (vetoed)

rep.rep resolves eval between read and print on every call. Removing or bypassing the public identity function changes behavior for callers replacing it. No measured benefit.

### 5. Keep subr exports (vetoed)

subr.__init__ explicitly exports itertools, reader and subr. No internal client outside the package proves these helpers disposable. The Unicode whitespace behavior also differs from reader.peek_token. Retain takewhile_inclusive, trap and all reader helpers.

### 6. The two checks differ on sentinel input (disproved)

For separate peekable(['EOF']) streams and expected string 'EOF', skip_whitespace_and_ensure consumes the element. ensure_char raises Unexpected EOF and leaves it pending because peek_char uses that string as its sentinel. Ordinary single characters agree, but the public signatures accept strings and differ in argument order and optional flags. Consolidation has no demonstrated payoff.

### 7. Keep recursive_p (vetoed)

read_array, read_object and the stream regression test pass recursive_p=True to reader.read. ensure_char forwards it to peek_char. Removing the accepted keyword would break calls even though the bodies ignore it.

### 8. Keep minify forwarding (vetoed)

ValueObject forwards the keyword to keys and values and ValueArray to elements. A Value subclass returning str(minify) inside ValueArray produced '(array nil True)' with lisfy(True). Built-in scalar output alone misses this behavior.

### 9. Leave the consumption comment (disproved)

The comment at subr/reader.py:47 marks the transition from peeking to consuming the match. Deleting it alone is low-signal churn.

## Separate performance leads

### 10wh. Complete quoted strings only (survived)

The prototype in 10wh.md bypasses rep.read, eval and print. Instead I timed an in-memory replacement for rep.read through unchanged rep.rep. For exact str inputs starting with a double quote, return ValueString(value=json.loads(s)) on success and fall back to the original reader on JSONDecodeError. Leave reader.read and streaming consumption unchanged.

On the 1,200,002-character input from 10wh.md, 12 alternating-order pairs timed with perf_counter_ns gave a geometric mean speedup of 30.38x and a minimum of 27.01x. Output matched before timing. Eleven additional checks matched results or ReaderError messages for whitespace, trailing data, escapes, a lone surrogate, invalid strings, blank input and non-string JSON. No speed claim for other workloads.

### ci. Poetry cache savings remain unverified (disproved)

ci.yml uses Python 3.14 and installs Poetry after setup-python. One local cold versus populated install on 3.12 excludes cache transfer and discovery costs. It establishes no repeatable CI win. Leave the workflow and actions.lock alone.
