"""Tests for nickname and channel validation."""
from irc_server.validation import validate_channel_name, validate_nickname, validate_user_params


# --- Nickname validation ---

def test_empty_nickname_invalid():
    assert not validate_nickname("")


def test_too_long_nickname_invalid():
    assert not validate_nickname("a" * 17)


def test_max_length_nickname_valid():
    assert validate_nickname("a" * 16)


def test_starts_with_digit_invalid():
    assert not validate_nickname("1alice")


def test_starts_with_hyphen_invalid():
    assert not validate_nickname("-alice")


def test_simple_nickname_valid():
    assert validate_nickname("alice")


def test_single_char_valid():
    assert validate_nickname("a")


def test_nickname_with_digits_valid():
    assert validate_nickname("nick123")


def test_nickname_with_hyphen_valid():
    assert validate_nickname("nick-name")


def test_special_chars_valid():
    assert validate_nickname("[alice]")
    assert validate_nickname("nick_name")
    assert validate_nickname("{nick}")
    assert validate_nickname("nick^hat")
    assert validate_nickname("nick|pipe")
    assert validate_nickname("`backtick")
    assert validate_nickname("nick\\slash")


def test_invalid_chars():
    assert not validate_nickname("nick!name")
    assert not validate_nickname("nick@host")
    assert not validate_nickname("nick#chan")
    assert not validate_nickname("nick$money")
    assert not validate_nickname("nick with spaces")
    assert not validate_nickname("nick.name")
    assert not validate_nickname("nick*wild")
    assert not validate_nickname("n\x00ck")


# --- Channel name validation ---

def test_empty_channel_invalid():
    assert not validate_channel_name("")


def test_no_hash_prefix_invalid():
    assert not validate_channel_name("test")


def test_valid_channel():
    assert validate_channel_name("#test")
    assert validate_channel_name("#")
    assert validate_channel_name("#general")


# --- USER params validation ---

def test_user_params_too_few():
    assert not validate_user_params([])
    assert not validate_user_params(["a"])
    assert not validate_user_params(["a", "b", "c"])


def test_user_params_valid():
    assert validate_user_params(["a", "b", "c", "d"])
    assert validate_user_params(["a", "b", "c", "d", "e"])
