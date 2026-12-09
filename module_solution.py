import asyncio
import random
import time
from datetime import datetime
from typing import ClassVar, Mapping, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from typing_extensions import Self
from viam.components.arm import Arm
from viam.components.generic import Generic as GenericComponent
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import ResourceName
from viam.proto.component.arm import JointPositions
from viam.resource.base import ResourceBase
from viam.resource.easy_resource import EasyResource
from viam.resource.types import Model, ModelFamily
from viam.services.generic import Generic
from viam.utils import ValueTypes, struct_to_dict


# Joint 0 angles that lay an arm toward each neighbor, as the camera sees it.
LEFT, DOWN, RIGHT, UP = 0, 90, 180, -90

# Joints 1 to 5 for an arm laid flat along the wall,
# and for an arm pointing straight out at the camera.
LAID = [100, 170, 0, 0, 0]
UPRIGHT = [0, 170, 0, 0, 0]

SHAPES = {
    "0": [RIGHT, DOWN, UP, DOWN, UP, LEFT],
    "1": [None, DOWN, None, DOWN, None, None],
    "2": [RIGHT, DOWN, RIGHT, None, UP, LEFT],
    "3": [RIGHT, DOWN, RIGHT, DOWN, None, LEFT],
    "4": [DOWN, DOWN, RIGHT, DOWN, None, None],
    "5": [DOWN, LEFT, RIGHT, DOWN, None, LEFT],
    "6": [DOWN, LEFT, RIGHT, DOWN, UP, LEFT],
    "7": [RIGHT, DOWN, None, DOWN, None, None],
    "8": [RIGHT, DOWN, UP, DOWN, UP, LEFT],  # a 0; the fill bar adds the middle
    "9": [RIGHT, DOWN, UP, LEFT, RIGHT, UP],
    " ": [None, None, None, None, None, None],
}

# The seconds block, and where it starts each drop, in meters.
SECONDS_BLOCK = "seconds-block"
DROP_X = (-2.6, 2.6)
DROP_Y = -1.1
DROP_Z = 3.0

# The world component's default name.
DEFAULT_WORLD = "sim-world"

# Where each digit's fill bar goes for an 8.
FILL_X = {1: -2.125, 2: -0.875, 3: 0.875, 4: 2.125}


def digit(n):
    """Digit n's six arms in order, its fill bar, and where the bar goes for an 8."""
    return {
        "arms": [f"d{n}-arm-{i}" for i in range(1, 7)],
        "fill": f"d{n}-fill",
        "fill_position": [FILL_X[n], -0.03, 1.253],
    }


# The digits on the wall, from left to right.
DIGITS = [digit(1), digit(2), digit(3), digit(4)]
ARM_NAMES = [name for d in DIGITS for name in d["arms"]]


async def move(arm, joints):
    await arm.move_to_joint_positions(JointPositions(values=joints))


# IMPORTANT: Do not change the class name or the MODEL triplet below.
# The platform uses these auto-generated values to identify your module.
# Changing them will break your inline module.
class GenericService(Generic, EasyResource):
    MODEL: ClassVar[Model] = Model(ModelFamily("devrel", "beac8e7d-0d17-4f55-b314-a8858f8f049d"), "generic-service")

    world: GenericComponent
    arms: dict
    timezone: Optional[str]
    clock_task: Optional[asyncio.Task]
    showing: Optional[str]

    @classmethod
    def new(cls, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]) -> Self:
        resource = super().new(config, dependencies)
        attrs = struct_to_dict(config.attributes)

        world_name = attrs.get("world") or DEFAULT_WORLD
        resource.world = dependencies[GenericComponent.get_resource_name(world_name)]
        resource.arms = {name: dependencies[Arm.get_resource_name(name)] for name in ARM_NAMES}
        resource.timezone = attrs.get("timezone") or None
        resource.clock_task = None
        resource.showing = None
        resource.lock = asyncio.Lock()

        if attrs.get("autostart"):
            resource.start_clock()
        return resource

    @classmethod
    def validate_config(cls, config: ComponentConfig) -> Tuple[Sequence[str], Sequence[str]]:
        attrs = struct_to_dict(config.attributes)
        tz = attrs.get("timezone")
        if tz:
            ZoneInfo(tz)  # raises if the time zone name is wrong
        world_name = attrs.get("world") or DEFAULT_WORLD
        return [world_name] + ARM_NAMES, []

    # ---- clock logic ----

    async def show(self, text):
        """Draw text on the wall, one character per digit."""
        chars = text.replace(":", "")
        if len(chars) != len(DIGITS) or any(c not in SHAPES for c in chars):
            raise ValueError(f"Can't show {text!r} on {len(DIGITS)} digits.")
        async with self.lock:
            directions = {}
            for d, char in zip(DIGITS, chars):
                for name, direction in zip(d["arms"], SHAPES[char]):
                    directions[name] = direction
            segments = {name: d for name, d in directions.items() if d is not None}
            # Take away every fill bar, so no arm lands on one.
            fills = [d["fill"] for d in DIGITS]
            await self.world.do_command({"command": "park_props", "props": fills})
            # 1. Raise every arm to point at the camera, without turning it.
            raises = []
            for arm in self.arms.values():
                joints = await arm.get_joint_positions()
                raises.append(move(arm, [joints.values[0]] + UPRIGHT))
            await asyncio.gather(*raises)
            # 2. Turn the arms that draw segments while they're upright.
            await asyncio.gather(*[move(self.arms[n], [d] + UPRIGHT) for n, d in segments.items()])
            # 3. Lay them down.
            await asyncio.gather(*[move(self.arms[n], [d] + LAID) for n, d in segments.items()])
            # Put a fill bar in the middle of each 8.
            for d, char in zip(DIGITS, chars):
                if char == "8":
                    await self.world.do_command(
                        {
                            "command": "set_prop_pose",
                            "prop": d["fill"],
                            "position": d["fill_position"],
                            "orientation_wxyz": [1, 0, 0, 0],
                        }
                    )
            self.showing = text

    async def run(self):
        """Show the time, redraw it when the minute changes, and drop the seconds block."""
        zone = ZoneInfo(self.timezone) if self.timezone else None
        seconds = asyncio.create_task(self.drop_seconds())
        shown = None
        try:
            while True:
                now = datetime.now(zone)
                hour = now.hour % 12 or 12
                text = f"{hour:>2}:{now.minute:02}"
                if text != shown:
                    try:
                        await self.show(text)
                        shown = text
                        self.logger.info(f"Showing {text}")
                    except Exception as err:
                        self.logger.warning(f"Couldn't show {text}: {err}")
                await asyncio.sleep(1)
        finally:
            seconds.cancel()

    async def drop_seconds(self):
        """Drop the seconds block from a random spot at the start of every second."""
        while True:
            await asyncio.sleep(1 - time.time() % 1)
            try:
                await self.world.do_command(
                    {
                        "command": "set_prop_pose",
                        "prop": SECONDS_BLOCK,
                        "position": [random.uniform(*DROP_X), DROP_Y, DROP_Z],
                        "orientation_wxyz": [1, 0, 0, 0],
                    }
                )
            except Exception as err:
                self.logger.warning(f"Couldn't drop {SECONDS_BLOCK}: {err}")

    def start_clock(self):
        if self.clock_task is None or self.clock_task.done():
            self.clock_task = asyncio.create_task(self.run())

    async def stop_clock(self):
        if self.clock_task and not self.clock_task.done():
            self.clock_task.cancel()
            try:
                await self.clock_task
            except asyncio.CancelledError:
                pass
        self.clock_task = None

    def running(self):
        return self.clock_task is not None and not self.clock_task.done()

    # ---- Viam API ----

    async def do_command(self, command: Mapping[str, ValueTypes], *, timeout: Optional[float] = None, **kwargs) -> Mapping[str, ValueTypes]:
        cmd = command.get("command")
        if cmd == "start":
            self.start_clock()
            return {"running": True}
        if cmd == "stop":
            await self.stop_clock()
            return {"running": False}
        if cmd == "show":
            text = str(command.get("text", ""))
            await self.stop_clock()  # so the clock doesn't draw over it
            await self.show(text)
            return {"showing": text}
        if cmd == "status":
            return {"running": self.running(), "showing": self.showing or ""}
        raise ValueError(f"Unknown command {cmd!r}. Use start, stop, show or status.")

    async def get_status(self, *, timeout: Optional[float] = None, **kwargs) -> Mapping[str, ValueTypes]:
        return {"running": self.running(), "showing": self.showing or ""}

    async def close(self):
        await self.stop_clock()
