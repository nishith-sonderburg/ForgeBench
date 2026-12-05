# Extend ParamType in Click

Add ParamType.convert_many(values, param=None, ctx=None, *, limit=None). Convert an iterable of values using the existing polymorphic convert method, in order, returning a tuple. Accept generators and empty iterables. Propagate conversion errors without swallowing them. Preserve existing convert behavior.

Convert only the first limit values. Do not consume the next value. None leaves the result unbounded. Zero yields no items. Accept nonnegative integers up to sys.maxsize. Reject negative limits with ValueError and non-integers (including bool) with TypeError.

Work in /app. Preserve existing behavior. Do not modify tests or test configuration.
