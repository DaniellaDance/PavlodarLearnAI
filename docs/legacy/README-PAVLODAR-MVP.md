# Pavlodar Learn AI

Lightweight offline-first learning assistant for Russian and Kazakh.

## Main requirement

The application is designed to work **without internet access** after Python is installed. Actual offline operation and low-memory performance still require acceptance testing on a target Windows computer. It uses only the Python standard library and local HTML, CSS and JavaScript files. No cloud API, CDN, remote font, database or third-party Python package is required.

## Current MVP scope

- Russian and Kazakh interface.
- Local browser interface served only at `127.0.0.1`.
- Basic arithmetic answer checking (+, -, *, /).
- Short diagnostic feedback and learning hints.
- Student input is processed in memory and is not saved by the application.
- No network calls to external services.

This is a rule-based offline MVP, not a trained generative AI model. Unsupported tasks are identified rather than guessed.

## Requirements

- Python 3.8 or newer. For Windows 7, use Python 3.8.10 (Windows 7 SP1).
- Low-end target: 2 GB RAM is a design goal, not a verified hardware guarantee.
- A browser with JavaScript enabled. Fetch is used where available, with an XMLHttpRequest fallback for older browsers.
- No internet connection is required to run the application.

## Windows

1. Install Python 3.8.10 if it is not already installed.
2. Open the project folder.
3. Double-click `start_windows.bat`.
4. Open `http://127.0.0.1:8765` in the browser.
5. To stop, return to the console and press Ctrl+C.

## Linux / macOS

Run `python3 app.py`, then open `http://127.0.0.1:8765`.

## Tests

Run from the project directory:

```sh
python -m unittest discover -s tests -v
```

## Privacy and network boundary

The server binds to localhost only. It does not expose a LAN interface or call external services. Student prompts and answers are not written to disk. Do not expose this local server through a reverse proxy or port forwarding.

## Roadmap

1. Expand tested arithmetic and school-level exercise types.
2. Add offline lesson packs for subjects and grade levels.
3. Add optional local model support only after benchmarking the target computer.
4. Keep the basic rule-based mode available for very weak computers.

## License

MIT. See [LICENSE](LICENSE).
