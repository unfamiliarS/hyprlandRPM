# Сборка Hyprland 0.54.3

Hyprland использует `C++26`, поэтому для сборки требуется `gcc>=15`. В RO8 системным является `gcc13`, поэтому используем `gcc-toolset-15`.

## Сборка Hyprland

Порядок сборки будет следующим:

| Этап | Пакеты |
|---|---|
| 1 | `hyprutils`, `hyprwayland-scanner`, `hyprland-protocols`, `glaze`, `tomlplusplus` |
| 2 | `hyprlang`, `hyprgraphics`, `hyprwire`, `aquamarine` |
| 3 | `hyprcursor` |
| 4 | `hyprland` |

Пакеты одного этапа можно собирать параллельно. Для `aquamarine` нужен системный `libseat >= 0.8.0`, для Hyprland — `libinput >= 1.28`, `wayland-server >= 1.22.91` и `wayland-protocols >= 1.45`.

На РЕД ОС 8 [hyprland.spec](hyprland/hyprland.spec) сам собирает `libxkbcommon` 1.11.0. Исходники `udis86` входят в архив Hyprland.

## Сборка дополнительных пакетов

После публикации Hyprland и его зависимостей в `/home/hyprland/` сборка продолжается с этапа 5. В таблице указаны версии исходных пакетов и сокращённые хеши Git для проектов без подходящего тега.

| Этап | Пакеты |
|---|---|
| 5 | `xdg-desktop-portal-hyprland` 1.4.1, `hyprlock` 0.9.8, `hypridle` 0.1.8, `hyprland-qt-support` 0.1.0, `uwsm` 0.28.0, `hyprtoolkit` 0.5.4, `hyprpicker` 0.4.8, `hyprsunset` 0.4.0 |
| 6 | `hyprland-qtutils` 0.1.5, `hyprpolkitagent` 0.1.3, `hyprlauncher` 0.1.6, `hyprpaper` 0.8.5, `hyprpwcenter` 0.1.2, `hyprsysteminfo` 0.2.0, `hyprshot` 1.3.0, `hyprland-contrib` (`1f71628`), `hyprland-plugins` (`6acc073`) |
| 7 | `pyprland` 3.4.6, `hyprland-autoname-workspaces` 1.2.1, `swww` 0.11.2, `python-screeninfo` 0.8.1, `python-imageio-ffmpeg` 0.8.2 |
| 8 | `waypaper` 2.9 |

Запуск из корня проекта

```bash
./build-tools/build_hyprland.py
```

Скрипт собирает пакеты последовательно через Mock и после каждого пакета обновляет репозиторий. При повторном запуске он пропускает уже опубликованные версии. Для пересборки отдельного пакета с тем же номером релиза используйте `--force` с указанием имени пакета.

### Зависимости и ограничения версий

- `hyprland-qt-support` нужен для `hyprland-qtutils` и `hyprpolkitagent`. Для сборки агента Mock устанавливает системный `polkit-qt6-1-devel` из подключённого репозитория. Подходит версия 0.200.0. Версия агента 0.2.0 требует функций Hyprtoolkit, которых нет в 0.5.4.
- `hyprtoolkit` нужен для `hyprlauncher`, `hyprpaper`, `hyprpwcenter` и `hyprsysteminfo`. Версии Hyprtoolkit 0.6.0 и Hyprlauncher 0.1.7 требуют более новый `hyprutils`, чем собранная версия 0.11.0.
- Портал 1.4.1 использует `hyprland-protocols` 0.7.0 и Qt 6. Для версии 1.5.0 нужны `hyprland-protocols >= 0.8.0` и `hyprtoolkit >= 0.6.0`. Портал, `hyprlock` и `hypridle` собирают статическую копию sdbus-c++ 2.4.0.
- `grimblast` из `hyprland-contrib` требует `hyprpicker`. Системный `hyprpicker` 0.4.1 зависит от старой `libhyprutils.so.1`, поэтому собираем 0.4.8 с `libhyprutils.so.10`. Коммит `1f71628` использует захват по геометрии окна, доступный в `grim` 1.5.0.
- [Официальные плагины](https://github.com/hyprwm/hyprland-plugins/blob/main/hyprpm.toml) привязаны к Hyprland 0.54.3. Для сборки нужен `hyprland-devel` того же релиза. Библиотеки плагинов устанавливаются в `/usr/lib64/hyprland/`.
- Из коммита `6acc073` собираются семь плагинов. `hyprscrolling` использует удалённый интерфейс `IHyprLayout`. В Hyprland 0.54.3 прокрутка встроена и включается через `general { layout = scrolling }`. Для `hyprtrails` нужен удалённый `HookSystemManager`. [Настройка scrolling](https://wiki.hypr.land/0.54.0/Configuring/Scrolling-Layout/)
- Для `swww` нужен Rust 1.89 или новее. Оба Rust-пакета загружают зависимости через `cargo vendor --locked` в Mock. Для этого в профиле должен быть доступ к crates.io.
- `waypaper` требует `gtk3`, `python3-screeninfo` и `python3-imageio-ffmpeg`. Для `screeninfo` оставлена версия 0.8.1, поскольку для 0.9.0 нужен отсутствующий в профиле `uv-build`. Для работы с видео нужен `ffmpeg`. В качестве движка обоев можно выбрать `swww` или `hyprpaper`.

## Сборка зависимостей end-4

Для Hyprland 0.54.3 используем [end-4/dots-hyprland 2026.05.11](https://github.com/end-4/dots-hyprland/releases/tag/2026.05.11). Этот выпуск рассчитан на конфигурацию Hyprland до перехода на Lua в версии 0.55.

| Этап | Пакеты |
|---|---|
| 9 | `cpptrace` 1.0.4, `uv` 0.14.0, `matugen` 4.2.0, `microtex` (`0e3707f`), `wf-recorder` 0.6.0, `mpvpaper` 1.9, `songrec` 0.6.9, `end4-fonts`, `bibata-cursor-theme` 2.0.7, `adw-gtk3-theme` 6.5, `darkly` 0.6.3, `starship` 1.28.1 |
| 10 | `quickshell` 0.2.1 (`7511545`) |

После сборки Hyprland и дополнительных пакетов запустите только этапы 9 и 10 из корня проекта.

```bash
./build-tools/build_hyprland.py --end-4
```

Запуск без аргументов проходит все десять этапов. При повторном запуске скрипт пропускает уже опубликованные версии. Для сборки только исходных RPM добавьте `--srpm-only`.

- Quickshell использует коммит из [пакета end-4](https://github.com/end-4/dots-hyprland/blob/2026.05.11/sdata/dist-arch/illogical-impulse-quickshell-git/PKGBUILD). Для сборки нужны GCC Toolset 15, Qt 6.9.3 и `wayland-protocols >= 1.41`. Mock должен видеть опубликованный на этапе 9 `cpptrace-devel`. Quickshell проверяет поддержку `libunwind` при конфигурировании.
- Для `uv` нужен Rust 1.98 или новее. В обновлениях РЕД ОС 8 доступен Rust 1.99.1. При подготовке `uv`, `matugen` и `songrec` команда `cargo vendor --locked` загружает зависимости в Mock. Нужен доступ к crates.io и к GitHub для [закреплённой версии cpal](https://github.com/marin-m/SongRec/blob/0.6.9/Cargo.toml).
- Для `songrec` 0.6.9 подходят GTK 4.14 и libadwaita 1.5. Версии 0.7.6 и 0.8.4 требуют libadwaita 1.8, а в РЕД ОС 8 доступна 1.7.12. Для `wf-recorder` нужен PipeWire 1.0.5 или новее.
- `end4-fonts` устанавливает Material Symbols Rounded, Readex Pro, Space Grotesk и Rubik. Material Icons, JetBrains Mono Nerd Font и Twemoji берутся из репозиториев РЕД ОС. Установщик end-4 отдельно загружает Google Sans Flex. Пакеты Bibata и adw-gtk3 используют готовые файлы из релизов. Darkly собирается для Qt 6 без декораций KWin.

Эти этапы публикуют RPM в `/home/hyprland/`.

### Установка end-4 на РЕД ОС 8

После сборки запустите из корня проекта от обычного пользователя.

```bash
./build-tools/install_end4.sh
```

Скрипт загружает выпуск 2026.05.11, проверяет контрольную сумму и добавляет поддержку РЕД ОС в `./setup install`. Адаптированный выпуск хранится в `~/.local/share/dots-hyprland-2026.05.11/`. Для повторной установки можно запустить `./setup install` из этого каталога.

DNF запрашивает пароль через `sudo` и показывает список пакетов. Репозитории `stapel80` и `stapel80-updates` подключаются только для этой операции. Из них устанавливаются в том числе `cliphist` и `jetbrainsmono-nerd-fonts`. Затем `uv` создаёт окружение Python 3.12 в `~/.local/state/quickshell/.venv`.

Перед копированием конфигов установщик проверяет их через `Hyprland --verify-config`. Заменяемые файлы из `~/.config` и `~/.local/share` сохраняются в `~/.local/state/end4-backup.*`. Точный путь выводится в терминале. Настройки DP-1 на 165 Гц и переключение раскладки Alt+Shift записываются в пользовательские файлы Hyprland.

После установки завершите текущий сеанс и выберите Hyprland на экране входа. Панель, уведомления и диалоги Polkit обслуживает Quickshell. При первом запуске он устанавливает штатные обои end-4 из `~/.config/quickshell/ii/assets/images/default_wallpaper.png`. Этот же файл указан в `hyprpaper.conf` для ручного запуска Hyprpaper.

Терминал открывается через Super+Enter, выбор обоев через Ctrl+Super+T, список сочетаний клавиш через Super+/.

Для анимированных обоев положите видео в `~/Pictures/Wallpapers` или откройте нужную папку в селекторе. Поддерживаются MP4, WebM, MKV, AVI и MOV. FFmpeg извлекает первый кадр для превью и палитры, а mpvpaper воспроизводит ролик без звука по кругу. Для возврата к статичным обоям выберите изображение в том же селекторе.

Kitty запускает `/bin/bash`. Установщик добавляет инициализацию Starship в `~/.bashrc` для интерактивных сеансов, если её там ещё нет. При изменении файла исходная версия сохраняется в `end4-backup.*/.bashrc`. Пользовательские настройки Fish сохраняются.

### Оформление Qt 5 и Qt 6 в Hyprland

В Hyprland и Plasma используется штатное оформление РЕД ОС. Установщик берёт шрифты Noto Sans и Noto Sans Mono из профиля `kde-settings`, выбирает Breeze, RedOSDark, Papirus-Dark и курсор RedOS-Cursors-Light. GTK использует RedOS-Red-Dark. Оформление панели end-4 продолжает меняться с обоями. Автоматическая смена темы Qt и генерация CSS для GTK отключены.

Установщик выбирает Breeze с палитрой RedOSDark в `qt5ct`. Для светлой палитры при установке задайте

```bash
REDOS_QT5_THEME=RedOSLight ./build-tools/install_end4.sh
```

В `~/.config/hypr/custom/env.conf` задаются `QT_QPA_PLATFORMTHEME=kde` и путь к локальному плагину в `~/.local/lib/qt5-redos/plugins`. Плагин перенаправляет запрос темы KDE в `qt5ct` только для Qt 5. Qt 6 загружает Breeze и палитру из `kdeglobals` через плагин KDE. После изменения настроек войдите в Hyprland заново.

Для `redos-dispatcher` и `redos-security-manager-gui`, если они установлены, создаются пользовательские ярлыки и скрипты в `~/.local/bin`. Они используют отдельный каталог `~/.config/redos-qt5` с копией цветовой схемы KDE и ссылкой на общие настройки `qt5ct`. При смене палитры в `qt5ct` вручную обновите и эту копию. Например, для светлой темы выполните

```bash
cp /usr/share/color-schemes/RedOSLight.colors ~/.config/redos-qt5/kdeglobals
```

Плагин собирается из [исходников проекта](build-tools/end4/qt5-theme/) через `qmake-qt5` с приватными заголовками Qt. После обновления Qt 5 пересоберите его для установленной версии. Приложения с собственным стилем или изолированным окружением могут игнорировать настройку.

## Настройка Hyprpaper 0.8.5

Готовый [hyprpaper.conf](hyprpaper/hyprpaper.conf) устанавливается в `/usr/share/doc/hyprpaper/hyprpaper.conf`. Для всех мониторов выбран фон РЕД ОС `RedOS-Office-Dark.png` из пакета `redos-wallpapers`. Чтобы применить пример без перезаписи существующей конфигурации, выполните

```bash
mkdir -p ~/.config/hypr
cp -n /usr/share/doc/hyprpaper/hyprpaper.conf ~/.config/hypr/hyprpaper.conf
```

Для переноса старых настроек уберите строки `preload` и перенесите каждую пару «монитор, путь» в отдельный блок `wallpaper { ... }`. Для всех мониторов используется `monitor = *`. [Документация Hyprpaper](https://wiki.hypr.land/0.54.0/Hypr-Ecosystem/hyprpaper/)
