Name:           python-screeninfo
Version:        0.8.1
Release:        5%{?dist}
Summary:        Fetch location and size of physical screens

License:        MIT
URL:            https://github.com/rr-/screeninfo
Source:         %{url}/archive/refs/tags/%{version}.tar.gz#/screeninfo-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel >= 3.11
BuildRequires:  pyproject-rpm-macros
BuildRequires:  %{py3_dist pytest}

%global _description %{expand:
Fetch location and size of physical screens.}

%description %_description

%package -n python3-screeninfo
Summary:        %{summary}

%description -n python3-screeninfo %_description

%prep
%autosetup -p1 -n screeninfo-%{version}

%generate_buildrequires
%pyproject_buildrequires -R

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files screeninfo

%check
%pytest

%files -n python3-screeninfo -f %{pyproject_files}
%doc README.md
%license LICENSE.md

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.8.1-5
- Build for hyprland 0.54.x
