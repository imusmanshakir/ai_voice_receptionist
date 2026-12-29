import asyncio
import uuid
from dataclasses import dataclass


# AudioSocket message types
TYPE_TERMINATE = 0x00
TYPE_UUID = 0x01
TYPE_DTMF = 0x03
TYPE_AUDIO = 0x10
TYPE_ERROR = 0xFF

HEADER_SIZE = 3
MAX_PAYLOAD_SIZE = 65535


@dataclass(frozen=True)
class AudioSocketPacket:
    type: int
    payload: bytes


def encode_packet(packet_type: int, payload: bytes) -> bytes:
    """
    Convert an AudioSocket packet into bytes.

    Format:
        1 byte  = packet type
        2 bytes = payload length (big-endian)
        N bytes = payload
    """

    if not 0 <= packet_type <= 255:
        raise ValueError("Packet type must fit in one byte")

    if len(payload) > MAX_PAYLOAD_SIZE:
        raise ValueError("Payload exceeds maximum packet size")

    header = bytes([packet_type]) + len(payload).to_bytes(2, "big")

    return header + payload


def decode_header(header: bytes) -> tuple[int, int]:
    """
    Extract packet type and payload length.
    """

    if len(header) != HEADER_SIZE:
        raise ValueError("Invalid AudioSocket header")

    packet_type = header[0]

    payload_length = int.from_bytes(
        header[1:3],
        byteorder="big"
    )

    return packet_type, payload_length


async def read_packet(
    reader: asyncio.StreamReader
) -> AudioSocketPacket:
    """
    Read one complete AudioSocket packet from a TCP stream.
    """

    header = await reader.readexactly(HEADER_SIZE)

    packet_type, payload_length = decode_header(header)

    payload = await reader.readexactly(payload_length)

    return AudioSocketPacket(
        type=packet_type,
        payload=payload
    )


def parse_uuid(payload: bytes) -> uuid.UUID:
    """
    Convert the initial 16-byte UUID payload into a UUID object.
    """

    if len(payload) != 16:
        raise ValueError("AudioSocket UUID must contain 16 bytes")

    return uuid.UUID(bytes=payload)
