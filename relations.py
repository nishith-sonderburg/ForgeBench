"""Synthesize up to four cases per task from neighboring public APIs in the matched class."""
import ast
import hashlib

# Each relation checks output against pre-existing Click behavior or a constructed input.
CHECKS = {
"convert_many": """items = [str(size), "-1", str(2 * size)]
assert click.INT.convert_many(iter(items)) == tuple(click.INT.convert(x, None, None) for x in items)""",
"invoke_checked": """runner = CliRunner()
expected = runner.invoke(hello, ["--name", label])
actual = runner.invoke_checked(hello, args=["--name", label])
assert type(actual) is type(expected)
assert actual.output == expected.output
assert actual.exit_code == expected.exit_code""",
"write_bullets": """formatter = HelpFormatter(width=size+23)
formatter.indent()
formatter.write_bullets(iter([label, label]), bullet="+ ")
assert formatter.getvalue() == ("  + " + label + "\\n") * 2
assert formatter.current_indent == 2""",
"ancestor_at": """cmd = click.Command(label)
ctx = click.Context(cmd)
for _ in range(size):
    ctx = click.Context(cmd, parent=ctx)
assert ctx.ancestor_at(size) is ctx.find_root()
assert ctx.ancestor_at(1).ancestor_at(size-1) is ctx.find_root()""",
"commands_with_prefix": """g = click.Group("root")
ctx = click.Context(g)
for name in [label+"-b", "!"+label, label+"-a"]:
    g.add_command(click.Command(name))
assert g.commands_with_prefix(ctx, label+"-") == [label+"-a", label+"-b"]"""
}

def instantiate(cls,method):
    """Stable hash ordering avoids dependence on hash randomization or checkout paths."""
    names = {n.name for n in cls.body if isinstance(n,ast.FunctionDef) and not n.name.startswith("_")}
    labels = sorted(names,key=lambda n:hashlib.sha256(n.encode()).hexdigest())[:4]
    if not labels:
        raise ValueError("No API names found")
    body = CHECKS[method].splitlines()
    return ("\nimport pytest\n\n@pytest.mark.parametrize('label', "+repr(labels)+")\n"
            "def test_repository_examples(label):\n    size = len(label)\n"+
            "\n".join("    "+line for line in body)+"\n")
