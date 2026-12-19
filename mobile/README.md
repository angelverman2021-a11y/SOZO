# SOZO Flutter Citizen Mobile Application (`mobile/`)

<div align="center">
  <img src="assets/images/sozo-logo.png" alt="SOZO Mobile Branding" width="140" />
</div>

Offline-first Flutter application for citizens, victims, and ASHA/community volunteers.

## Status
- **Scaffolded**: Official branding asset (`assets/images/sozo-logo.png`), SQLite local schema (`../database/sqlite/local_schema.sql`), and feature-first architecture blueprint.
- **Planned**: Flutter project initialization (`flutter create`), `sqflite` repository, `flutter_blue_plus` BLE mesh service, and Family Reconnect UI.

## Planned Feature-First Structure
```text
mobile/
├── assets/images/sozo-logo.png   # Official splash & header logo
└── lib/
    ├── core/
    │   ├── crypto/               # Ed25519 signing & AES-256-GCM payload encryption
    │   ├── db/                   # SQLite helper loading local_schema.sql
    │   └── theme/                # SOZO green/amber emergency-accessible palette
    └── features/
        ├── splash/               # Splash screen displaying sozo-logo.png
        ├── sos/                  # One-tap & detailed SOS submission + local queue
        ├── mesh/                 # BLE / Wi-Fi Direct background relay service
        └── family_reconnect/     # Cached status timeline & safe-check-in
```
