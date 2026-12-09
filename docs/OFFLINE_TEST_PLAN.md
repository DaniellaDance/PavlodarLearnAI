# Offline acceptance test plan

This checklist distinguishes automated source checks from real-device acceptance.

## Automated checks (GitHub Actions)

- Compile `app.py` and the test suite.
- Run unit tests on supported Python versions.
- Confirm `requirements.txt` contains no third-party packages.

## Windows offline acceptance (still pending physical hardware)

1. On a Windows 7 SP1 or newer computer, install Python 3.8.10 (Windows 7) or a supported newer Python version.
2. Copy or clone the complete project before disconnecting the internet.
3. Disconnect Wi-Fi and Ethernet.
4. Run `start_windows.bat`.
5. Open `http://127.0.0.1:8765`.
6. Check correct and incorrect arithmetic answers in Russian and Kazakh.
7. Confirm unsupported tasks are reported as unsupported rather than guessed.
8. Confirm the application continues to work while the internet is disconnected.
9. Confirm the service listens only on loopback (`127.0.0.1`), not on a LAN interface.
10. Observe memory use and responsiveness on the target low-end computer.

## Acceptance limits

- The 2 GB RAM target is not yet benchmarked or guaranteed.
- A successful GitHub Actions run does not prove Windows 7 browser compatibility or fully offline behavior on a physical PC.
- No student task or answer should be persisted by the application.
- Do not expose the local server through port forwarding, a reverse proxy, or a public tunnel.
