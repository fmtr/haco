import asyncio
from pathlib import Path

import aiomqtt
from corio import mqtt

from haco import constants
from haco.constants import SUBSCRIBE
from haco.device import Device
from haco.obs import logger
from haco.utils import get_prefix, RECONNECT_DELAY_SEC


class ClientHaco(mqtt.Client):
    """

    MQTT Client for haco, handling communication between Home Assistant and a device.

    """
    ONLINE = 'online'
    OFFLINE = 'offline'

    def __init__(self, *args, device: Device, will: mqtt.Will | None = None, identifier: str | None = None, **kwargs) -> None:
        self.will = will or mqtt.Will(topic=str(constants.TOPIC_AVAIL), payload=self.OFFLINE, retain=True, qos=1, )
        identifier = identifier or constants.CLIENT_ID
        self.device = device
        self.device.set_parent(self)
        super().__init__(*args, will=self.will, identifier=identifier, **kwargs)

    @property
    def topic(self) -> Path:
        """

        The MQTT topic prefix for the client.

        """
        return constants.TOPIC_CLIENT

    async def handle(self) -> None:
        """

        Handle incoming MQTT messages by delegating them to the device's controls.

        """

        for topic_sub in self.device.subscriptions.keys():
            logger.info(f"{get_prefix(SUBSCRIBE)}: {topic_sub}")
            await self.subscribe(topic_sub)

        async for message in self.messages:
            topic_command = self.device.subscriptions[message.topic.value]
            await topic_command.handle(message)

    async def start(self) -> None:
        """

        Start the MQTT client and handle reconnection.

        """
        while True:
            try:
                async with self:
                    await self.device.initialise()
                    await self.publish(self.will.topic, self.ONLINE, retain=True)
                    await self.handle()

            except aiomqtt.MqttError as error:
                logger.info(f'MQTT disconnected: {error}; retrying in {RECONNECT_DELAY_SEC}s')
                await asyncio.sleep(RECONNECT_DELAY_SEC)
