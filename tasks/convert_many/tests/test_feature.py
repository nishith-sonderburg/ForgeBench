import click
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

def test_bounded_input():
    seq = iter(["1", "2", "bad"])
    assert click.INT.convert_many(seq, limit=2) == (1, 2)
    assert next(seq) == "bad"

import pytest
@pytest.mark.parametrize('value,error', [(-2,ValueError),(False,TypeError),(2.5,TypeError)])
def test_limit_type(value,error):
    with pytest.raises(error):
        click.INT.convert_many(['4'], limit=value)

def test_zero():
    assert click.INT.convert_many(['bad'], limit=0) == ()

import pytest

@pytest.mark.parametrize('label', ['fail', 'shell_complete', 'get_metavar', 'to_info_dict'])
def test_repository_examples(label):
    size = len(label)
    items = [str(size), "-1", str(2 * size)]
    assert click.INT.convert_many(iter(items)) == tuple(click.INT.convert(x, None, None) for x in items)
