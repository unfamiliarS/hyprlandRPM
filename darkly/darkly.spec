Name:           darkly
Version:        0.6.3
Release:        1%{?dist}
Summary:        Darkly widget style for Qt 6
License:        GPL-2.0-or-later
URL:            https://github.com/Bali10050/Darkly
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/Darkly-%{version}.tar.gz

BuildRequires:  cmake >= 3.16
BuildRequires:  extra-cmake-modules >= 6.10.0
BuildRequires:  gcc-c++
BuildRequires:  gettext
BuildRequires:  ninja-build
BuildRequires:  qt6-qtbase-devel >= 6.7.0
BuildRequires:  qt6-qtdeclarative-devel >= 6.7.0
BuildRequires:  qt6-qttools-devel >= 6.7.0
BuildRequires:  cmake(KF6ColorScheme) >= 6.10.0
BuildRequires:  cmake(KF6Config) >= 6.10.0
BuildRequires:  cmake(KF6ConfigWidgets) >= 6.10.0
BuildRequires:  cmake(KF6CoreAddons) >= 6.10.0
BuildRequires:  cmake(KF6FrameworkIntegration) >= 6.10.0
BuildRequires:  cmake(KF6GuiAddons) >= 6.10.0
BuildRequires:  cmake(KF6I18n) >= 6.10.0
BuildRequires:  cmake(KF6IconThemes) >= 6.10.0
BuildRequires:  cmake(KF6KCMUtils) >= 6.10.0
BuildRequires:  cmake(KF6KirigamiPlatform) >= 6.10.0
BuildRequires:  cmake(KF6WindowSystem) >= 6.10.0

%description
Qt 6 widget style, color scheme and settings application. The Hyprland
configuration uses the style without the KWin decoration and effects.

%prep
%autosetup -n Darkly-%{version}

%build
%cmake -GNinja \
    -DBUILD_QT5=OFF -DBUILD_QT6=ON \
    -DWITH_DECORATIONS=OFF \
    -DKDE_INSTALL_LIBDIR=%{_lib} \
    -DKDE_INSTALL_QTPLUGINDIR=%{_libdir}/qt6/plugins
%cmake_build

%install
%cmake_install
%find_lang darkly_style_config
%find_lang darkly_kwin_deco
cat darkly_kwin_deco.lang >> darkly_style_config.lang

%files -f darkly_style_config.lang
%license COPYING
%doc README.md
%{_bindir}/darkly-settings6
%{_libdir}/cmake/Darkly/
%{_libdir}/qt6/plugins/styles/darkly6.so
%{_libdir}/qt6/plugins/kstyle_config/darklystyleconfig.so
%{_datadir}/applications/darklystyleconfig.desktop
%{_datadir}/color-schemes/Darkly.colors
%{_datadir}/icons/hicolor/scalable/apps/darkly-settings.svgz
%{_datadir}/kstyle/themes/darkly.themerc
%{_datadir}/plasma/desktoptheme/darkly/
