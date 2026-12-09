# Platform and website distribution plan

## Product decision

Pavlodar Learn AI is distributed from its own website. Publishing to Google Play or the Apple App Store is not required.

## Target delivery formats

| Platform | Website version | Installable delivery |
| --- | --- | --- |
| Windows | Responsive web app | PWA where supported; optional signed desktop installer |
| macOS | Responsive web app | PWA where supported; optional desktop package |
| Linux | Responsive web app | PWA where supported; optional desktop package |
| Android | Responsive web app | Installable PWA; downloadable APK from the project website |
| iPhone / iPad | Responsive web app | Installable PWA via Safari "Add to Home Screen" |

An iOS PWA is not the same as a signed IPA distributed outside the App Store. Direct IPA installation requires Apple signing, provisioning and device-management/distribution arrangements; it is not part of this initial website-only plan.

## Offline-first architecture requirements

The current MVP is a Python localhost server plus browser UI. That design is suitable for the current desktop prototype, but it cannot be the mobile app runtime: a phone must not depend on a Python server running on a separate computer.

The next architecture step is to move the supported learning logic into a browser-native JavaScript module and make the core learning experience run locally in the browser. The Python server may remain as an optional desktop launcher / local development host, but mobile use must not depend on it.

The web app must include:
- A web app manifest with app name, icons, theme colors and standalone display mode.
- A service worker that precaches the app shell and essential offline assets.
- Versioned cache updates and a safe offline fallback.
- No remote scripts, fonts, analytics, APIs or CDN dependencies.
- Local exercise processing; no student answers sent to a remote service.
- Clear indication when optional content has not yet been downloaded.

The service worker requires HTTPS for normal website hosting (localhost is a browser exception). Therefore the production website must use HTTPS.

## Mobile package

Android APK can be built from the same web application using a native WebView wrapper such as Capacitor, with bundled app assets so the core functions work offline. The APK must be signed for release and offered as a direct download from the official website. Installation from outside Google Play requires the user to allow installation from the website/browser.

For iPhone and iPad, use the installable PWA route. The website must provide concise Safari installation instructions. Test the PWA on physical iOS devices; Playwright WebKit emulation is not equivalent to physical Safari.

## Desktop package

Keep the lightweight Python standard-library desktop launcher as a compatibility path for older Windows systems and weak PCs. Evaluate separate native desktop packaging only after the browser-native core is stable. Do not introduce Electron as a default because its runtime footprint is undesirable for the low-memory target.

## Compatibility and acceptance matrix

Automated browser/device emulation is a useful first gate, not certification of every OS release or physical device.

Required validation:
- Windows 7 SP1 with a compatible Python/browser combination, tested on a real machine or VM.
- Current supported Windows versions.
- Supported macOS and Linux distributions.
- Android physical device: install PWA, cold launch offline, reload offline, touch interaction.
- iPhone/iPad physical device: Safari PWA installation, cold launch offline, reload offline, touch interaction.
- APK install/update/uninstall and offline launch on Android.
- Website first load online, then airplane-mode operation after assets are cached.
- Memory, startup time and responsiveness on the weakest supported hardware.

Do not claim a platform or OS version is certified until its corresponding acceptance tests pass.

## Implementation sequence

1. Refactor the supported tutor logic into a browser-native module and add tests.
2. Add manifest, icons, service worker, offline cache and update strategy.
3. Add responsive PWA install guidance and verify offline reload behavior.
4. Package Android APK from the same web assets and publish a signed release artifact on the website.
5. Validate the iOS PWA on physical iPhone/iPad devices.
6. Retain and test the lightweight Windows launcher; evaluate desktop packages for macOS/Linux after the core is stable.
