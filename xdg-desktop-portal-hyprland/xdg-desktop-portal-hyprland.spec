%global sdbus_version 2.4.0

Name:           xdg-desktop-portal-hyprland
Epoch:          1
Version:        1.4.1
Release:        1%{?dist}
Summary:        xdg-desktop-portal backend for hyprland

License:        BSD-3-Clause AND LGPL-2.1-or-later
URL:            https://github.com/hyprwm/xdg-desktop-portal-hyprland
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        https://github.com/Kistler-Group/sdbus-cpp/archive/refs/tags/v%{sdbus_version}.tar.gz#/sdbus-cpp-%{sdbus_version}.tar.gz

BuildRequires:  cmake
BuildRequires:  pkgconfig
%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif
BuildRequires:  systemd-rpm-macros

BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(hyprland-protocols) >= 0.7.0
BuildRequires:  pkgconfig(hyprlang) >= 0.6.0
BuildRequires:  pkgconfig(hyprutils)
BuildRequires:  pkgconfig(hyprwayland-scanner) >= 0.4.2
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(libpipewire-0.3) >= 1.1.82
BuildRequires:  pkgconfig(libspa-0.2)
BuildRequires:  pkgconfig(uuid)
BuildRequires:  pkgconfig(libsystemd) >= 238
BuildRequires:  cmake(Qt6Widgets)
BuildRequires:  pkgconfig(systemd)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(wayland-protocols)

Requires:       dbus
# required for Screenshot portal implementation
Requires:       grim
Recommends:     hyprpicker
Requires:       xdg-desktop-portal
Recommends:     xdg-desktop-portal-gtk
# required for hyprland-share-picker
Requires:       slurp
Requires:       qt6-qtwayland

Enhances:       hyprland
Supplements:    hyprland

Provides:       bundled(sdbus-cpp) = %{sdbus_version}

%description
%{summary}.


%prep
%autosetup -p1
tar -xf %{SOURCE1}


%build
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
pushd sdbus-cpp-%{sdbus_version}
%cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_LIBDIR=%{_libdir} \
    -DBUILD_SHARED_LIBS=OFF -DSDBUSCPP_BUILD_DOCS=OFF
%cmake_build
DESTDIR="$PWD/stage" cmake --install %{_vpath_builddir}
export PKG_CONFIG_PATH="$PWD/stage%{_libdir}/pkgconfig"
export CXXFLAGS="$CXXFLAGS -I$PWD/stage%{_includedir}"
export LDFLAGS="$LDFLAGS -L$PWD/stage%{_libdir}"
popd

%cmake -DCMAKE_BUILD_TYPE=Release
%cmake_build


%install
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake_install


%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service


%files
%license LICENSE sdbus-cpp-%{sdbus_version}/COPYING
%doc README.md
%{_bindir}/hyprland-share-picker
%{_datadir}/dbus-1/services/org.freedesktop.impl.portal.desktop.hyprland.service
%{_datadir}/xdg-desktop-portal/portals/hyprland.portal
%{_libexecdir}/%{name}
%{_userunitdir}/%{name}.service


%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 1.4.1-1
- Build for hyprland 0.54.x
