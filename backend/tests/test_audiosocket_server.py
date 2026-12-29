import asyncio
import uuid

import pytest

from app.telephony.audiosocket_protocol import (
    encode_packet,
    read_packet,
    TYPE_UUID,
    TYPE_AUDIO,
    TYPE_TERMINATE,
)

from app.telephony.audiosocket_server import handle_client


@pytest.mark.asyncio
async def test_server_echoes_audio_packet():

    # Start server on an available temporary port.
    server = await asyncio.start_server(
        handle_client,
        host="127.0.0.1",
        port=0,
    )

    port = server.sockets[0].getsockname()[1]

    try:
        # Connect a simulated Asterisk client.
        reader, writer = await asyncio.open_connection(
            "127.0.0.1",
            port,
        )

        # Send UUID identification.
        call_id = uuid.uuid4()

        writer.write(
            encode_packet(TYPE_UUID, call_id.bytes)
        )

        await writer.drain()

        # Simulate incoming audio.
        original_audio = b"\x01\x00\x02\x00\x03\x00"

        writer.write(
            encode_packet(TYPE_AUDIO, original_audio)
        )

        await writer.drain()

        # Receive echoed audio.
        response = await asyncio.wait_for(
            read_packet(reader),
            timeout=2,
        )

        assert response.type == TYPE_AUDIO
        assert response.payload == original_audio

        # Terminate the simulated call.
        writer.write(
            encode_packet(TYPE_TERMINATE, b"")
        )

        await writer.drain()

        writer.close()
        await writer.wait_closed()

    finally:
        server.close()
        await server.wait_closed()
        