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

Сборки `main` подписываются постоянным ключом LoweeFox CI. Чтобы обновить
приложение с сохранением данных, установите новый APK поверх старого.
Сборки из pull request используют временную отладочную подпись.
SHA-256 сертификата `main`:
`700c73e426a83f7e8a32be8ccd68d28730da76e6c2c958605d684e08e01a5738`.

## Сборка

Workflow запускается при изменениях в `android/`, `VERSION`, самом workflow,
а также вручную через **Run workflow**. После push в `main` эмулятор Android 15
проверяет запуск, создание вкладки и загрузку локальной страницы с JavaScript.
Скриншоты доступны в **Android-screenshots**. Для подписи в Actions используются
секреты `LOWEEFOX_CI_KEYSTORE` (PKCS12 в Base64) и `LOWEEFOX_CI_PASSWORD`.

Локально нужны JDK 21, Gradle 9.6.0, Android SDK Platform 37.2,
Build Tools 36.0.0 и переменная `ANDROID_HOME`.
Из каталога `android/`:

```shell
gradle :app:testDebugUnitTest :app:assembleDebug
```

Файл: `app/build/outputs/apk/debug/app-debug.apk`.
GeckoView 162.0.20261214154921 распространяется на условиях MPL 2.0.
[Исходники движка](https://hg.mozilla.org/releases/mozilla-release/rev/fdd738b6e67272b321ff9d63b5fe032badd32d90).
