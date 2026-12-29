import asyncio
import logging
from contextlib import suppress

from app.telephony.audiosocket_protocol import (
    read_packet,
    encode_packet,
    parse_uuid,
    TYPE_UUID,
    TYPE_AUDIO,
    TYPE_DTMF,
    TYPE_TERMINATE,
    TYPE_ERROR,
)


# Server configuration
HOST = "127.0.0.1"
PORT = 9019

# Wait up to 5 seconds for the initial UUID packet.
HANDSHAKE_TIMEOUT = 5


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


async def handle_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
):
    """
    Handle one Asterisk AudioSocket connection.

    Each connection represents one telephone call.
    """

    address = writer.get_extra_info("peername")
    call_id = None

    logger.info("New AudioSocket connection from %s", address)

    try:
        # 1. Receive the initial UUID packet.
        first_packet = await asyncio.wait_for(
            read_packet(reader),
            timeout=HANDSHAKE_TIMEOUT,
        )

        if first_packet.type != TYPE_UUID:
            logger.warning(
                "Expected UUID packet, received type: 0x%02X",
                first_packet.type,
            )
            return

        # 2. Validate the UUID.
        call_id = parse_uuid(first_packet.payload)

        logger.info("Call identified: %s", call_id)

        # 3. Continuously receive packets.
        while True:

            packet = await read_packet(reader)

            # Caller or Asterisk terminated the connection.
            if packet.type == TYPE_TERMINATE:
                logger.info("Call termination received: %s", call_id)
                break

            # Handle incoming audio.
            if packet.type == TYPE_AUDIO:

                if len(packet.payload) % 2 != 0:
                    logger.warning(
                        "Invalid PCM audio payload length: %s",
                        len(packet.payload),
                    )
                    continue

                # Send exactly the same audio payload back.
                response = encode_packet(
                    TYPE_AUDIO,
                    packet.payload,
                )

                writer.write(response)

                await writer.drain()

                logger.debug(
                    "Audio echoed: %d bytes | Call: %s",
                    len(packet.payload),
                    call_id,
                )

            # Handle DTMF events.
            elif packet.type == TYPE_DTMF:

                if len(packet.payload) != 1:
                    logger.warning("Invalid DTMF packet")
                    continue

                digit = packet.payload.decode(
                    "ascii",
                    errors="replace",
                )

                logger.info(
                    "DTMF received: %s | Call: %s",
                    digit,
                    call_id,
                )

                # We log DTMF but do not echo it.
                # AudioSocket DTMF behavior depends on Asterisk version.

            elif packet.type == TYPE_ERROR:

                logger.error(
                    "AudioSocket error received: %s",
                    packet.payload.hex(),
                )
                break

            else:

                logger.warning(
                    "Unsupported packet type: 0x%02X",
                    packet.type,
                )
                break

    except asyncio.TimeoutError:
        logger.warning(
            "UUID handshake timed out: %s",
            address,
        )

    except asyncio.IncompleteReadError:
        logger.info(
            "Connection closed by peer: %s",
            call_id or address,
        )

    except ConnectionError as exc:
        logger.warning(
            "Connection error: %s",
            exc,
        )

    except asyncio.CancelledError:
        raise

    except Exception:
        logger.exception(
            "Unexpected AudioSocket error: %s",
            call_id or address,
        )

    finally:

        writer.close()

        with suppress(ConnectionError):
            await writer.wait_closed()

        logger.info(
            "AudioSocket connection closed: %s",
            call_id or address,
        )


async def main():

    server = await asyncio.start_server(
        handle_client,
        host=HOST,
        port=PORT,
    )

    addresses = ", ".join(
        str(sock.getsockname())
        for sock in server.sockets
    )

    logger.info(
        "AudioSocket server listening on %s",
        addresses,
    )

    async with server:
        await server.serve_forever()


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        logger.info("AudioSocket server stopped.")
