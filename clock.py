"""Starter file for the robot arm clock workshop.

Fill it in as you follow the workshop. solution.py has the finished code.
"""

import asyncio
import os
import sys

from viam.components.arm import Arm
from viam.components.generic import Generic
from viam.proto.component.arm import JointPositions
from viam.robot.client import RobotClient

# Your machine's address and API key, from the CONNECT tab in the Viam app.
# Set them as environment variables before you run this file.
ADDRESS = os.environ["VIAM_ADDRESS"]
API_KEY_ID = os.environ["VIAM_API_KEY_ID"]
API_KEY = os.environ["VIAM_API_KEY"]

# Phase 4: paste the clock's settings and digit table here.


# Phase 4: paste the Clock class here.


async def connect():
    options = RobotClient.Options.with_api_key(api_key=API_KEY, api_key_id=API_KEY_ID)
    return await RobotClient.at_address(ADDRESS, options)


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
