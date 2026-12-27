%global commit 7511545ee20664e3b8b8d3322c0ffe7567c56f7a
%global shortcommit %(echo %{commit} | cut -c1-7)
%global qt_version 6.9.3

Name:           quickshell
Version:        0.2.1
Release:        1.git%{shortcommit}%{?dist}
Summary:        Qt Quick shell for Wayland and Hyprland
License:        LGPL-3.0-only
URL:            https://github.com/quickshell-mirror/quickshell
Source0:        %{url}/archive/%{commit}.tar.gz#/%{name}-%{commit}.tar.gz

BuildRequires:  cmake >= 3.25
BuildRequires:  ninja-build
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
BuildRequires:  cmake(CLI11)
BuildRequires:  cmake(VulkanHeaders)
BuildRequires:  cpptrace-devel = 1.0.4
BuildRequires:  qt6-qtbase-devel = %{qt_version}
BuildRequires:  qt6-qtbase-private-devel = %{qt_version}
BuildRequires:  qt6-qtdeclarative-devel = %{qt_version}
BuildRequires:  qt6-qtshadertools-devel = %{qt_version}
BuildRequires:  qt6-qtwayland-devel = %{qt_version}
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(gl)
BuildRequires:  pkgconfig(glib-2.0) >= 2.36
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(jemalloc)
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(libpipewire-0.3)
BuildRequires:  pkgconfig(polkit-agent-1)
BuildRequires:  pkgconfig(polkit-gobject-1)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-protocols) >= 1.41
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  pkgconfig(xcb)
BuildRequires:  pam-devel

# The shell uses the private Qt Quick and Wayland APIs.
Requires:       qt6-qtbase = %{qt_version}
Requires:       qt6-qtdeclarative = %{qt_version}
Requires:       qt6-qtwayland = %{qt_version}
Requires:       qt6-qt5compat
Requires:       qt6-qtimageformats
Requires:       qt6-qtmultimedia
Requires:       qt6-qtpositioning
Requires:       qt6-qtquicktimeline
Requires:       qt6-qtsensors
Requires:       qt6-qtsvg
Requires:       qt6-qttools
Requires:       qt6-qttranslations
Requires:       qt6-qtvirtualkeyboard
Requires:       kf6-kirigami
Requires:       kf6-syntax-highlighting
Requires:       kdialog

%description
Quickshell provides QML modules for desktop widgets, panels and Wayland
session controls. This snapshot is pinned by end-4/dots-hyprland 2026.05.11.

%prep
%autosetup -n %{name}-%{commit}

%build
source /usr/lib/gcc-toolset/15-env.source
%cmake -GNinja \
    -DBUILD_SHARED_LIBS=OFF \
    -DGIT_REVISION=%{commit} \
    -DDISTRIBUTOR="RED OS" \
    -DDISTRIBUTOR_DEBUGINFO_AVAILABLE=ON \
    -DINSTALL_QMLDIR=%{_libdir}/qt6/qml \
    -DVENDOR_CPPTRACE=OFF
%cmake_build

%install
source /usr/lib/gcc-toolset/15-env.source
%cmake_install

%files
%license LICENSE LICENSE-GPL
%doc README.md
%{_bindir}/quickshell
%{_bindir}/qs
%{_libdir}/qt6/qml/Quickshell/
%{_datadir}/applications/org.quickshell.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.quickshell.svg
