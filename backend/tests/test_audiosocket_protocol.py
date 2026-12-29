import asyncio
import uuid

import pytest

from app.telephony.audiosocket_protocol import (
    AudioSocketPacket,
    encode_packet,
    decode_header,
    read_packet,
    parse_uuid,
    TYPE_AUDIO,
    TYPE_UUID,
)


def test_encode_packet():
    result = encode_packet(TYPE_AUDIO, b"\xAA\xBB")

    assert result == b"\x10\x00\x02\xAA\xBB"


def test_decode_header():
    packet_type, length = decode_header(
        b"\x10\x00\x02"
    )

    assert packet_type == TYPE_AUDIO
    assert length == 2


def test_encode_rejects_oversized_payload():
    with pytest.raises(ValueError):
        encode_packet(TYPE_AUDIO, b"A" * 65536)


def test_decode_rejects_invalid_header():
    with pytest.raises(ValueError):
        decode_header(b"\x10\x00")


def test_parse_uuid():
    original_uuid = uuid.uuid4()

    result = parse_uuid(original_uuid.bytes)

    assert result == original_uuid


def test_parse_uuid_rejects_invalid_length():
    with pytest.raises(ValueError):
        parse_uuid(b"invalid")


def test_read_packet_handles_fragmented_tcp_data():
    async def run_test():
        reader = asyncio.StreamReader()

        # Simulate TCP delivering the packet in two pieces.
        reader.feed_data(b"\x10\x00")
        reader.feed_data(b"\x02\xAA\xBB")

        return await read_packet(reader)

    result = asyncio.run(run_test())

    assert result == AudioSocketPacket(
        type=TYPE_AUDIO,
        payload=b"\xAA\xBB"
    )
