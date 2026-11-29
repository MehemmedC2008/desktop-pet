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

Chat requests run in a background thread. The chat box displays the response
or an error when the request fails. Its width remains fixed while its height
grows to fit the latest prompt and response, up to half the available screen
height; longer transcripts can be scrolled.

Enter `clear` in the chat box to erase the latest prompt and response.
Prompts are right-aligned, replies are left-aligned, and a divider separates
the transcript from the input field.
