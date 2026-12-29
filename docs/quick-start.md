---
weight: -20
---

The easiest way to get started with `haco` is to define a simple device and run the client.

# Installation

=== "pip"

    ```bash
    pip install haco
    ```

=== "uv"

    ```bash
    uv add haco
    ```

!!! tip "MQTT Broker Required"

    `haco` communicates with Home Assistant via MQTT. Ensure you have an MQTT broker (like Mosquitto) running and accessible.

# Basic Usage

Here is a minimal example that creates a device with a single button. Controls are imported from their platform
module, and you handle Home Assistant actions by subclassing a control and overriding its methods:

```python
import asyncio

from haco.button import Button
from haco.client import ClientHaco
from haco.device import Device


class MyButton(Button):
    def command(self, value: None):
        print("Button was pressed!")


async def main():
    # 1. Define your controls
    btn = MyButton(name="My Awesome Button")

    # 2. Group them into a device
    device = Device(name="My Cool Device", controls=[btn])

    # 3. Create and start the client
    # Replace 'mqtt.service' with your MQTT broker's address
    client = ClientHaco(hostname='mqtt.service', device=device)

    print("Starting haco client...")
    await client.start()


if __name__ == "__main__":
    asyncio.run(main())
```

# What Happens Next?

1. **Discovery**: When the script runs, it sends discovery messages to Home Assistant.
2. **Entity Created**: A new device named "My Cool Device" will appear in Home Assistant with a button entity named
   "My Awesome Button".
3. **Control**: When you press the button in the Home Assistant UI, `haco` will receive the command. You can then
   handle this command in your Python script by overriding the `command` method (see
   [Control Types](controls.md) for more details).

# Commands and State

Controls communicate in two directions:

- **Command** (Home Assistant to your script): incoming actions, handled by overriding `command`.
- **State** (your script to Home Assistant): the value displayed in Home Assistant, returned by overriding `state`.

Not every control has both. A `Button` only receives commands, while a `Sensor` only reports state. See
[Control Types](controls.md) for the methods each control exposes.
