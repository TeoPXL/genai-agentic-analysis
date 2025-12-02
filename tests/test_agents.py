import pytest
from app.agents import parse_json_response

def test_parse_json_response_valid():
    resp = '```json\n{"key": "value"}\n```'
    assert parse_json_response(resp) == {"key": "value"}

def test_parse_json_response_multiple_blocks():
    resp = '```json\n{"stack": ["Python"]}\n```\ntext\n```json\n{"experts": ["Security"]}\n```'
    result = parse_json_response(resp)
    assert result == {"stack": ["Python"], "experts": ["Security"]}

def test_parse_json_response_no_code_blocks():
    resp = 'Some text {"key": "value"} more text'
    assert parse_json_response(resp) == {"key": "value"}

def test_parse_json_response_malformed():
    resp = 'Invalid JSON'
    with pytest.raises(ValueError):
        parse_json_response(resp)
