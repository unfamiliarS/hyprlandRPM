%global sdbus_version 2.4.0

Name:           hyprlock
Version:        0.9.8
Release:        1%{?dist}
Summary:        Hyprland's GPU-accelerated screen locking utility
License:        BSD-3-Clause AND LGPL-2.1-or-later
URL:            https://github.com/hyprwm/hyprlock
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        https://github.com/Kistler-Group/sdbus-cpp/archive/refs/tags/v%{sdbus_version}.tar.gz#/sdbus-cpp-%{sdbus_version}.tar.gz

# https://fedoraproject.org/wiki/Changes/EncourageI686LeafRemoval
ExcludeArch:    %{ix86}

BuildRequires:  cmake >= 3.27
BuildRequires:  pkgconfig
%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif

BuildRequires:  cmake(hyprwayland-scanner) >= 0.4.4
BuildRequires:  pkgconfig(cairo)
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(hyprgraphics) >= 0.1.6
BuildRequires:  pkgconfig(hyprlang) >= 0.6.0
BuildRequires:  pkgconfig(hyprutils) >= 0.11.0
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(libsystemd) >= 238
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(pam)
BuildRequires:  pkgconfig(pangocairo)
BuildRequires:  pkgconfig(systemd)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(wayland-egl)
BuildRequires:  pkgconfig(wayland-protocols) >= 1.35
BuildRequires:  pkgconfig(xkbcommon)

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

%cmake -DCMAKE_BUILD_TYPE=Release -DHYPRLOCK_COMMIT=%{version} \
    -DHYPRLOCK_VERSION_COMMIT=%{version}
%cmake_build

%install
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake_install
rm %{buildroot}%{_datadir}/hypr/%{name}.conf

%files
%license LICENSE sdbus-cpp-%{sdbus_version}/COPYING
%doc README.md assets/example.conf
%{_bindir}/%{name}
%config(noreplace) %{_sysconfdir}/pam.d/%{name}

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.9.8-1
- Build for hyprland 0.54.x
