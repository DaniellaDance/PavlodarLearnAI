# Platform test matrix

| Target | Automated profile | Remaining physical verification |
|---|---|---|
| Windows desktop | GitHub Actions Windows Server 2022, Chromium and Firefox | Windows 7 SP1 and older hardware |
| macOS desktop | GitHub Actions macOS 14, Chromium, Firefox, WebKit | Physical Mac |
| Linux desktop | GitHub Actions Ubuntu 22.04, Chromium, Firefox, WebKit | Other distributions |
| Android | Playwright Pixel profile | Install APK and cold-start offline on a real phone |
| iPhone/iPad | Playwright WebKit device profiles | Add PWA from Safari and cold-start offline on real Apple devices |
| Windows 7 SP1 | Not covered by hosted browser matrix | Dedicated VM or physical machine |

CI emulation does not certify every OS release, browser version, physical device, driver, or low-memory configuration.

## Acceptance gates
- JavaScript core passes Node unit tests and browser tests.
- PWA installs over HTTPS, then cold-starts after assets are cached with network disabled.
- Android APK installs and works offline on a physical Android device.
- iOS PWA is added to Home Screen in Safari and works offline on a physical iPhone/iPad.
- Windows 7 SP1 launcher works with Python 3.8.10 and a compatible browser on a real VM/device.
- Check 320px viewport, RU/KZ switch, touch, horizontal overflow, and absence of third-party requests.
