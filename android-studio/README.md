# Saitenwerk Lite – Android-Studio-Projekt

- Version: 3.3.12-lite
- Version Code: 3390
- Paket: `de.saitenwerk.app`
- Mindestversion: Android 8.0 (API 26)
- Compile SDK / Target SDK: 36
- Java/Kotlin JVM target: 17

## Öffnen und bauen

Diesen Ordner in Android Studio öffnen und Gradle synchronisieren.

```bash
./gradlew assembleDebug
```

## Tests

```bash
./gradlew testDebugUnitTest lintDebug
```

## Signierung

Ein signiertes Play-Store-AAB ist noch nicht vorhanden. Dafür wird ein separater privater Upload-Keystore benötigt. Keystore-Dateien und Passwörter gehören niemals in dieses Repository. Die spätere Signierung erfolgt über geschützte CI-Secrets.
