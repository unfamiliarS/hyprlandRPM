Name:           pyprland
Version:        3.4.6
Release:        1%{?dist}
Summary:        Hyprland extensions made easy

License:        MIT
URL:            https://github.com/hyprland-community/pyprland
Source:         %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  python3-devel >= 3.11
BuildRequires:  pyproject-rpm-macros
Recommends:     python3dist(questionary) >= 2.1.1

%description
Pyprland is a host process for multiple Hyprland extensions, aiming at
simplicity and efficiency.
It provides a variety of plugins you can enable to your liking.

%prep
%autosetup -p1
find -type f -exec sed -i '1s|^#!/bin/env python$|#!%{python3}|' {} +

%generate_buildrequires
%pyproject_buildrequires -R

%build
export PYPRLAND_BUILD_NATIVE=0
%pyproject_wheel
gcc %{build_cflags} %{build_ldflags} -o client/pypr-client client/pypr-client.c

%install
%pyproject_install
%pyproject_save_files pyprland
install -Dpm0755 client/pypr-client -t %{buildroot}%{_bindir}

%files -f %{pyproject_files}
%license LICENSE
%doc README.md
%{_bindir}/pypr
%{_bindir}/pypr-quickstart
%{_bindir}/pypr-gui
%{_bindir}/pypr-client

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 3.4.6-1
- Build for hyprland 0.54.x
