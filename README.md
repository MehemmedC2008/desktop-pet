# Desktop Pet

A lightweight desktop pet application built with Python and PyQt5.

## Project Structure

- `src/` contains the application source code.
- `resources/` contains sprites and other application assets.

## AI Chat

Set `OPEN_ROUTER_API_KEY` in the project-root `.env` file to enable OpenRouter
responses in the chat box:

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
