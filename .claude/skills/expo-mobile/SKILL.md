---
name: expo-mobile
description: Build or modify the React Native Expo mobile app, camera workflow, permissions, navigation and device integration. Use for apps/mobile tasks.
---

# Expo mobile workflow

- Inspect Expo SDK, React Native version, navigation and native dependencies before coding.
- Prefer Expo-supported APIs; check native build requirements before adding a package.
- Design camera permission, denied, revoked, unavailable and interrupted states.
- Separate capture, inference, presentation and network transport.
- Define whether inference is on-device or server-side; never silently change the data flow.
- Protect user consent and minimize video/frame upload.
- Validate on physical devices for camera, thermal and FPS claims.
- Run typecheck, lint and tests available; document device testing still required.
