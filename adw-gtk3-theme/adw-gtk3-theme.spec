Name:           adw-gtk3-theme
Version:        6.5
Release:        1%{?dist}
Summary:        Adwaita-inspired GTK themes for illogical-impulse
License:        LGPL-2.1-only
URL:            https://github.com/lassekongo83/adw-gtk3
Source0:        %{url}/releases/download/v%{version}/adw-gtk3v%{version}.tar.xz
Source1:        %{url}/archive/refs/tags/v%{version}.tar.gz#/adw-gtk3-%{version}.tar.gz

BuildArch:      noarch

%description
Light and dark GTK themes from the upstream release, including the generated
stylesheets and assets.

%prep
%setup -q -c -a 1

%build

%install
mkdir -p %{buildroot}%{_datadir}/themes
cp -a adw-gtk3 adw-gtk3-dark %{buildroot}%{_datadir}/themes/

%files
%license adw-gtk3-%{version}/LICENSE
%{_datadir}/themes/adw-gtk3/
%{_datadir}/themes/adw-gtk3-dark/
