# Saitenwerk Lite 3.3.12

Android-Studio-Projekt – Version 3.3.12-lite, versionCode 3390.
Paket: de.saitenwerk.app. Mindestversion Android 8.0 (API 26).
Compile/Target SDK: 36. Java/Kotlin JVM target: 17.

Öffnen: Diesen Ordner in Android Studio öffnen und Gradle synchronisieren.
Build: ./gradlew assembleDebug
Tests: ./gradlew testDebugUnitTest lintDebug

Der Play-Store-Upload benötigt den separaten privaten Upload-Keystore
und die zugehörigen GitHub Actions Secrets. Keystore-Dateien gehören
niemals in dieses Repository.
