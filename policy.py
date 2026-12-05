"""Compose an optional keyword-only policy with each matched base operator."""
import ast

# Policy name, contract, implementation fragment, behavioral probes.
POLICIES = {
"convert_many": ("limit", "Convert only the first limit values. Do not consume the next value.",
"""if limit is not None:
    from itertools import islice
    values = islice(values, limit)""",
"""def test_bounded_input():
    seq = iter(["1", "2", "bad"])
    assert click.INT.convert_many(seq, limit=2) == (1, 2)
    assert next(seq) == "bad"
"""),
"write_bullets": ("limit", "Count only nonempty items toward limit. Stop consuming input at that count.",
"""if limit is not None:
    from itertools import islice
    items = islice(filter(None, items), limit)""",
"""def test_visible_limit():
    seq = iter(["", "X", "Y"])
    f = HelpFormatter()
    f.write_bullets(seq, limit=1)
    assert f.getvalue() == "- X\\n"
    assert next(seq) == "Y"
"""),
"commands_with_prefix": ("limit","Apply limit after prefix filtering in either case mode.","",
"""def test_limit_after_match():
    g = DynamicGroup("g")
    ctx = click.Context(g)
    assert g.commands_with_prefix(ctx, "ST", ignore_case=True, limit=1) == ["status"]
    assert g.commands_with_prefix(ctx, "st", limit=1) == ["status"]
"""),
"ancestor_at": ("default", "Beyond the root return default by identity, including falsey objects. An existing ancestor always wins.","",
"""def test_fallback():
    c = click.Context(click.Command("first"))
    sentinel = []
    assert c.ancestor_at(8, default=sentinel) is sentinel
    assert c.ancestor_at(0, default=sentinel) is c
"""),
"invoke_checked": ("contains","If supplied, require this literal, case-sensitive substring in result.output in addition to the exit-code check. A missing substring raises AssertionError with the substring and actual output. Never forward contains to invoke.",
"""if contains is not None and contains not in result.output:
    raise AssertionError(f"Missing {contains} in {result.output}")""",
"""def test_output_guard():
    runner = CliRunner()
    assert runner.invoke_checked(bad, expected_exit_code=7, contains="ail").exit_code == 7
    with pytest.raises(AssertionError) as exc:
        runner.invoke_checked(hello, contains="WORLD")
    assert "WORLD" in str(exc.value) and "world" in str(exc.value)
    with pytest.raises(AssertionError):
        runner.invoke_checked(bad, contains="failure")
""")
}
CALLS = {
    "convert_many": "click.INT.convert_many(['4'], limit=value)",
    "commands_with_prefix": "DynamicGroup('g').commands_with_prefix(None, 'st', limit=value)",
    "write_bullets": "HelpFormatter().write_bullets(['A'], limit=value)",
}

def compose(method, contract, code, tests):
    key, behavior, fragment, examples = POLICIES[method]
    fn = ast.parse(code).body[0]
    fn.args.kwonlyargs.append(ast.arg(arg=key))
    fn.args.kw_defaults.append(ast.Constant(None))
    # Derive the published signature from the very same AST as the patch.
    start, stop = contract.index("("), contract.index(")")
    args = ast.unparse(fn.args).removeprefix("self, ")
    contract = contract[:start+1] + args + contract[stop:]
    if key == "default":
        contract = contract.replace("root returns None", "root returns default")
        for n in ast.walk(fn):
            if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value is None:
                n.value = ast.Name("default", ast.Load())
    elif key == "contains":
        fn.body[-1:-1] = ast.parse(fragment).body
    else:
        behavior += " None leaves the result unbounded. Zero yields no items. Accept nonnegative integers up to sys.maxsize. Reject negative limits with ValueError and non-integers (including bool) with TypeError."
        for n in list(ast.walk(fn)):
            if isinstance(n, ast.Return) and isinstance(n.value, ast.ListComp):
                n.value = ast.Subscript(n.value, ast.Slice(upper=ast.Name("limit",ast.Load())),ast.Load())
        guard = """if limit is not None:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("limit must be an integer")
    if limit < 0:
        raise ValueError("limit must be nonnegative")
"""
        fn.body[:0] = ast.parse(guard+fragment).body
        examples += f"""
import pytest
@pytest.mark.parametrize('value,error', [(-2,ValueError),(False,TypeError),(2.5,TypeError)])
def test_limit_type(value,error):
    with pytest.raises(error):
        {CALLS[method]}
"""
        zero = {"write_bullets":"f = HelpFormatter()\n    f.write_bullets(['A'], limit=0)\n    assert f.getvalue() == ''",
                "convert_many":"assert click.INT.convert_many(['bad'], limit=0) == ()",
                "commands_with_prefix":"assert DynamicGroup('g').commands_with_prefix(None, '', limit=0) == []"}
        examples += "\ndef test_zero():\n    "+zero[method]+"\n"
    return contract+"\n\n"+behavior, ast.unparse(ast.fix_missing_locations(fn)), tests+"\n"+examples
