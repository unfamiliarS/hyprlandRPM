Name:           hyprland-autoname-workspaces
Version:        1.2.1
Release:        1%{?dist}
Summary:        Hyprland autoname workspaces

License:        ISC
URL:            https://github.com/hyprland-community/hyprland-autoname-workspaces
Source:         %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  cargo >= 1.80.0
BuildRequires:  rust >= 1.80.0
BuildRequires:  cargo-rpm-macros >= 24
BuildRequires:  make
BuildRequires:  systemd-rpm-macros
Requires:       hyprland

%description
This app automatically rename workspaces with icons of started
applications - tested with waybar.


%prep
%autosetup -p1
sed '/LICENSE.md$/d' -i Makefile
cargo vendor --locked vendor
%cargo_prep -v vendor


%build
%cargo_build
%{cargo_license} > LICENSE.dependencies
%{cargo_vendor_manifest}


%install
%make_install


%files
%license LICENSE.md LICENSE.dependencies cargo-vendor.txt
%doc README.md
%{_bindir}/%{name}
%{_userunitdir}/%{name}.service
%{_datadir}/%{name}/


%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 1.2.1-1
- Build for hyprland 0.54.x
