Name:           hyprland-qtutils
Version:        0.1.5
Release:        3%{?dist}
Summary:        Hyprland Qt/qml utility apps
License:        BSD-3-Clause
URL:            https://github.com/hyprwm/hyprland-qtutils
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch:          fix-build.diff

# https://fedoraproject.org/wiki/Changes/EncourageI686LeafRemoval
ExcludeArch:    %{ix86}

BuildRequires:  cmake
BuildRequires:  pkgconfig
BuildRequires:  qt6-rpm-macros
%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif

BuildRequires:  cmake(Qt6Quick) >= 6.5
BuildRequires:  cmake(Qt6QuickControls2)
BuildRequires:  cmake(Qt6WaylandClient)
BuildRequires:  cmake(Qt6WaylandClientPrivate)
BuildRequires:  cmake(Qt6Widgets)
BuildRequires:  qt6-qtbase-private-devel

BuildRequires:  pkgconfig(hyprutils)
BuildRequires:  wayland-devel

Requires:       hyprland-qt-support%{?_isa}

%description
%{summary}.

%prep
%autosetup -p1

%build
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake -DCMAKE_BUILD_TYPE=Release
%cmake_build

%install
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
%cmake_install

%files
%license LICENSE
%doc README.md
%{_bindir}/hyprland-dialog
%{_bindir}/hyprland-donate-screen
%{_bindir}/hyprland-update-screen

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.1.5-3
- Build for hyprland 0.54.x
