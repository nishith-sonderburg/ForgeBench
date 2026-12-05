"""ForgeBench: deterministic AST-guided feature-task factory for Pallets Click."""

URL = "https://github.com/pallets/click.git"
BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
# Each rule declares a capability anchor, contract, implementation and behavioral probes.
RULES = [
("types", "ParamType", "convert", "convert_many",
"""Add ParamType.convert_many(values, param=None, ctx=None). Convert an iterable of values using the existing polymorphic convert method, in order, returning a tuple. Accept generators and empty iterables. Propagate conversion errors without swallowing them. Preserve existing convert behavior.""",
"""def convert_many(self, values, param=None, ctx=None):
    return tuple(self.convert(value, param, ctx) for value in values)""",
"""import click
import pytest

def test_order_and_generator():
    assert click.INT.convert_many(iter(["3", "-2", "0"])) == (3, -2, 0)

def test_empty():
    assert click.INT.convert_many([]) == ()

def test_invalid():
    with pytest.raises(click.BadParameter):
        click.INT.convert_many(["2", "bad"])

def test_polymorphism():
    class Custom(type(click.INT)):
        def convert(self, value, param, ctx):
            return (value, param, ctx)
    marker = object()
    assert Custom().convert_many([1], marker, marker) == ((1, marker, marker),)
"""),
("testing", "CliRunner", "invoke", "invoke_checked",
"""Add CliRunner.invoke_checked(cli, *args, expected_exit_code=0, **kwargs). Forward arguments to invoke unchanged and return its Result when exit_code matches the expectation. Otherwise raise AssertionError containing both expected and actual exit codes, and captured output. Support expected nonzero exits. Do not change invoke.""",
"""def invoke_checked(self, cli, *args, expected_exit_code=0, **kwargs):
    result = self.invoke(cli, *args, **kwargs)
    if result.exit_code != expected_exit_code:
        raise AssertionError(
            f"Expected exit code {expected_exit_code}, got {result.exit_code}: {result.output}"
        )
    return result""",
"""import click
import pytest
from click.testing import CliRunner

@click.command()
@click.option("--name", default="world")
def hello(name):
    click.echo(name)

@click.command()
def bad():
    click.echo("failure")
    raise SystemExit(7)

def test_forwarding():
    assert CliRunner().invoke_checked(hello, ["--name", "Ada"]).output == "Ada\\n"

def test_nonzero():
    assert CliRunner().invoke_checked(bad, expected_exit_code=7).exit_code == 7

def test_mismatch():
    with pytest.raises(AssertionError) as err:
        CliRunner().invoke_checked(bad)
    assert all(x in str(err.value) for x in ["0", "7", "failure"])
"""),
("formatting", "HelpFormatter", "write_text", "write_bullets",
"""Add HelpFormatter.write_bullets(items, bullet="- "). Write each nonempty string as a separate wrapped bullet, respecting current_indent and width. Continuation lines align with text after the bullet. Empty iterable and empty strings produce no output. Allow custom bullet strings. Preserve the formatter's current indentation and other methods.""",
"""def write_bullets(self, items, bullet="- "):
    from textwrap import TextWrapper

    prefix = " " * self.current_indent
    wrapper = TextWrapper(
        width=max(self.width, len(prefix + bullet) + 1),
        initial_indent=prefix + bullet,
        subsequent_indent=prefix + " " * len(bullet),
    )
    for item in items:
        if item:
            self.write(wrapper.fill(item) + "\\n")""",
"""from click.formatting import HelpFormatter

def test_bullets():
    f = HelpFormatter(width=24)
    f.write_bullets(["alpha", "", "beta"], "* ")
    assert f.getvalue() == "* alpha\\n* beta\\n"

def test_wrap():
    f = HelpFormatter(width=15)
    f.indent()
    f.write_bullets(["one two three four five"])
    lines = f.getvalue().splitlines()
    assert len(lines) > 1
    assert lines[0].startswith("  - ")
    assert all(line.startswith("    ") for line in lines[1:])
    assert all(len(line) <= 15 for line in lines)
    assert f.current_indent == 2

def test_empty():
    f = HelpFormatter()
    f.write_bullets([])
    assert f.getvalue() == ""
"""),
("core", "Context", "find_root", "ancestor_at",
"""Add Context.ancestor_at(levels=1), returning the context exactly levels parent links above the current context. Zero returns self; a request beyond the root returns None. Reject negative levels with ValueError and noninteger levels (including bool) with TypeError. Do not mutate the context tree or change existing lookup methods.""",
"""def ancestor_at(self, levels=1):
    if isinstance(levels, bool) or not isinstance(levels, int):
        raise TypeError("levels must be an integer")
    if levels < 0:
        raise ValueError("levels must be nonnegative")
    ctx = self
    for _ in range(levels):
        if ctx.parent is None:
            return None
        ctx = ctx.parent
    return ctx""",
"""import click
import pytest

def test_tree():
    root = click.Context(click.Command("root"))
    mid = click.Context(click.Command("mid"), parent=root)
    leaf = click.Context(click.Command("leaf"), parent=mid)
    assert leaf.ancestor_at(0) is leaf
    assert leaf.ancestor_at() is mid
    assert leaf.ancestor_at(2) is root
    assert leaf.ancestor_at(3) is None
    assert leaf.parent is mid

def test_negative():
    with pytest.raises(ValueError):
        click.Context(click.Command("x")).ancestor_at(-1)

@pytest.mark.parametrize("level", [True, 1.5, "1"])
def test_invalid_type(level):
    with pytest.raises(TypeError):
        click.Context(click.Command("x")).ancestor_at(level)
"""),
("core", "Group", "list_commands", "commands_with_prefix",
"""Add Group.commands_with_prefix(ctx, prefix, *, ignore_case=False) to discover command names through the overridable list_commands method. Return matching original names in list_commands order as a list, without resolving or invoking commands. Empty prefix matches all names. Case-insensitive mode uses Unicode casefold; default is case-sensitive. Preserve existing command listing and lookup.""",
"""def commands_with_prefix(self, ctx, prefix, *, ignore_case=False):
    names = self.list_commands(ctx)
    if ignore_case:
        prefix = prefix.casefold()
        return [name for name in names if name.casefold().startswith(prefix)]
    return [name for name in names if name.startswith(prefix)]""",
"""import click
import pytest

class DynamicGroup(click.Group):
    def list_commands(self, ctx):
        return ["Zulu", "status", "start", "Straße"]
    def get_command(self, ctx, name):
        raise AssertionError("must not resolve")

def test_prefix():
    g = DynamicGroup("g")
    ctx = click.Context(g)
    assert g.commands_with_prefix(ctx, "st") == ["status", "start"]
    assert g.commands_with_prefix(ctx, "missing") == []

def test_casefold():
    g = DynamicGroup("g")
    assert g.commands_with_prefix(click.Context(g), "STRASSE", ignore_case=True) == ["Straße"]

def test_empty_and_order():
    g = DynamicGroup("g")
    ctx = click.Context(g)
    assert g.commands_with_prefix(ctx, "") == g.list_commands(ctx)
"""),
]

