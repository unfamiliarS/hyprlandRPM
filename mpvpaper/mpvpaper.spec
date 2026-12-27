Name:           mpvpaper
Version:        1.9
Release:        1%{?dist}
Summary:        Video wallpapers for Wayland
License:        GPL-3.0-or-later
URL:            https://github.com/GhostNaN/mpvpaper
Source0:        %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(mpv)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-egl)
BuildRequires:  pkgconfig(wayland-protocols)
BuildRequires:  pkgconfig(wayland-scanner)

%description
Plays video wallpapers on Wayland outputs using libmpv and the layer shell protocol.

%prep
%autosetup

%build
%meson
%meson_build

%install
%meson_install
install -Dpm644 mpvpaper.man %{buildroot}%{_mandir}/man1/mpvpaper.1

%files
%license LICENSE
%doc README.md
%{_bindir}/mpvpaper
%{_bindir}/mpvpaper-holder
%{_mandir}/man1/mpvpaper.1*
