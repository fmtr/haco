---
weight: -15
---

# Amniotic

[Amniotic](https://github.com/fmtr/amniotic) is an ambient sound mixer. It uses `haco` to expose the mixer
as a single Home Assistant device. For example, you can turn down the birdsong in a mix without changing
the volume of the waterfall or the speaker.

Follow the **Recording Volume** slider through the application:

1. [device.py](https://github.com/fmtr/amniotic/blob/main/amniotic/device.py) groups the theme selector, recording selector and volume slider on the `Amniotic` device.
2. [controls.py](https://github.com/fmtr/amniotic/blob/main/amniotic/controls.py) defines `NumberVolume`. Its `command` method saves a slider value of `35` as `0.35` on the selected recording instance. Its `state` method converts the volume back to a percentage for Home Assistant.
3. [client.py](https://github.com/fmtr/amniotic/blob/main/amniotic/client.py) shows how `ClientAmniotic` starts the `ClientHaco` MQTT connection alongside the audio streaming API.

# Proscenic T21 Air Fryer

The T21 is a niche case: Tasmota already speaks MQTT and talks to the appliance’s Tuya MCU.
Unlike Amniotic, the Python process runs outside the device and acts as a proxy. It translates Home Assistant
commands into Tasmota messages and maps Tuya telemetry back to entity states.

This proxy is a stopgap. Native `haco` support for Tasmota Berry is planned so that compatible devices can
run the controls directly, without a separate Python process.

`haco.examples.proscenic_t21` maps these controls to Tuya datapoints:

| Control | Type | Tuya datapoint |
| --- | --- | --- |
| Power | Switch | 1 |
| Cook/Pause | Switch | 2 |
| Cookbook | Select | 3 |
| Status | Sensor | 5 |
| Delay Time | Number | 6 |
| Cooking Time | Number | 7 |
| Time Remaining | Sensor | 8 |
| Cooking Temperature (F) | Number | 103 |
| Cooking Temperature (C) | Number | 103 (converted) |
| Keep Warm Time | Number | 105 |

Commands are mapped to real Tasmota `TuyaSend` commands (over MQTT, publishing the payload `7,20` to
`cmnd/<topic>/TuyaSend2` sets the cooking time to 20 minutes), and the Celsius control converts to and from the
Fahrenheit datapoint the appliance actually uses.

!!! warning "Safe Offline By Default"

    The device ships with a `NullTransport` that only logs commands. Nothing reaches an appliance until you inject
    a `Transport` that talks to one, for example by publishing to the device's Tasmota `cmnd` sub-topics.

## Usage

```python
import asyncio

from haco.client import ClientHaco
from haco.examples.proscenic_t21 import get_device


async def main():
    device = get_device()
    client = ClientHaco(hostname='mqtt.service', device=device)
    await client.start()


if __name__ == "__main__":
    asyncio.run(main())
```

## Injecting A Transport

Subclass `Transport` and pass it to `get_device` to operate a real appliance:

```python
from haco.examples.proscenic_t21 import Transport, get_device


class TasmotaTransport(Transport):
    def __init__(self, client, tasmota_topic: str) -> None:
        self.client = client
        self.tasmota_topic = tasmota_topic

    async def send(self, command: str) -> None:
        cmnd, _, args = command.partition(' ')
        await self.client.publish(f'cmnd/{self.tasmota_topic}/{cmnd}', args, retain=False)


device = get_device(transport=TasmotaTransport(client, 'fryer'))
```

Tasmota expects each command on its own sub-topic: `TuyaSend2 7,20` goes to `cmnd/fryer/TuyaSend2` with the
arguments as the payload, and the `TuyaSend0` query goes to `cmnd/fryer/TuyaSend0` with an empty payload. Do not
retain command messages.

## Status Datapoints

Tasmota reports Tuya datapoints in `TuyaReceived` telemetry (enable it with `SetOption66 1`). Each datapoint is
reported under a key named after its id, with the raw value hex-encoded in `DpIdData`:

```python
message = {
    "TuyaReceived": {
        "Data": "55AA0307000D0101000101070200040000000F36",
        "Cmnd": 7,
        "CmndData": "0101000101070200040000000F",
        "DpType1Id1": 1,
        "1": {"DpId": 1, "DpIdType": 1, "DpIdData": "01"},
        "DpType2Id7": 15,
        "7": {"DpId": 7, "DpIdType": 2, "DpIdData": "0000000F"},
    },
}

await device.handle_status(message["TuyaReceived"])
```

The payload also carries the raw frame in `Data` and decoded scalars such as `DpType2Id7`; `handle_status` reads
the numbered entries and ignores the rest. `T21.query` sends `TuyaSend0`, which the transport publishes to
`cmnd/<topic>/TuyaSend0` with an empty payload to ask the MCU to report every datapoint.
