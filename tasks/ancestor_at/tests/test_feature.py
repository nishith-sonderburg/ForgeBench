import click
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

def test_fallback():
    c = click.Context(click.Command("first"))
    sentinel = []
    assert c.ancestor_at(8, default=sentinel) is sentinel
    assert c.ancestor_at(0, default=sentinel) is c

import pytest

@pytest.mark.parametrize('label', ['call_on_close', 'set_parameter_source', 'close', 'ensure_object'])
def test_repository_examples(label):
    size = len(label)
    cmd = click.Command(label)
    ctx = click.Context(cmd)
    for _ in range(size):
        ctx = click.Context(cmd, parent=ctx)
    assert ctx.ancestor_at(size) is ctx.find_root()
    assert ctx.ancestor_at(1).ancestor_at(size-1) is ctx.find_root()
