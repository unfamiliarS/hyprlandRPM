Name:           waypaper
Version:        2.9
Release:        1%{?dist}
Summary:        GUI wallpaper setter for Wayland

License:        GPL-3.0-or-later
URL:            https://github.com/anufrievroman/waypaper
Source:         %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  desktop-file-utils
BuildRequires:  python3-devel >= 3.11
BuildRequires:  pyproject-rpm-macros

Requires:       gtk3
Requires:       python3-imageio-ffmpeg
Requires:       python3-screeninfo
Recommends:     swww

%description
GUI wallpaper setter for Wayland and Xorg window managers. It works as
a frontend for popular wallpaper backends like swaybg, swww, wallutils and feh.

%prep
%autosetup -p1

%generate_buildrequires
%pyproject_buildrequires -R

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files waypaper

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/*.desktop

%files -f %{pyproject_files}
%license LICENSE
%doc README.md
%{_bindir}/waypaper
%{_bindir}/waypaperd
%{_datadir}/systemd/user/waypaperd.service
%{_datadir}/applications/waypaper.desktop
%{_datadir}/icons/hicolor/scalable/apps/waypaper.svg
%{_datadir}/man/man1/waypaper.1.*

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 2.9-1
- Build for hyprland 0.54.x
