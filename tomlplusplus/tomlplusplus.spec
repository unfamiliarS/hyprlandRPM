Name:           tomlplusplus
Version:        3.4.0
Release:        1%{?dist}
Summary:        Header-only TOML parser and serializer for C++
License:        MIT
URL:            https://github.com/marzer/tomlplusplus
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  gcc-c++
BuildRequires:  meson
BuildRequires:  ninja-build

%description
%{summary}.

%package        devel
Summary:        Development files for %{name}

%description    devel
%{summary}.

%prep
%autosetup

%build
%meson -Dbuild_lib=false -Dcompile_library=false
%meson_build

%install
%meson_install

%files devel
%license LICENSE
%doc README.md
%{_includedir}/toml++/
%{_datadir}/cmake/%{name}/
%{_datadir}/pkgconfig/%{name}.pc

%changelog
* Fri Dec 25 2026 Hyprland RPM <packager@localhost> - 3.4.0-1
- Package the header-only library for hyprcursor and hyprpm.
