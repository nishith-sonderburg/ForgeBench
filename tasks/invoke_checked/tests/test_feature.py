import click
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
    assert CliRunner().invoke_checked(hello, ["--name", "Ada"]).output == "Ada\n"

def test_nonzero():
    assert CliRunner().invoke_checked(bad, expected_exit_code=7).exit_code == 7

def test_mismatch():
    with pytest.raises(AssertionError) as err:
        CliRunner().invoke_checked(bad)
    assert all(x in str(err.value) for x in ["0", "7", "failure"])

def test_output_guard():
    runner = CliRunner()
    assert runner.invoke_checked(bad, expected_exit_code=7, contains="ail").exit_code == 7
    with pytest.raises(AssertionError) as exc:
        runner.invoke_checked(hello, contains="WORLD")
    assert "WORLD" in str(exc.value) and "world" in str(exc.value)
    with pytest.raises(AssertionError):
        runner.invoke_checked(bad, contains="failure")

import pytest

@pytest.mark.parametrize('label', ['isolation', 'get_default_prog_name', 'make_env', 'isolated_filesystem'])
def test_repository_examples(label):
    size = len(label)
    runner = CliRunner()
    expected = runner.invoke(hello, ["--name", label])
    actual = runner.invoke_checked(hello, args=["--name", label])
    assert type(actual) is type(expected)
    assert actual.output == expected.output
    assert actual.exit_code == expected.exit_code
