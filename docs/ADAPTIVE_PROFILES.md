# Four adaptive performance profiles

Pavlodar Learn AI keeps the same learning workflow and tutor features in all profiles. The profile changes presentation cost, not the educational content or API behavior.

| Profile | Automatic selection | Presentation |
| --- | --- | --- |
| Minimal | Data Saver is enabled, reported memory is at most 2 GB, or reported logical processors are at most 2 | Removes decorative robot/orbits and heavy shadows; keeps the task, answer, tutor and language controls |
| Basic | Safe fallback when hardware information is missing; also selected for reduced-motion preference or reported memory/CPU at or below 4 | Keeps the full core layout and content, but removes decorative orbit effects and most shadows |
| Extended | Reported memory is at least 8 GB and logical processors at least 6 | Standard visual experience with moderate depth |
| Full | Reported memory is at least 12 GB and logical processors at least 8 | Full visual treatment and decorative effects |

## Selection and user control

- **Auto** is the default. It selects a profile from available browser capability hints.
- The user can manually select Minimal, Basic, Extended, or Full at any time.
- Auto mode re-evaluates when the browser reports a network Data Saver or reduced-motion preference change.
- Missing or unsupported hardware APIs fall back to Basic rather than assuming the device is powerful.
- Every profile preserves the same learning functionality. No subject, task, answer, or tutor feature is hidden.

## Important limits

The navigator.deviceMemory property is an approximate, privacy-coarsened value and is not supported by every browser. navigator.hardwareConcurrency reports logical processors available to the browser, not a guaranteed physical-core count. These hints are heuristics, not a hardware benchmark. In particular, a profile choice does not prove that the complete application or local AI model will run acceptably on a specific Windows, Android, or iOS device. Physical-device testing is still required.
