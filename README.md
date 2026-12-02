# Robot arm clock

Code for the [robot arm clock workshop](https://docs.viam.com/tutorials/arm-clock/) in the Viam docs.
In the workshop you build a digital clock out of 24 simulated robot arms in MuJoCo, and drive every arm at once from Python.

## Files

- `clock.py`: the starter file. It connects to your machine and lists its resources. You fill in the rest as you follow the workshop.
- `solution.py`: the finished code, with all four digits, the clock and the seconds block. Use it to check your work or to catch up.
- `check_shapes.py`: a helper for Phase 5. It draws each row of the digit table in `clock.py` as text, and says which rows don't make their digit. Run it with `uv run check_shapes.py`.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/).

1. Install the dependencies:

   ```sh
   uv sync                 # creates a venv and installs viam-sdk
   ```

2. In the Viam app, open your machine's **CONNECT** tab, select **Python SDK**, and turn on **Include API key**.
3. Paste the machine address, API key and API key ID it shows into the top of `clock.py`:

   ```python
   MACHINE_ADDRESS = "<paste from Connect tab>"
   API_KEY = "<paste from Connect tab>"
   API_KEY_ID = "<paste from Connect tab>"
   ```

   Once the file holds your key, don't share it or commit it.

4. Run the starter to check the connection:

   ```sh
   uv run clock.py
   ```

Once you've filled it in, `uv run clock.py` draws a 4 at the end of Phase 4, then from Phase 5 `uv run clock.py 7` draws a 7, `uv run clock.py 12:34` shows a time on four digits, and `uv run clock.py` with no text runs the clock.
Press **Ctrl+C** to stop it.

The finished version works the same way, once you've pasted your machine address and API key into it too: `uv run solution.py 12:34` or `uv run solution.py`.
It needs the machine configured through Phase 6 of the workshop: all 24 arms, the fill bars and ledges, the colon, and the seconds block.
