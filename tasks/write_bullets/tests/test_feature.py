from click.formatting import HelpFormatter

def test_bullets():
    f = HelpFormatter(width=24)
    f.write_bullets(["alpha", "", "beta"], "* ")
    assert f.getvalue() == "* alpha\n* beta\n"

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

def test_visible_limit():
    seq = iter(["", "X", "Y"])
    f = HelpFormatter()
    f.write_bullets(seq, limit=1)
    assert f.getvalue() == "- X\n"
    assert next(seq) == "Y"

import pytest
@pytest.mark.parametrize('value,error', [(-2,ValueError),(False,TypeError),(2.5,TypeError)])
def test_limit_type(value,error):
    with pytest.raises(error):
        HelpFormatter().write_bullets(['A'], limit=value)

def test_zero():
    f = HelpFormatter()
    f.write_bullets(['A'], limit=0)
    assert f.getvalue() == ''

import pytest

@pytest.mark.parametrize('label', ['write', 'dedent', 'write_usage', 'section'])
def test_repository_examples(label):
    size = len(label)
    formatter = HelpFormatter(width=size+23)
    formatter.indent()
    formatter.write_bullets(iter([label, label]), bullet="+ ")
    assert formatter.getvalue() == ("  + " + label + "\n") * 2
    assert formatter.current_indent == 2
