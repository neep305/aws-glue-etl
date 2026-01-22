"""
Tests for curl command parser
"""
import pytest
from utils.curl_parser import parse_curl_command, CurlParseError, extract_url_from_curl


def test_parse_curl_single_quotes():
    """Test parsing curl with single quotes"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=ABC123&k=DEF456&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "ABC123"
    assert auth_key == "DEF456"


def test_parse_curl_double_quotes():
    """Test parsing curl with double quotes"""
    cmd = 'curl -s "https://klam.corp.adobe.com/pastebin/?id=XYZ789&k=UVW012&f=json"'
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "XYZ789"
    assert auth_key == "UVW012"


def test_parse_curl_no_quotes():
    """Test parsing curl without quotes"""
    cmd = "curl -s https://klam.corp.adobe.com/pastebin/?id=QWE345&k=RTY678&f=json"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "QWE345"
    assert auth_key == "RTY678"


def test_parse_curl_multiple_flags():
    """Test parsing curl with multiple flags"""
    cmd = "curl -sS -X GET 'https://klam.corp.adobe.com/pastebin/?id=AAA&k=BBB&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "AAA"
    assert auth_key == "BBB"


def test_parse_curl_multiline():
    """Test parsing multiline curl command"""
    cmd = """curl -s \\
        'https://klam.corp.adobe.com/pastebin/?id=CCC&k=DDD&f=json'"""
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "CCC"
    assert auth_key == "DDD"


def test_parse_curl_extra_whitespace():
    """Test parsing curl with extra whitespace"""
    cmd = "curl    -s    'https://klam.corp.adobe.com/pastebin/?id=EEE&k=FFF&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "EEE"
    assert auth_key == "FFF"


def test_parse_curl_missing_id():
    """Test error when id parameter is missing"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?k=KEY&f=json'"
    with pytest.raises(CurlParseError, match="Missing 'id' parameter"):
        parse_curl_command(cmd)


def test_parse_curl_missing_k():
    """Test error when k parameter is missing"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=ID&f=json'"
    with pytest.raises(CurlParseError, match="Missing 'k' parameter"):
        parse_curl_command(cmd)


def test_parse_curl_no_url():
    """Test error when no URL is present"""
    cmd = "curl -s something"
    with pytest.raises(CurlParseError, match="No valid URL found"):
        parse_curl_command(cmd)


def test_parse_curl_wrong_domain():
    """Test error when URL is not KLAM domain"""
    cmd = "curl -s 'https://evil.com/pastebin/?id=ABC&k=DEF&f=json'"
    with pytest.raises(CurlParseError, match="Invalid KLAM URL"):
        parse_curl_command(cmd)


def test_parse_real_example():
    """Test with real-world example from requirements"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=K0AJ8JJ7Y5BNPLU1KCRR2KJ2F10LK4&k=c979052781d6d2a63d2402b409c1817d729349c6d2975b221b43999dd566495a&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "K0AJ8JJ7Y5BNPLU1KCRR2KJ2F10LK4"
    assert auth_key == "c979052781d6d2a63d2402b409c1817d729349c6d2975b221b43999dd566495a"


def test_parse_url_encoded_characters():
    """Test parsing with URL-encoded characters"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=A%20B&k=C%2BD&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "A B"  # Decoded
    assert auth_key == "C+D"  # Decoded


def test_extract_url_single_quotes():
    """Test URL extraction with single quotes"""
    cmd = "curl -s 'https://klam.corp.adobe.com/pastebin/?id=TEST&k=KEY'"
    url = extract_url_from_curl(cmd)
    assert url == "https://klam.corp.adobe.com/pastebin/?id=TEST&k=KEY"


def test_extract_url_no_url():
    """Test URL extraction when no URL present"""
    cmd = "curl -s something"
    url = extract_url_from_curl(cmd)
    assert url is None


def test_parse_curl_with_headers():
    """Test parsing curl with headers (should ignore them)"""
    cmd = "curl -s -H 'Content-Type: application/json' 'https://klam.corp.adobe.com/pastebin/?id=GGG&k=HHH&f=json'"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "GGG"
    assert auth_key == "HHH"


def test_parse_curl_url_first():
    """Test parsing when URL comes before flags"""
    cmd = "curl 'https://klam.corp.adobe.com/pastebin/?id=III&k=JJJ&f=json' -s"
    pastebin_id, auth_key = parse_curl_command(cmd)
    assert pastebin_id == "III"
    assert auth_key == "JJJ"
