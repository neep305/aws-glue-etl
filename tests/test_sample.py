"""
Sample test file
"""
import pytest


def test_sample():
    """Basic test example"""
    assert True


def test_example_transform():
    """Example transformation test"""
    input_data = [1, 2, 3, 4, 5]
    result = [x * 2 for x in input_data]
    assert result == [2, 4, 6, 8, 10]
