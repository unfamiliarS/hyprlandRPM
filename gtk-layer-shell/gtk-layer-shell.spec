Name:           gtk-layer-shell
Version:        0.10.1
Release:        1%{?dist}
Summary:        GTK 3 library for the Wayland Layer Shell protocol

License:        LGPL-3.0-or-later AND MIT
URL:            https://github.com/wmww/gtk-layer-shell
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  meson >= 0.54.0
BuildRequires:  ninja-build
BuildRequires:  pkgconfig
BuildRequires:  python3
BuildRequires:  pkgconfig(gtk+-3.0) >= 3.22.0
BuildRequires:  pkgconfig(gobject-introspection-1.0)
BuildRequires:  pkgconfig(wayland-client) >= 1.10.0
BuildRequires:  pkgconfig(wayland-scanner) >= 1.10.0
# The build uses staging/ext-session-lock/ext-session-lock-v1.xml.
BuildRequires:  pkgconfig(wayland-protocols) >= 1.26

%description
GTK 3 bindings for Wayland panels, notifications and other desktop surfaces
using the Layer Shell protocol.

%package        devel
Summary:        Development files for %{name}
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       pkgconfig(gtk+-3.0) >= 3.22.0
Requires:       pkgconfig(wayland-client) >= 1.10.0

%description    devel
Headers, pkg-config metadata and introspection data for %{name}.

%prep
%autosetup -p1

%build
%meson -Dintrospection=true -Dvapi=false -Ddocs=false -Dexamples=false -Dtests=false
%meson_build

%install
%meson_install

%files
%license LICENSE_LGPL.txt LICENSE_MIT.txt
%doc README.md CHANGELOG.md
%{_libdir}/libgtk-layer-shell.so.0
%{_libdir}/libgtk-layer-shell.so.%{version}
%{_libdir}/girepository-1.0/GtkLayerShell-0.1.typelib

%files devel
%{_includedir}/gtk-layer-shell/
%{_libdir}/libgtk-layer-shell.so
%{_libdir}/pkgconfig/gtk-layer-shell-0.pc
%{_datadir}/gir-1.0/GtkLayerShell-0.1.gir

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.10.1-1
- Build for hyprland 0.54.x
