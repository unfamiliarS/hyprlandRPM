Name:           waybar
Version:        0.16.0
Release:        1%{?dist}
Summary:        Highly customizable Wayland bar for Hyprland, Sway and wlroots-based compositors
License:        MIT AND BSL-1.0 AND ISC AND HPND-sell-variant
URL:            https://github.com/Alexays/Waybar
Source0:        %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        waybar-hyprland.jsonc

BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  meson >= 0.59.0
BuildRequires:  ninja-build
BuildRequires:  pkgconfig
BuildRequires:  scdoc >= 1.9.2
BuildRequires:  systemd-rpm-macros

BuildRequires:  pkgconfig(catch2) >= 3.0.0
BuildRequires:  pkgconfig(date)
BuildRequires:  pkgconfig(dbusmenu-gtk3-0.4)
BuildRequires:  pkgconfig(fmt) >= 8.1.1
BuildRequires:  pkgconfig(gdk-pixbuf-2.0)
BuildRequires:  pkgconfig(gio-unix-2.0)
BuildRequires:  pkgconfig(giomm-2.4) >= 2.4.0
BuildRequires:  pkgconfig(gtk-layer-shell-0) >= 0.9.0
BuildRequires:  pkgconfig(gtkmm-3.0) >= 3.22.0
BuildRequires:  pkgconfig(jack)
BuildRequires:  pkgconfig(jsoncpp) >= 1.9.2
BuildRequires:  pkgconfig(libevdev)
BuildRequires:  pkgconfig(libinput)
BuildRequires:  pkgconfig(libmpdclient)
BuildRequires:  pkgconfig(libnl-3.0)
BuildRequires:  pkgconfig(libnl-genl-3.0)
BuildRequires:  pkgconfig(libpipewire-0.3)
BuildRequires:  pkgconfig(libpulse)
BuildRequires:  pkgconfig(libsystemd)
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(playerctl) >= 2.0.0
BuildRequires:  pkgconfig(sigc++-2.0)
BuildRequires:  pkgconfig(spdlog) >= 1.15.2
BuildRequires:  pkgconfig(systemd)
BuildRequires:  pkgconfig(upower-glib)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-cursor)
BuildRequires:  pkgconfig(wayland-protocols) >= 1.41
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(xkbregistry)

Enhances:       sway
Enhances:       hyprland
Recommends:     (font(fontawesome5free) or font(fontawesome))
Recommends:     pavucontrol
Suggests:       font(fontawesome5free)

%description
%{summary}.

%prep
%autosetup -p1 -n Waybar-%{version}

%build
%meson \
    -Dcava=disabled -Dgps=disabled -Dsndio=disabled -Dwwan=disabled \
    -Dwireplumber=disabled -Dtests=enabled
%meson_build

%install
%meson_install
# Keep the RED OS config path so RPM preserves existing local changes.
mv %{buildroot}%{_sysconfdir}/xdg/%{name}/config.jsonc config.sway.jsonc
install -pm0644 %{SOURCE1} %{buildroot}%{_sysconfdir}/xdg/%{name}/config

%check
%meson_test

%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service

%files
%license LICENSE
%doc README.md config.sway.jsonc
%dir %{_sysconfdir}/xdg/%{name}
%config(noreplace) %{_sysconfdir}/xdg/%{name}/config
%config(noreplace) %{_sysconfdir}/xdg/%{name}/style.css
%{_bindir}/%{name}
%{_mandir}/man5/%{name}*
%{_userunitdir}/%{name}.service

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.16.0-1
- Build for hyprland 0.54.x

* Tue Jun 27 2023 Alexey Rylov <alexey.rylov@red-soft.ru> - 0.9.17-1
- Update to 0.9.17

* Sat May 28 2022 Anton Fadeev <anton.fadeev@red-soft.ru> - 0:0.9.8-1
- Initial build
