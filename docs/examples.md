---
weight: -15
---

The `haco.examples` package contains complete, runnable devices built with current controls. They are reference
material: importing one gives you a fully mapped `Device` without operating any real hardware by default.

# Proscenic T21 Air Fryer

`haco.examples.proscenic_t21` ports the legacy v0 configuration for the Proscenic T21 air fryer (flashed with
Tasmota and a TuyaMCU) to current haco controls. It includes every appliance control from the original:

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
