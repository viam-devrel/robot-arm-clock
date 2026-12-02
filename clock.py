"""Starter file for the robot arm clock workshop.

Fill it in as you follow the workshop. solution.py has the finished code.
"""

import asyncio
import sys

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

# Phase 4: paste the clock's settings and digit table here.


# Phase 4: paste the Clock class here.


async def connect():
    options = RobotClient.Options.with_api_key(api_key=API_KEY, api_key_id=API_KEY_ID)
    return await RobotClient.at_address(MACHINE_ADDRESS, options)


async def main():
    robot = await connect()
    try:
        names = sorted(name.name for name in robot.resource_names)
        print(f"Connected. The machine has {len(names)} resources: {', '.join(names)}")
    finally:
        await robot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stopped.")
