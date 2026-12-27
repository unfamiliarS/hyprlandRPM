Name:           songrec
Version:        0.6.9
Release:        1%{?dist}
Summary:        Audio recognition client for Linux
License:        GPL-3.0-or-later
URL:            https://github.com/marin-m/SongRec
Source0:        %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  cargo-rpm-macros >= 28.5
BuildRequires:  cargo >= 1.92.0
BuildRequires:  rust >= 1.92.0
BuildRequires:  gcc
BuildRequires:  clang-devel
BuildRequires:  gettext
BuildRequires:  git
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(gdk-pixbuf-2.0)
BuildRequires:  pkgconfig(gio-2.0) >= 2.74
BuildRequires:  pkgconfig(glib-2.0) >= 2.66
BuildRequires:  pkgconfig(gtk4) >= 4.14
BuildRequires:  pkgconfig(libadwaita-1) >= 1.5
BuildRequires:  pkgconfig(libpipewire-0.3)
BuildRequires:  pkgconfig(libpulse)
BuildRequires:  pkgconfig(libsoup-3.0) >= 3.4
Requires:       ffmpeg

%description
SongRec identifies music from audio files and microphone input. It supplies the song recognition action in illogical-impulse.

%prep
%autosetup -n SongRec-%{version}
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
cp -a packaging/rootfs/usr/share %{buildroot}%{_prefix}/
for catalog in translations/locale/*/LC_MESSAGES/songrec.mo; do
    install -Dpm644 "$catalog" "%{buildroot}%{_datadir}/${catalog#translations/}"
done
%find_lang %{name}

%files -f %{name}.lang
%license LICENSE LICENSE.dependencies
%doc README.md
%{_bindir}/%{name}
%{_datadir}/applications/re.fossplant.songrec.desktop
%{_datadir}/icons/hicolor/*/*/re.fossplant.songrec*
%{_datadir}/icons/hicolor/*/re.fossplant.songrec.png
%{_metainfodir}/re.fossplant.songrec.metainfo.xml
%{_mandir}/man1/songrec*.1*
