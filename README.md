# OPENTRACE для Windows

## Получить установщик (только браузер)
1. Создайте репозиторий на github.com и загрузите всё содержимое этой папки, включая `.github`
   (если `.github` не загрузилась: Add file → Create new file → `.github/workflows/build.yml`).
2. Actions → build → Run workflow. Дождитесь зелёной отметки.
3. Скачайте артефакт OPENTRACE-Windows.

## Установка
Распакуйте артефакт, дважды щёлкните `OPENTRACE_Installer.exe`, затем запускайте ярлык OPENTRACE.
Файл не подписан: SmartScreen может предупредить («Подробнее» → «Выполнить в любом случае»).

Данные: `%LOCALAPPDATA%\OPENTRACE`. Старая база из `~\.opentrace` автоматически не переносится.

## Разработчику
`build.py` собирает PyInstaller-папку, `installer/opentrace.iss` — установщик,
`.github/workflows/build.yml` выполняет тесты, сборку и проверку установки.
`.exe` из `dist/OPENTRACE` работают только вместе с папкой `_internal`.
