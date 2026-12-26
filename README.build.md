# Сборка Hyprland 0.54.3

Hyprland использует `C++26`, поэтому для сборки требуется `gcc>=15`. В RO8 системным является `gcc13`, поэтому используем `gcc-toolset-15`.

## Сборка Hyprland

Порядок сборки будет следующим:

| Этап | Пакеты |
|---|---|
| 1 | `hyprutils`, `hyprwayland-scanner`, `glaze`, `tomlplusplus` |
| 2 | `hyprlang`, `hyprgraphics`, `hyprwire`, `aquamarine` |
| 3 | `hyprcursor` |
| 4 | `hyprland` |

Пакеты одного этапа можно собирать параллельно. Для `aquamarine` нужен системный `libseat >= 0.8.0`, для Hyprland — `libinput >= 1.28`, `wayland-server >= 1.22.91` и `wayland-protocols >= 1.45`.

На РЕД ОС 8 [hyprland.spec](hyprland/hyprland.spec) сам собирает `libxkbcommon` 1.11.0. Исходники `udis86` и `hyprland-protocols` входят в архив Hyprland.
