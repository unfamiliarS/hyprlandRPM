Name:           bibata-cursor-theme
Version:        2.0.7
Release:        1%{?dist}
Summary:        Bibata Modern Classic cursor theme
License:        GPL-3.0-only
URL:            https://github.com/ful1e5/Bibata_Cursor
Source0:        %{url}/releases/download/v%{version}/Bibata-Modern-Classic.tar.xz
Source1:        %{url}/archive/refs/tags/v%{version}.tar.gz#/Bibata_Cursor-%{version}.tar.gz

BuildArch:      noarch

%description
Bibata Modern Classic is the cursor theme selected by the end-4 Hyprland configuration.

%prep
%setup -q -c -a 1

%build

%install
mkdir -p %{buildroot}%{_datadir}/icons
cp -a Bibata-Modern-Classic %{buildroot}%{_datadir}/icons/

%files
%license Bibata_Cursor-%{version}/LICENSE
%{_datadir}/icons/Bibata-Modern-Classic/
