%bcond_with check

Name:           matugen
Version:        4.2.0
Release:        1%{?dist}
Summary:        Material You color schemes for desktop themes
License:        GPL-2.0-or-later
URL:            https://github.com/InioX/matugen
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  cargo-rpm-macros >= 28.5
BuildRequires:  cargo >= 1.92.0
BuildRequires:  rust >= 1.92.0
BuildRequires:  gcc
BuildRequires:  pkgconfig(openssl)

%description
Generates color palettes and renders templates for Hyprland, Hyprlock and desktop applications.

%prep
%autosetup -n matugen-%{version}
cargo vendor --locked vendor > cargo-sources.toml
# Prevent brp-mangle-shebangs from treating Rust attributes as script headers.
find vendor -type f -name '*.rs' -perm /111 -exec chmod a-x {} +
%cargo_prep -N
cat cargo-sources.toml >> .cargo/config.toml

%build
%cargo_build -- --locked
%{__cargo} tree --locked -p %{name} --edges normal,build --prefix none \
    --format '{p} {l}' | sort -u > LICENSE.dependencies

%install
install -Dpm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}

%if %{with check}
%check
%cargo_test
%endif

%files
%license LICENSE LICENSE.dependencies
%doc README.md CHANGELOG.md
%{_bindir}/%{name}
