%global sdbus_version 2.4.0

Name:           hypridle
Version:        0.1.8
Release:        2%{?dist}
Summary:        Hyprland's idle daemon
License:        BSD-3-Clause AND LGPL-2.1-or-later
URL:            https://github.com/hyprwm/hypridle
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        https://github.com/Kistler-Group/sdbus-cpp/archive/refs/tags/v%{sdbus_version}.tar.gz#/sdbus-cpp-%{sdbus_version}.tar.gz

# https://fedoraproject.org/wiki/Changes/EncourageI686LeafRemoval
ExcludeArch:    %{ix86}

BuildRequires:  cmake
BuildRequires:  pkgconfig
%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif
BuildRequires:  systemd-rpm-macros

BuildRequires:  cmake(hyprwayland-scanner) >= 0.4.4
BuildRequires:  pkgconfig(hyprland-protocols) >= 0.7.0
BuildRequires:  pkgconfig(hyprlang) >= 0.6.0
BuildRequires:  pkgconfig(hyprutils)
BuildRequires:  pkgconfig(libsystemd) >= 238
BuildRequires:  pkgconfig(systemd)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(wayland-protocols)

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
rm %{buildroot}%{_datadir}/hypr/hypridle.conf
sed -i '/^ConditionEnvironment=WAYLAND_DISPLAY$/a ConditionEnvironment=XDG_CURRENT_DESKTOP=Hyprland' \
    %{buildroot}%{_userunitdir}/%{name}.service

%files
%license LICENSE sdbus-cpp-%{sdbus_version}/COPYING
%doc README.md assets/example.conf
%{_bindir}/%{name}
%{_userunitdir}/%{name}.service

%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service

%postun
%systemd_user_postun %{name}.service

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.1.8-1
- Build for hyprland 0.54.x
