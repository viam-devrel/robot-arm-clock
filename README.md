# Robot arm clock

Code for the [robot arm clock workshop](https://docs.viam.com/tutorials/arm-clock/) in the Viam docs.
In the workshop you build a digital clock out of 24 simulated robot arms in MuJoCo, and drive every arm at once from Python.

## Files

- `clock.py`: the starter file. It connects to your machine and lists its resources. You fill in the rest as you follow the workshop.
- `solution.py`: the finished code, with all four digits, the clock and the seconds block. Use it to check your work or to catch up.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python and the Viam Python SDK for you the first time you run a file.

1. In the Viam app, open your machine's **CONNECT** tab, select **Python SDK**, and turn on **Include API key**.
2. Set the machine address, API key ID and API key it shows as environment variables:

   ```sh
   export VIAM_ADDRESS="<machine-address>"
   export VIAM_API_KEY_ID="<api-key-id>"
   export VIAM_API_KEY="<api-key>"
   ```

3. Run the starter to check the connection:

   ```sh
   uv run clock.py
   ```

Once you've filled it in, `uv run clock.py 7` draws a 7, `uv run clock.py 12:34` shows a time on four digits, and `uv run clock.py` with no text runs the clock.
Press **Ctrl+C** to stop it.

The finished version works the same way: `uv run solution.py 12:34` or `uv run solution.py`.
It needs the machine configured through Phase 6 of the workshop: all 24 arms, the fill bars and ledges, the colon, and the seconds block.
