Name:           hyprland-qt-support
Version:        0.1.0
Release:        8%{?dist}
Summary:        A Qt6 Qml style provider for hypr* apps
License:        BSD-3-Clause
URL:            https://github.com/hyprwm/hyprland-qt-support
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch:          cmake.patch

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
BuildRequires:  qt6-rpm-macros

BuildRequires:  cmake(Qt6Quick) >= 6.6
BuildRequires:  cmake(Qt6QuickControls2)
BuildRequires:  cmake(Qt6Qml)

BuildRequires:  pkgconfig(hyprlang) >= 0.6.0

%description
%{summary}.

%prep
%autosetup -p1

%build
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake -DCMAKE_BUILD_TYPE=Release -DINSTALL_QMLDIR=%{_qt6_qmldir}
%cmake_build

%install
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake_install

%files
%license LICENSE
%doc README.md
%{_libdir}/libhyprland-quick-style-impl.so
%{_libdir}/libhyprland-quick-style.so
%{_qt6_qmldir}/org/hyprland/

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.1.0-8
- Build for hyprland 0.54.x
