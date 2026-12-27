Name:           python-imageio-ffmpeg
Version:        0.8.2
Release:        1%{?dist}
Summary:        FFMPEG wrapper for Python

License:        BSD-2-Clause
URL:            https://github.com/imageio/imageio-ffmpeg
Source:         %{url}/archive/refs/tags/v%{version}.tar.gz#/imageio-ffmpeg-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel >= 3.11
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-setuptools

%global _description %{expand:
FFMPEG wrapper for Python.}

%description %_description

%package -n python3-imageio-ffmpeg
Summary:        %{summary}
Requires:       /usr/bin/ffmpeg

%description -n python3-imageio-ffmpeg %_description

%prep
%autosetup -p1 -n imageio-ffmpeg-%{version}

%generate_buildrequires
%pyproject_buildrequires -R

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files imageio_ffmpeg

%files -n python3-imageio-ffmpeg -f %{pyproject_files}
%doc README.md
%license LICENSE

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.8.2-1
- Build for hyprland 0.54.x
