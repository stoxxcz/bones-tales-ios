# Bones' Tales: The Manor для iPhone

Скрипты сборки запускают локальную копию RPG Maker VX Ace на движке [mkxp-z Reworked](https://github.com/BookerRues9/mkxp-z-android-reworked). В репозитории есть исходники изменений и скрипт упаковки. Для игры понадобится свой архив или распакованная папка.

## Сборка

1. Запусти **Actions → iOS runtime → Run workflow** и скачай артефакт `BonesTales-runtime`. Извлеки из него `BonesTales-runtime.ipa`.
2. На компьютере с Python 3.10+ собери `.ipa` из локального архива игры.

   ```sh
   python tools/package_ipa.py BonesTales-runtime.ipa BT_The_Manor_0.31.4.zip BonesTales-0.31.4-en.ipa --build-id 0.31.4-en
   ```

   Для распакованной версии укажи папку с `Game.ini` вместо ZIP. Для русской сборки укажи её фактическую версию и суффикс `-ru` в `--build-id`. Суффикс обозначает язык входных файлов.
3. Перенеси готовый `.ipa` на iPhone. В [LiveContainer](https://github.com/LiveContainer/LiveContainer#installing-apps) нажми **+** и выбери файл. В первый запуск игра скопирует ресурсы в доступную для записи папку `Documents/Manor-<версия>-<язык>`. Для английской `0.31.4` понадобится примерно 2,3 ГБ под приложение с ресурсами и рабочую копию, не считая скачанного `.ipa`.

Минимальная версия iOS для движка — 14. LiveContainer использует собственные [системные требования](https://github.com/LiveContainer/LiveContainer#requirements). Совместимость с конкретной версией LiveContainer нужно проверить на iPhone.

Сенсорная раскладка включает крестовину, подтверждение, отмену и меню, бег, пропуск текста и L/R для перехода по страницам. Для своей раскладки положи `mkxpz-touch.json` рядом с `Game.ini`.

Исходник движка закреплён в workflow. Изменения к нему лежат в `patches/manor-ios.patch` и распространяются на условиях лицензии [mkxp-z](https://github.com/BookerRues9/mkxp-z-android-reworked/blob/1.0.2/app/jni/mkxp-z/COPYING).
