# Desktop Pet

A small desktop companion built with Python and PyQt5. The animated pet stays
on top of other windows, wanders along the taskbar, and can be dragged around
the screen. Click the pet while it is on the taskbar to open its chat box.

## Features

- Animated idle, walking, and greeting states.
- Autonomous movement, screen-edge handling, and mouse dragging.
- Optional AI chat powered by OpenRouter's `openrouter/free` route, which
  randomly selects from the free models available there. Requests run in the
  background so the interface stays responsive.
- Chat transcript with separate prompt and reply alignment.

## Requirements

- Python 3.10 or later.
- An internet connection and an OpenRouter API key to use AI chat.

## Setup

The dependency list is maintained in [requirements.txt](./requirements.txt).

### Bash (Linux/macOS)

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Git Bash on Windows

```sh
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

With the virtual environment activated, run:

```powershell
python src/main.py
```

## Chat configuration and commands

AI chat is optional. To enable it, create a `.env` file in the project root
and add your OpenRouter API key:

```env
OPEN_ROUTER_API_KEY=your-openrouter-api-key
```

The `.env` file is excluded from Git; do not commit your API key.

Click the pet while it is on the taskbar to open the chat box. Type a message
and press **Enter** to send it. The following text commands are also available:

- `hello` plays the pet's greeting animation.
- `clear` clears the current chat transcript.
- `goodbye` closes the application.

## Project structure

- `src/` contains the PyQt5 interface, pet movement, and chat integration.
- `resources/pet/spriteFrames/` contains the pet's animation frames.
- `resources/pet/hitbox/` contains the interaction hitbox data.
- `resources/sounds/` contains sound assets.

## License

Personal, non-commercial use and modification are permitted. Redistribution and
commercial use require permission; see [LICENSE.md](./LICENSE.md) for details.
