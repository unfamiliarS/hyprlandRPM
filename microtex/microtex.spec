%global commit 0e3707f6dafebb121d98b53c64364d16fefe481d

Name:           microtex
Version:        0
Release:        1.git0e3707f%{?dist}
Summary:        LaTeX formula renderer for illogical-impulse
License:        MIT
URL:            https://github.com/NanoMichael/MicroTeX
Source0:        %{url}/archive/%{commit}.tar.gz#/MicroTeX-%{commit}.tar.gz

BuildRequires:  cmake >= 3.16
BuildRequires:  gcc-c++
BuildRequires:  ninja-build
BuildRequires:  pkgconfig(cairomm-1.0)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(gtkmm-3.0)
BuildRequires:  pkgconfig(gtksourceviewmm-3.0)
BuildRequires:  pkgconfig(tinyxml2)

%description
MicroTeX renders mathematical expressions for the illogical-impulse sidebar.

%prep
%autosetup -n MicroTeX-%{commit}

%build
%cmake -GNinja -DBUILD_SHARED_LIBS=OFF -DGRAPHICS_DEBUG=OFF
%cmake_build

%install
# The QML client looks for the executable and its resources under /opt/MicroTeX.
install -Dpm755 %{_vpath_builddir}/LaTeX %{buildroot}/opt/MicroTeX/LaTeX
cp -a %{_vpath_builddir}/res %{buildroot}/opt/MicroTeX/

%files
%license LICENSE
%doc README.md
/opt/MicroTeX/
