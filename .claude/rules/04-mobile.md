---
paths:
  - "apps/mobile/**/*.{ts,tsx}"
---
# Mobile frontend rules

- Use Expo-supported APIs and verify compatibility before adding native modules.
- Ask for camera permission at the point of need; handle denial and revocation gracefully.
- Do not upload camera frames/video without explicit user consent and a documented purpose.
- Handle app backgrounding, interrupted recording, low light, device rotation and network loss.
- Keep camera capture, pose inference, UI and API transport as separate modules.
- Test on a real device for camera/performance claims; simulator results are not equivalent.
