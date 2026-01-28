# WeChat Jump Jump Auto Tool (PC)

This is an automated tool for playing the WeChat "Jump Jump" (跳一跳) mini-game on PC.

## Prerequisites

1. **Python 3.10+** installed.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Open WeChat on your PC and start the "Jump Jump" mini-game.
2. Keep the game window visible on your screen.
3. Run the tool:
   ```bash
   python main.py
   ```
4. The tool will attempt to automatically find the window named "微信". If successful, it will print the window coordinates.
5. Press **`s`** to START/STOP the auto-jump.
6. Press **`q`** to QUIT.

## Configuration

If the jump is too short or too long, you can adjust the sensitivity in `config.py`:

```python
# Increase if jumps are too short
# Decrease if jumps are too long
PRESS_COEFFICIENT = 1.35 
```

## Debugging

A debug window will appear showing:
- **Red dot**: Detected piece position.
- **Blue dot**: Detected target position.
- **Green line**: Jump path.

Ensure the red dot is on the piece and the blue dot is on the center of the target block.
