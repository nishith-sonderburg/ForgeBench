# Extend HelpFormatter in Click

Add HelpFormatter.write_bullets(items, bullet='- ', *, limit=None). Write each nonempty string as a separate wrapped bullet, respecting current_indent and width. Continuation lines align with text after the bullet. Empty iterable and empty strings produce no output. Allow custom bullet strings. Preserve the formatter's current indentation and other methods.

Count only nonempty items toward limit. Stop consuming input at that count. None leaves the result unbounded. Zero yields no items. Accept nonnegative integers up to sys.maxsize. Reject negative limits with ValueError and non-integers (including bool) with TypeError.

Work in /app. Preserve existing behavior. Do not modify tests or test configuration.
