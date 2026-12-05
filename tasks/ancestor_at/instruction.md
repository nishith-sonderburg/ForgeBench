# Extend Context in Click

Add Context.ancestor_at(levels=1, *, default=None), returning the context exactly levels parent links above the current context. Zero returns self. A request beyond the root returns default. Reject negative levels with ValueError and noninteger levels (including bool) with TypeError. Do not mutate the context tree or change existing lookup methods.

Beyond the root return default by identity, including falsey objects. An existing ancestor always wins.

Work in /app. Preserve existing behavior. Do not modify tests or test configuration.
