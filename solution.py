"""Finished code for the robot arm clock workshop.

clock.py is the starter file you fill in as you follow the workshop.
"""

import asyncio
import sys
import random
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from viam.components.arm import Arm
from viam.components.generic import Generic
from viam.proto.component.arm import JointPositions
from viam.robot.client import RobotClient

# Your machine's address and API key. In the Viam app, open your machine's
# CONNECT tab, select Python SDK, turn on Include API key, and paste them here.
# Once this file holds your key, don't share it or commit it.
MACHINE_ADDRESS = "<paste from Connect tab>"
API_KEY = "<paste from Connect tab>"
API_KEY_ID = "<paste from Connect tab>"

# Joint 0 angles that lay an arm toward each neighbor, as the camera sees it.
LEFT, DOWN, RIGHT, UP = 0, 90, 180, -90

# Joints 1 to 5 for an arm laid flat along the wall,
# and for an arm pointing straight out at the camera.
LAID = [100, 170, 0, 0, 0]
UPRIGHT = [0, 170, 0, 0, 0]

# Where arms 1 to 6 of a digit point for each character.
# None leaves the arm pointing at the camera.
#   1 2
#   3 4
#   5 6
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

# The clock's time zone, such as "America/New_York". None uses your computer's.
TIMEZONE = None

# The seconds block, and where it starts each drop, in meters:
# anywhere across the display, 1.1 m out from the wall, 3 m up.
SECONDS_BLOCK = "seconds-block"
DROP_X = (-2.6, 2.6)
DROP_Y = -1.1
DROP_Z = 3.0


# The world component's name, from Phase 1.
WORLD = "sim-world"

# The digits on the wall, from left to right: each digit's six arms, laid out
# like the arms on the wall, its fill bar, and where the bar goes for an 8, in meters.
DIGITS = [
    {
        "arms": [
            "d1-arm-1", "d1-arm-2",
            "d1-arm-3", "d1-arm-4",
            "d1-arm-5", "d1-arm-6",
        ],
        "fill": "d1-fill",
        "fill_position": [-2.125, -0.03, 1.253],
    },
    {
        "arms": [
            "d2-arm-1", "d2-arm-2",
            "d2-arm-3", "d2-arm-4",
            "d2-arm-5", "d2-arm-6",
        ],
        "fill": "d2-fill",
        "fill_position": [-0.875, -0.03, 1.253],
    },
    {
        "arms": [
            "d3-arm-1", "d3-arm-2",
            "d3-arm-3", "d3-arm-4",
            "d3-arm-5", "d3-arm-6",
        ],
        "fill": "d3-fill",
        "fill_position": [0.875, -0.03, 1.253],
    },
    {
        "arms": [
            "d4-arm-1", "d4-arm-2",
            "d4-arm-3", "d4-arm-4",
            "d4-arm-5", "d4-arm-6",
        ],
        "fill": "d4-fill",
        "fill_position": [2.125, -0.03, 1.253],
    },
]


class Clock:
    def __init__(self, robot):
        self.world = Generic.from_robot(robot, WORLD)
        self.arms = {}
        for d in DIGITS:
            for name in d["arms"]:
                self.arms[name] = Arm.from_robot(robot, name)

    async def move_arms(self, goals):
        """Move several arms at once, and wait until they've all arrived."""
        await asyncio.gather(
            *(
                self.arms[name].move_to_joint_positions(JointPositions(values=joints))
                for name, joints in goals.items()
            )
        )

    async def show(self, text):
        """Draw text, one character per digit, and return how many arms moved."""
        chars = text.replace(":", "")
        if len(chars) != len(DIGITS) or any(c not in SHAPES for c in chars):
            raise ValueError(f"Can't show {text!r} on {len(DIGITS)} digits.")
        goals = {}
        for d, char in zip(DIGITS, chars):
            for name, direction in zip(d["arms"], SHAPES[char]):
                if direction is None:
                    goals[name] = [0] + UPRIGHT
                else:
                    goals[name] = [direction] + LAID
        names = list(goals)
        readings = await asyncio.gather(
            *(self.arms[name].get_joint_positions() for name in names)
        )
        start = {name: list(r.values) for name, r in zip(names, readings)}
        changing = {
            name: goal
            for name, goal in goals.items()
            if any(abs(a - b) > 1 for a, b in zip(start[name], goal))
        }
        # Take away the fill bars of digits that aren't 8, so no arm lands on one.
        not_eights = [d["fill"] for d, c in zip(DIGITS, chars) if c != "8"]
        await self.world.do_command({"command": "park_props", "props": not_eights})
        # 1. Raise each moving arm to point at the camera, without turning it.
        await self.move_arms({n: [start[n][0]] + UPRIGHT for n in changing})
        # 2. Turn joint 0 toward the new direction while the arm is upright.
        await self.move_arms({n: [goal[0]] + UPRIGHT for n, goal in changing.items()})
        # 3. Lay down the arms that form segments.
        await self.move_arms({n: g for n, g in changing.items() if g[1:] == LAID})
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
        return len(changing)

    async def run(self):
        """Show the time, redraw it when the minute changes, and drop the seconds block."""
        zone = ZoneInfo(TIMEZONE) if TIMEZONE else None
        seconds = asyncio.create_task(self.drop_seconds())
        showing = None
        try:
            while True:
                now = datetime.now(zone)
                hour = now.hour % 12 or 12
                text = f"{hour:>2}:{now.minute:02}"
                if text != showing:
                    try:
                        await self.show(text)
                        showing = text
                        print(f"Showing {text}")
                    except Exception as err:
                        print(f"Couldn't show {text}: {err}")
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
                print(f"Couldn't drop {SECONDS_BLOCK}: {err}")


async def connect():
    options = RobotClient.Options.with_api_key(api_key=API_KEY, api_key_id=API_KEY_ID)
    return await RobotClient.at_address(MACHINE_ADDRESS, options)


async def main():
    robot = await connect()
    try:
        clock = Clock(robot)
        if len(sys.argv) > 1:
            moved = await clock.show(sys.argv[1])
            print(f"Showing {sys.argv[1]!r}. Arms moved: {moved}")
        else:
            await clock.run()
    finally:
        await robot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stopped.")
