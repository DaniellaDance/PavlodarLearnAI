# Cross-platform browser compatibility

## Automated desktop matrix

The GitHub Actions workflow tests these browser engines on hosted desktop operating-system runners:

| Operating system | Browser engines |
| --- | --- |
| Ubuntu 22.04 | Chromium, Firefox, WebKit |
| Windows Server 2022 | Chromium, Firefox |
| macOS 14 | Chromium, Firefox, WebKit |

Each combination runs the UI checks through both native Fetch and a forced XMLHttpRequest fallback.

## Automated mobile-device profiles

The workflow also emulates:
- Android phone profile (Pixel 7) with Chromium.
- iPhone profile (iPhone 13) with WebKit.
- iPad profile (7th generation) with WebKit.

Mobile checks cover portrait viewport layout, touch input, language switching, arithmetic feedback, no horizontal overflow, and no unexpected external requests.

## What these tests prove

A passing job confirms that the tested app build works in the selected browser engine and emulated viewport/device profile on that hosted runner. It does not certify every browser version, every OS release, or physical-device behavior.

The iPhone/iPad profiles use Playwright WebKit emulation on macOS; this is not a real iOS device or a full native Safari certification. The Android profile is Chromium device emulation, not a physical Android phone.

## Legacy Windows

Windows 7, Windows 8.1, Internet Explorer 11, and old browser releases are not available in this hosted test matrix. The app uses conservative JavaScript and XMLHttpRequest fallback, and its CSS has a non-Flexbox layout fallback, but actual compatibility on those legacy systems still needs testing on corresponding hardware/software.

## Manual acceptance still required

- Physical Windows 7 SP1 with Python 3.8.10 and the actual browser available there.
- Windows 8.1, Windows 10, Windows 11, and supported macOS versions.
- Physical Android phone and iPhone/iPad using their native browsers.
- Fully disconnected internet operation on real devices.
- Memory use and responsiveness on the weakest target computer or phone.
