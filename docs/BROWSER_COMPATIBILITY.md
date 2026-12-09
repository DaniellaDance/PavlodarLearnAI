# Browser compatibility and support boundaries

## Automated coverage

The GitHub Actions browser workflow runs the same UI smoke checks in:

| Operating system runner | Browser engine |
| --- | --- |
| Ubuntu 22.04 | Chromium |
| Ubuntu 22.04 | Firefox |
| Ubuntu 22.04 | WebKit |
| Windows Server 2022 | Chromium |
| Windows Server 2022 | Firefox |

Each engine is tested twice:
- Native Fetch request path.
- XMLHttpRequest fallback path, with `window.fetch` deliberately disabled.

The smoke checks cover page load, arithmetic submission, correct and incorrect feedback, Russian/Kazakh language switching, a 320px viewport, and absence of unexpected external requests.

## Windows 7 and older browsers

The automated Windows runner is Windows Server 2022, not Windows 7. A passing Windows runner does not certify Windows 7.

The code avoids modern JavaScript syntax and includes XMLHttpRequest as a fallback for browsers without Fetch. Nevertheless, old browser builds need real-device testing. Chromium-based browser releases for Windows 7 ended years ago; current browser releases should not be assumed to install or run on Windows 7.

IE11 is not part of Playwright's supported browser engines. Its layout and JavaScript behavior are therefore not certified by this workflow.

## What "all browsers" means here

No finite test matrix can cover every browser, release, extension, operating-system patch level, display scale, and hardware configuration. The matrix is a repeatable baseline, not a claim of universal compatibility.

## Manual acceptance still required

- Windows 7 SP1 with a supported installed Python 3.8.10 runtime and the actual available browser.
- Windows 8.1, Windows 10, and Windows 11 if those systems are target environments.
- IE11 if legacy IE support is required.
- Offline mode after disconnecting the network.
- Memory and responsiveness on the weakest target computer.
