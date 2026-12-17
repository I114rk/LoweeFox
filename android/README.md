# LoweeFox для Android

Android 9 и новее. Используется GeckoView, интерфейс написан на Java и XML.
Значок лисы открывает стартовую страницу, `+` создаёт вкладку, кнопка с
числом открывает список вкладок. В меню `⋮` находятся закладки и история.
Запросы из адресной строки выполняются в DuckDuckGo.

## Как получить APK

1. В [Android APK](https://github.com/I114rk/LoweeFox/actions/workflows/android.yml)
   выберите успешную сборку ветки `main`.
2. В разделе **Artifacts** скачайте **LoweeFox-Android** и распакуйте ZIP.
3. Откройте `LoweeFox-0.2.0-android.apk` на телефоне. Рядом с APK находится
   файл контрольных сумм SHA-256.

Это тестовый APK. Подпись отладочного ключа на новом runner может отличаться
от предыдущей. Android тогда требует удалить старую тестовую сборку перед
установкой новой, что удалит её локальные данные.

## Сборка

Workflow запускается при изменениях в `android/`, `VERSION`, самом workflow,
а также вручную через **Run workflow**. Локально нужны JDK 21, Gradle 9.4.1,
Android SDK Platform 37.0, Build Tools 36.0.0 и переменная `ANDROID_HOME`.
Из каталога `android/`:

```shell
gradle :app:testDebugUnitTest :app:assembleDebug
```

Файл: `app/build/outputs/apk/debug/app-debug.apk`.
GeckoView 162.0.20261214154921 распространяется на условиях MPL 2.0.
[Исходники движка](https://hg.mozilla.org/releases/mozilla-release/rev/fdd738b6e67272b321ff9d63b5fe032badd32d90).
