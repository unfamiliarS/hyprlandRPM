Name:           uv
Version:        0.14.0
Release:        1%{?dist}
Summary:        Python package and environment manager
License:        MIT OR Apache-2.0
URL:            https://github.com/astral-sh/uv
Source0:        %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  cargo-rpm-macros >= 28.5
BuildRequires:  cargo >= 1.98.0
BuildRequires:  rust >= 1.98.0
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(libzstd)
BuildRequires:  pkgconfig(zlib)

%description
Python package manager used to prepare the illogical-impulse virtual environment.

%prep
%autosetup -n uv-%{version}
cargo vendor --locked vendor > cargo-sources.toml
# Prevent brp-mangle-shebangs from treating Rust attributes as script headers.
find vendor -type f -name '*.rs' -perm /111 -exec chmod a-x {} +
%cargo_prep -N
cat cargo-sources.toml >> .cargo/config.toml

%build
%cargo_build -- --locked -p uv --bin uv --bin uvx
%{__cargo} tree --locked -p %{name} --edges normal,build --prefix none \
    --format '{p} {l}' | sort -u > LICENSE.dependencies

%install
install -Dpm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
install -Dpm755 target/release/uvx %{buildroot}%{_bindir}/uvx

%files
%license LICENSE-APACHE LICENSE-MIT LICENSE.dependencies
%doc README.md
%{_bindir}/%{name}
%{_bindir}/uvx
