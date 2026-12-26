%global libxkbcommon_version 1.11.0
%global xkb_stage libxkbcommon-xkbcommon-%{libxkbcommon_version}/stage
%global use_gcc_toolset (0%{?redos} == 8)

Name:           hyprland
Version:        0.54.3
Release:        1%{?dist}
Summary:        Dynamic tiling Wayland compositor that doesn't sacrifice on its looks

# hyprland: BSD-3-Clause
# subprojects/hyprland-protocols: BSD-3-Clause
# subproject/udis86: BSD-2-Clause
# protocols/ext-workspace-unstable-v1.xml: HPND-sell-variant
# protocols/wlr-foreign-toplevel-management-unstable-v1.xml: HPND-sell-variant
# protocols/wlr-layer-shell-unstable-v1.xml: HPND-sell-variant
# protocols/idle.xml: LGPL-2.1-or-later
# Glaze is used by hyprpm.
License:        BSD-3-Clause AND BSD-2-Clause AND HPND-sell-variant AND LGPL-2.1-or-later AND MIT
URL:            https://github.com/hyprwm/Hyprland
Source0:        %{url}/releases/download/v%{version}/source-v%{version}.tar.gz
Source1:        macros.hyprland
%if 0%{?redos} <= 8
Source2:        https://github.com/xkbcommon/libxkbcommon/archive/refs/tags/xkbcommon-%{libxkbcommon_version}.tar.gz#/libxkbcommon-%{libxkbcommon_version}.tar.gz
%endif

BuildRequires:  cmake
BuildRequires:  cmake(hyprwayland-scanner) >= 0.3.10
BuildRequires:  glaze-devel >= 7.0.0
# hyprctl uses IClientSocket::roundtrip(), available in hyprwire 0.3.0.
BuildRequires:  pkgconfig(hyprwire) >= 0.3.0
BuildRequires:  pkgconfig(hyprwire-scanner) >= 0.3.0
BuildRequires:  pkgconfig(tomlplusplus)
%if !%{use_gcc_toolset}
BuildRequires:  gcc-c++ >= 15
%endif
BuildRequires:  ninja-build
BuildRequires:  python3
BuildRequires:  pkgconfig

%{lua:
hyprdeps = {
    "pkgconfig(aquamarine) >= 0.9.3",
    "pkgconfig(cairo)",
    "pkgconfig(egl)",
    "pkgconfig(gbm)",
    "pkgconfig(gio-2.0)",
    "pkgconfig(gl)",
    "pkgconfig(glesv2)",
    "pkgconfig(hyprcursor) >= 0.1.7",
    "pkgconfig(hyprgraphics) >= 0.1.6",
    "pkgconfig(hyprlang) >= 0.6.7",
    "pkgconfig(hyprutils) >= 0.11.0",
    "pkgconfig(libdrm)",
    "pkgconfig(libinput) >= 1.28",
    "pkgconfig(muparser)",
    "pkgconfig(pango)",
    "pkgconfig(pangocairo)",
    "pkgconfig(pixman-1)",
    "pkgconfig(re2)",
    "pkgconfig(uuid)",
    "pkgconfig(wayland-client)",
    "pkgconfig(wayland-protocols) >= 1.45",
    "pkgconfig(wayland-scanner)",
    "pkgconfig(wayland-server) >= 1.22.91",
    "pkgconfig(xcb-composite)",
    "pkgconfig(xcb-errors)",
    "pkgconfig(xcb-icccm)",
    "pkgconfig(xcb-render)",
    "pkgconfig(xcb-res)",
    "pkgconfig(xcb-xfixes)",
    "pkgconfig(xcb)",
    "pkgconfig(xcursor)",
}
}

%define printbdeps(r) %{lua:
for _, dep in ipairs(hyprdeps) do
    print((rpm.expand("%{-r}") ~= "" and "Requires: " or "BuildRequires: ")..dep.."\\n")
end
}

%printbdeps

%if 0%{?redos} > 8
BuildRequires:  pkgconfig(xkbcommon) >= %{libxkbcommon_version}
%endif

%if %{use_gcc_toolset}
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%endif

%if 0%{?redos} <= 8
BuildRequires:  meson >= 0.58.0
BuildRequires:  bison >= 3.6
BuildRequires:  xorg-x11-proto-devel
BuildRequires:  xkeyboard-config-devel

Provides:       bundled(libxkbcommon) = %{libxkbcommon_version}
%endif
Provides:       bundled(udis86) = 1.7.2
Provides:       bundled(hyprland-protocols) = 0.6.4

Requires:       xorg-x11-server-Xwayland%{?_isa}
Requires:       aquamarine%{?_isa} >= 0.9.3
Requires:       hyprcursor%{?_isa} >= 0.1.7
Requires:       hyprgraphics%{?_isa} >= 0.1.6
Requires:       hyprlang%{?_isa} >= 0.6.7
Requires:       hyprutils%{?_isa} >= 0.11.0

# Used in the default configuration
Recommends:     kitty
Recommends:     wofi
Recommends:     playerctl
Recommends:     brightnessctl
Recommends:     hyprland-qtutils
# Lack of graphical drivers may hurt the common use case
Recommends:     mesa-dri-drivers
# Logind needs polkit to create a graphical session
Recommends:     polkit
# https://wiki.hyprland.org/Useful-Utilities/Systemd-start
Recommends:     %{name}-uwsm

Recommends:     (qt5-qtwayland if qt5-qtbase-gui)
Recommends:     (qt6-qtwayland if qt6-qtbase-gui)

%description
Hyprland is a dynamic tiling Wayland compositor that doesn't sacrifice
on its looks. It supports multiple layouts, fancy effects, has a
very flexible IPC model allowing for a lot of customization, a powerful
plugin system and more.


%package        uwsm
Summary:        Files for a uwsm-managed session
Requires:       uwsm

%description    uwsm
Files for a uwsm-managed session.


%package        devel
Summary:        Header and protocol files for %{name}
License:        BSD-3-Clause
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       cpio
Obsoletes:      hyprland-nvidia-devel < 1:0.32.3-2
Provides:       hyprland-nvidia-devel = %{version}-%{release}
Obsoletes:      hyprland-legacyrenderer-devel < 0.49.0
%printbdeps -r
Requires:       git-core
%if 0%{?redos} > 8
Requires:       pkgconfig(xkbcommon) >= %{libxkbcommon_version}
%endif

%description    devel
%{summary}.


%prep
%autosetup -n hyprland-source
test "$(cat VERSION)" = "%{version}"
cp -p subprojects/udis86/LICENSE LICENSE-udis86
cp -p subprojects/hyprland-protocols/LICENSE LICENSE-hyprland-protocols
%if 0%{?redos} <= 8
tar -xf %{SOURCE2}
%endif


%build
%if %{use_gcc_toolset}
source /usr/lib/gcc-toolset/15-env.source
%endif

%if 0%{?redos} <= 8
pushd libxkbcommon-xkbcommon-%{libxkbcommon_version}
%meson -Ddefault_library=static -Db_staticpic=true -Denable-tools=false -Denable-x11=false \
    -Denable-xkbregistry=false -Denable-wayland=false -Denable-bash-completion=false
%meson_build
DESTDIR="$PWD/stage" meson install -C %{_vpath_builddir} --no-rebuild
xkb_stage="$PWD/stage"
popd
export PKG_CONFIG_PATH="$xkb_stage%{_libdir}/pkgconfig"
export CXXFLAGS="$CXXFLAGS -I$xkb_stage%{_includedir}"
export LDFLAGS="$LDFLAGS -L$xkb_stage%{_libdir}"
%endif

%cmake -GNinja \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=OFF \
    -DCMAKE_REQUIRE_FIND_PACKAGE_glaze=ON \
    -DFETCHCONTENT_FULLY_DISCONNECTED=ON
%cmake_build


%install

%if %{use_gcc_toolset}
source /usr/lib/gcc-toolset/15-env.source
%endif

%cmake_install
%if 0%{?redos} <= 8
# Keep the plugin SDK's xkbcommon headers and archive separate from the system copy.
install -Dm644 %{xkb_stage}%{_includedir}/xkbcommon/*.h -t %{buildroot}%{_includedir}/hyprland/xkbcommon
install -Dm644 %{xkb_stage}%{_libdir}/libxkbcommon.a -t %{buildroot}%{_libdir}/hyprland
sed -i 's/xkbcommon >= [^,]*, //; s|^Cflags:|Cflags: -I%{_includedir}/hyprland|' \
    %{buildroot}%{_datadir}/pkgconfig/hyprland.pc
echo 'Libs: -L%{_libdir}/hyprland -lxkbcommon' >> %{buildroot}%{_datadir}/pkgconfig/hyprland.pc
%endif
install -Dm644 %{SOURCE1} %{buildroot}%{_rpmconfigdir}/macros.d/macros.hyprland
sed -i 's|@@HYPRLAND_VERSION@@|%{version}|g' %{buildroot}%{_rpmconfigdir}/macros.d/macros.hyprland


%files
%license LICENSE LICENSE-udis86 LICENSE-hyprland-protocols
%if 0%{?redos} <= 8
%license libxkbcommon-xkbcommon-%{libxkbcommon_version}/LICENSE
%endif
%{_bindir}/[Hh]yprland
%{_bindir}/start-hyprland
%{_bindir}/hyprctl
%{_bindir}/hyprpm
%{_datadir}/hypr/
%{_datadir}/wayland-sessions/hyprland.desktop
%{_datadir}/xdg-desktop-portal/hyprland-portals.conf
%{_mandir}/man1/hyprctl.1*
%{_mandir}/man1/Hyprland.1*
%{bash_completions_dir}/hypr*
%{fish_completions_dir}/hypr*.fish
%{zsh_completions_dir}/_hypr*

%files uwsm
%{_datadir}/wayland-sessions/hyprland-uwsm.desktop

%files devel
%if 0%{?redos} <= 8
%{_libdir}/hyprland/libxkbcommon.a
%endif
%{_datadir}/pkgconfig/hyprland.pc
%{_includedir}/hyprland/
%{_rpmconfigdir}/macros.d/macros.hyprland


%changelog
* Fri Dec 25 2026 Hyprland RPM <packager@localhost> - 0.54.3-1
- Package the upstream 0.54.3 release.
