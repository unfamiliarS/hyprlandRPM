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
- Для `swww` нужен Rust 1.89 или новее. Оба Rust-пакета загружают зависимости через `cargo vendor --locked` в Mock. Для этого в профиле должен быть доступ к crates.io.
- `waypaper` требует `gtk3`, `python3-screeninfo` и `python3-imageio-ffmpeg`. Для `screeninfo` оставлена версия 0.8.1, поскольку для 0.9.0 нужен отсутствующий в профиле `uv-build`. Для работы с видео нужен `ffmpeg`. В качестве движка обоев можно выбрать `swww` или `hyprpaper`.

### Настройка Hyprpaper 0.8.5

Готовый [hyprpaper.conf](hyprpaper/hyprpaper.conf) устанавливается в `/usr/share/doc/hyprpaper/hyprpaper.conf`. Для всех мониторов выбран фон РЕД ОС `RedOS-Office-Dark.png` из пакета `redos-wallpapers`. Чтобы применить пример без перезаписи существующей конфигурации, выполните

```bash
mkdir -p ~/.config/hypr
cp -n /usr/share/doc/hyprpaper/hyprpaper.conf ~/.config/hypr/hyprpaper.conf
```

Для переноса старых настроек уберите строки `preload` и перенесите каждую пару «монитор, путь» в отдельный блок `wallpaper { ... }`. Для всех мониторов используется `monitor = *`. [Документация Hyprpaper](https://wiki.hypr.land/0.54.0/Hypr-Ecosystem/hyprpaper/)
