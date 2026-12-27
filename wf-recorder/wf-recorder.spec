Name:           wf-recorder
Version:        0.6.0
Release:        1%{?dist}
Summary:        Screen recorder for Wayland compositors
License:        MIT
URL:            https://github.com/ammen99/wf-recorder
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  gcc-c++
BuildRequires:  meson >= 0.54.0
BuildRequires:  ninja-build
BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(libavcodec)
BuildRequires:  pkgconfig(libavdevice)
BuildRequires:  pkgconfig(libavfilter)
BuildRequires:  pkgconfig(libavformat)
BuildRequires:  pkgconfig(libavutil)
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(libpipewire-0.3) >= 1.0.5
BuildRequires:  pkgconfig(libpulse-simple)
BuildRequires:  pkgconfig(libswresample)
BuildRequires:  pkgconfig(wayland-client) >= 1.20
BuildRequires:  pkgconfig(wayland-protocols) >= 1.14
BuildRequires:  pkgconfig(wayland-scanner)

%description
Records Wayland screens and selected regions with FFmpeg. Supports audio
capture through PipeWire and PulseAudio.

%prep
%autosetup

%build
%meson -Dpipewire=enabled -Dpulse=enabled
%meson_build

%install
%meson_install
# The upstream path contains a duplicate fish directory.
install -Dpm644 completions/wf-recorder.fish \
    %{buildroot}%{_datadir}/fish/vendor_completions.d/wf-recorder.fish
rm %{buildroot}%{_datadir}/fish/fish/vendor_completions.d/wf-recorder.fish

%files
%license LICENSE
%doc README.md
%{_bindir}/wf-recorder
%{_mandir}/man1/wf-recorder.1*
%{_datadir}/fish/vendor_completions.d/wf-recorder.fish
