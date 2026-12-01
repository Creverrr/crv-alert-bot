import asyncio

from alertbot import config, forwarder


async def main():
    async with forwarder.app:
        await forwarder.init_last_message_ids()

        while True:
            for channel in config.TARGET_CHANNELS:
                await forwarder.check_channel(channel)
            await asyncio.sleep(config.POLL_INTERVAL)


if __name__ == "__main__":
    forwarder.app.run(main())
