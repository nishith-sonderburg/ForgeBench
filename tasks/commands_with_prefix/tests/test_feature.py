import click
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

def test_limit_after_match():
    g = DynamicGroup("g")
    ctx = click.Context(g)
    assert g.commands_with_prefix(ctx, "ST", ignore_case=True, limit=1) == ["status"]
    assert g.commands_with_prefix(ctx, "st", limit=1) == ["status"]

import pytest
@pytest.mark.parametrize('value,error', [(-2,ValueError),(False,TypeError),(2.5,TypeError)])
def test_limit_type(value,error):
    with pytest.raises(error):
        DynamicGroup('g').commands_with_prefix(None, 'st', limit=value)

def test_zero():
    assert DynamicGroup('g').commands_with_prefix(None, '', limit=0) == []

import pytest

@pytest.mark.parametrize('label', ['format_commands', 'result_callback', 'collect_usage_pieces', 'parse_args'])
def test_repository_examples(label):
    size = len(label)
    g = click.Group("root")
    ctx = click.Context(g)
    for name in [label+"-b", "!"+label, label+"-a"]:
        g.add_command(click.Command(name))
    assert g.commands_with_prefix(ctx, label+"-") == [label+"-a", label+"-b"]
