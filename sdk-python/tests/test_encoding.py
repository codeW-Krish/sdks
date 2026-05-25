from __future__ import annotations

import pytest

from primitive.errors import WebhookPayloadError
from primitive.webhook import buffer_to_string


@pytest.mark.parametrize(
    "buffer",
    [
        b"Hello, World!",
        bytearray(b"Hello, World!"),
        memoryview(b"Hello, World!"),
        "Hello, World!",
    ],
)
def test_buffer_to_string_converts_valid_utf8(
    buffer: bytes | bytearray | memoryview | str,
) -> None:
    assert buffer_to_string(buffer, "test input") == "Hello, World!"


@pytest.mark.parametrize(
    "buffer_creator",
    [
        lambda v: v.encode("utf-8"),
        lambda v: bytearray(v.encode("utf-8")),
        lambda v: memoryview(v.encode("utf-8")),
        lambda v: v,
    ],
)
def test_buffer_to_string_handles_multibyte_characters(buffer_creator) -> None:
    value = "Hello, 世界"
    assert buffer_to_string(buffer_creator(value), "test input") == value


@pytest.mark.parametrize(
    "buffer",
    [
        b"",
        bytearray(b""),
        memoryview(b""),
        "",
    ],
)
def test_buffer_to_string_handles_empty_buffer(
    buffer: bytes | bytearray | memoryview | str,
) -> None:
    assert buffer_to_string(buffer, "test input") == ""


@pytest.mark.parametrize(
    "buffer_creator",
    [
        lambda: bytes([0xFF, 0xFE, 0x00, 0x01]),
        lambda: bytearray([0xFF, 0xFE, 0x00, 0x01]),
        lambda: memoryview(bytes([0xFF, 0xFE, 0x00, 0x01])),
    ],
)
def test_buffer_to_string_invalid_utf8_has_code_and_label(buffer_creator) -> None:
    with pytest.raises(WebhookPayloadError) as error:
        buffer_to_string(buffer_creator(), "request body")
    assert error.value.code == "INVALID_ENCODING"
    assert "request body" in str(error.value)


@pytest.mark.parametrize(
    "buffer_creator",
    [
        lambda: bytes([0xE2, 0x82]),
        lambda: bytearray([0xE2, 0x82]),
        lambda: memoryview(bytes([0xE2, 0x82])),
    ],
)
def test_buffer_to_string_truncated_multibyte_sequence(buffer_creator) -> None:
    with pytest.raises(WebhookPayloadError) as error:
        buffer_to_string(buffer_creator(), "payload")
    assert error.value.code == "INVALID_ENCODING"


@pytest.mark.parametrize(
    "buffer_creator",
    [
        lambda: bytes([0xFF]),
        lambda: bytearray([0xFF]),
        lambda: memoryview(bytes([0xFF])),
    ],
)
def test_buffer_to_string_suggestion_mentions_base64(buffer_creator) -> None:
    with pytest.raises(WebhookPayloadError) as error:
        buffer_to_string(buffer_creator(), "test")
    assert "base64" in error.value.suggestion
