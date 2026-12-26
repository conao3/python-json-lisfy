# CI execution time

## Cache the Poetry virtual environment

ci.yml lines 23-29 select Python 3.14 and install Poetry 2.5.3 via pipx.
There is no dependency cache. On Codex Cloud Linux with Python 3.12.14
and Poetry 2.5.3, two consecutive runs of `time poetry install --no-interaction`
using the same initially empty POETRY_CACHE_DIR took 5.172 s for a new
environment with six dependencies and 1.497 s for the populated environment.
Both installed the project and exited 0.

The single observed difference is 3.675 execution seconds before cache transfer
costs. This local estimate excludes queue time and Poetry bootstrap. Runner
timings can vary. Install Poetry before setup-python's Poetry cache discovery,
set cache to poetry and cache-dependency-path to poetry.lock, and retain the
install step to reconcile the environment. Check net savings on a warm PR run
before adopting the change.

The sole job runs one suite with a 15 minute timeout and per-ref cancellation.
No duplicate builds, serial job caps, explicit tool compilation, Nix or Cargo
steps appear. Both actions use release tags. No workflow or lock edits.
