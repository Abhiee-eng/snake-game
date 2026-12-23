# Neon Snake Game (Python & Pygame)

A modern, smooth-animated **Snake Game** built with Python 3 and Pygame (`pygame-ce`).

## Features
- Dark obsidian theme with glowing neon-green snake graphics and pulsing food orbs
- Crisp **800x600** window with a checkered grid and top HUD
- Smooth 60 FPS interpolated movement with buffered input (prevents accidental 180° reversals)
- Arrow keys (`↑ ↓ ← →`) and `WASD` controls
- Pause / Resume with `SPACE`
- Persistent high score saved locally in `highscore.json`
- Gradual speed progression every 50 points
- Start Game, Pause, and Game Over screens with clickable buttons
- Built-in synthesized sound effects (eat, level up, game over) and looping background music with mute toggle (`M` or speaker icon)

> **No external audio assets required:** All sound effects and background music are generated procedurally in pure Python.

## Project Structure
```text
snake_game/
├── main.py            # Launches the game
├── game.py            # Main game loop, states, collisions, and rendering
├── entities.py        # Snake, Food, Particle, and FloatingText classes
├── ui.py              # Reusable Button, font loader, and icon helpers
├── sound.py           # Procedural SFX and looping background music
├── score_manager.py   # Saves/loads high score in highscore.json
├── settings.py        # Colors, window dimensions, grid, and gameplay constants
├── requirements.txt   # Python dependency list
└── README.md          # Setup and run instructions
```

## Setup & Run Instructions

### 1. Open Terminal in this folder
```bash
cd /Users/suyashkapse/.gemini/antigravity/scratch/snake_game
```

### 2. Create a virtual environment (recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies
```bash
python3 -m pip install -r requirements.txt
```

> Note: On Python 3.15 (macOS Apple Silicon), this installs `pygame-ce` (Pygame Community Edition), which provides native prebuilt wheels and uses the standard `import pygame` API.

### 4. Run the game
```bash
python3 main.py
```

## Controls
| Key / Action | Effect |
| --- | --- |
| `↑ ↓ ← →` or `W A S D` | Move the snake |
| `SPACE` | Pause / Resume (or restart on Game Over) |
| `M` or Speaker Icon | Mute / Unmute audio |
| `R` / `Restart` button | Restart game |
| `ESC` | Quit game |
