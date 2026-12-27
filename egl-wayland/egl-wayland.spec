Name:           egl-wayland
Version:        1.1.22
Release:        1%{?dist}
Summary:        NVIDIA EGL external platform for Wayland

License:        MIT
URL:            https://github.com/NVIDIA/egl-wayland
Source:         %{url}/archive/refs/tags/%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  meson >= 0.50
BuildRequires:  ninja-build
BuildRequires:  pkgconfig
BuildRequires:  pkgconfig(egl) >= 1.5
BuildRequires:  pkgconfig(eglexternalplatform) >= 1.1
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-egl-backend) >= 3
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(wayland-server)
# linux-drm-syncobj-v1.xml is required for explicit synchronization.
BuildRequires:  pkgconfig(wayland-protocols) >= 1.34

Requires:       libglvnd-egl%{?_isa}

%description
Wayland EGL platform library for the NVIDIA graphics driver.

%package        devel
Summary:        Development files for %{name}
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       pkgconfig(eglexternalplatform) >= 1.1

%description    devel
Wayland EGLStream protocol files and pkg-config metadata.

%prep
%autosetup -p1

%build
%meson
%meson_build

%install
%meson_install
# RED OS 8 ships the GBM library with the NVIDIA driver and its platform
# descriptor with egl-wayland. Preserve that descriptor on upgrade.
cat > %{buildroot}%{_datadir}/egl/egl_external_platform.d/15_nvidia_gbm.json <<'EOF'
{
    "file_format_version": "1.0.0",
    "ICD": {
        "library_path": "libnvidia-egl-gbm.so.1"
    }
}
EOF

%files
%license COPYING
%doc README.md
%{_libdir}/libnvidia-egl-wayland.so.1
%{_libdir}/libnvidia-egl-wayland.so.%{version}
%{_datadir}/egl/egl_external_platform.d/10_nvidia_wayland.json
%{_datadir}/egl/egl_external_platform.d/15_nvidia_gbm.json

%files devel
%{_libdir}/libnvidia-egl-wayland.so
%{_libdir}/pkgconfig/wayland-eglstream.pc
%{_datadir}/pkgconfig/wayland-eglstream-protocols.pc
%{_datadir}/wayland-eglstream/

%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 1.1.22-1
- Build for hyprland 0.54.x
