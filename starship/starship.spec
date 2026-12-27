Name:           starship
Version:        1.28.1
Release:        1%{?dist}
Summary:        Cross-shell prompt
License:        ISC
URL:            https://github.com/starship/starship
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/starship-%{version}.tar.gz

Patch0:         adler32furious-no-vnni.patch

BuildRequires:  rust >= 1.95
BuildRequires:  cargo >= 1.95
BuildRequires:  patch
BuildRequires:  python3
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  pkgconfig(openssl)

%description
Starship is a customizable prompt for interactive shells.

%prep
%autosetup -N -n starship-%{version}
cargo vendor --locked vendor > cargo-sources.toml
# Both AVX-VNNI and AVX-512 VNNI use the incompatible LLVM intrinsic.
%ifarch x86_64 i686
patch -d vendor/adler32furious -p1 --fuzz=0 < %{PATCH0}
python3 - <<'PY'
import hashlib
import json
from pathlib import Path

directory = Path("vendor/adler32furious")
checksum = directory / ".cargo-checksum.json"
data = json.loads(checksum.read_text())
data["files"]["src/x86.rs"] = hashlib.sha256((directory / "src/x86.rs").read_bytes()).hexdigest()
checksum.write_text(json.dumps(data))
PY
%endif
mkdir -p .cargo
cat cargo-sources.toml >> .cargo/config.toml
find vendor -type f -name '*.rs' -perm /111 -exec chmod a-x {} +

%build
cargo build --release --locked --offline --bin starship

%install
install -Dpm755 target/release/starship %{buildroot}%{_bindir}/starship

%files
%license LICENSE
%doc README.md
%{_bindir}/starship

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 1.28.1-1
- Build for red80
