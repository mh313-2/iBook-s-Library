# iBook's Library

Public source of truth for the iBook learning application.

- **Repository:** mh313-2/iBook-s-Library
- **Branch:** main
- **Snapshot:** library.json (schema 1)
- **Initial contents:** Digital Signal Processing and Control Systems; 9 chapters, 27 lessons, including the original interactive Laplace/Z lesson and 26 demonstration placeholders.

The Android app downloads a validated snapshot and retains the last good copy for offline use. Public read access requires no token in the updated client. Editing requires authorized GitHub write access. Reading history, settings, tabs, credentials and local drafts stay on the device.

AI editors: read AGENTS.md and the latest library.json before editing. Preserve IDs and existing HTML unless instructed otherwise. Validate before committing:

```sh
python validate_library.py library.json
```

This repository is public. Never commit private notes, secrets, tokens, or personal information. Git history can retain deleted content. Changes appear on the phone after successful synchronization; Android background scheduling and connectivity affect timing. The Android APK and end-to-end device tests are not yet verified.
