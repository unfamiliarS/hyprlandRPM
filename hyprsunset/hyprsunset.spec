Name:           hyprsunset
Version:        0.4.0
Release:        2%{?dist}
Summary:        An application to enable a blue-light filter on Hyprland
License:        BSD-3-Clause
URL:            https://github.com/hyprwm/hyprsunset
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Patch0:         0001-exit-cleanly-on-wayland-disconnect.patch

# https://fedoraproject.org/wiki/Changes/EncourageI686LeafRemoval
ExcludeArch:    %{ix86}

BuildRequires:  cmake >= 3.30
BuildRequires:  pkgconfig
%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif
BuildRequires:  systemd-rpm-macros

BuildRequires:  pkgconfig(hyprland-protocols) >= 0.4.0
BuildRequires:  pkgconfig(hyprlang)
BuildRequires:  pkgconfig(hyprutils)
BuildRequires:  pkgconfig(hyprwayland-scanner) >= 0.4.0
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-cursor)
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(wayland-protocols)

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
sed -i '/^ConditionEnvironment=WAYLAND_DISPLAY$/a ConditionEnvironment=XDG_CURRENT_DESKTOP=Hyprland' \
    %{buildroot}%{_userunitdir}/%{name}.service

%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service

%files
%license LICENSE
%doc README.md
%{_bindir}/%{name}
%{_userunitdir}/%{name}.service

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.4.0-1
- Build for hyprland 0.54.x
