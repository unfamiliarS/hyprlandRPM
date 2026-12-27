%global commit0 6acc0738f298f5efe40a99db2c12449112d65633
%global shortcommit0 %(c=%{commit0}; echo ${c:0:7})
%global bumpver 1346
%global hyprland_version 0.54.3
%global hyprland_evr %{hyprland_version}-1%{?dist}

%global __provides_exclude_from ^(%{_libdir}/hyprland/.*\\.so)$

# Hyprland 0.54 includes scrolling and replaces the hook API used by hyprtrails.
%global plugins %{shrink:
                borders-plus-plus
                csgo-vulkan-fix
                hyprbars
                hyprexpo
                hyprfocus
                hyprwinwrap
                xtra-dispatchers
}

%if !%{defined build_for}
%global build_for release
%endif

%define pluginsmeta %{lua:
if rpm.expand("%build_for") == "git" then
    rpm.define("pluginssuffix -git")
    rpm.define(rpm.expand("pluginsmetaname hyprland-plugins%pluginssuffix"))
    rpm.define(rpm.expand("hyprlandpkg hyprland%pluginssuffix"))
else
    rpm.define("pluginsmetaname hyprland-plugins")
    rpm.define("hyprlandpkg hyprland")
end
}

%pluginsmeta

Name:           %{pluginsmetaname}
Version:        0.1^%{bumpver}.git%{shortcommit0}
Release:        1%{?dist}
Summary:        Official plugins for Hyprland

License:        BSD-3-Clause
URL:            https://github.com/hyprwm/hyprland-plugins
Source:         %{url}/archive/%{commit0}.tar.gz#/%{name}-%{commit0}.tar.gz

%if 0%{?redos} == 8
BuildRequires:  gcc-toolset-15
BuildRequires:  gcc-toolset-15-gcc-c++
%else
BuildRequires:  gcc-c++
%endif
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  pkgconfig
BuildRequires:  %{hyprlandpkg}-devel = %{hyprland_evr}
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(xkbcommon)

Requires:       %{hyprlandpkg} = %{hyprland_evr}

# print Recommends: for each plugin
%{lua:for w in rpm.expand('%plugins'):gmatch("%S+") do print("Recommends: hyprland-plugin-"..w..(rpm.expand("%build_for") == "git" and "-git" or "")..'\n') end}

%description
%{summary}.

%define _package() \%package -n hyprland-plugin-%1%{?pluginssuffix:%{pluginssuffix}}\
Summary:       %1 plugin for %{hyprlandpkg}\
Requires:      %{hyprlandpkg} = %{hyprland_evr}\
\%description  -n hyprland-plugin-%1%{?pluginssuffix:%{pluginssuffix}}\
\%1 plugin for %{hyprlandpkg}.\
\%files -n     hyprland-plugin-%1%{?pluginssuffix:%{pluginssuffix}}\
\%%license LICENSE\
\%dir %{_libdir}/hyprland\
\%{_libdir}/hyprland/lib%1.so\

# expand %%_package for each plugin
%{lua:for w in rpm.expand('%plugins'):gmatch("%S+") do print(rpm.expand("%_package "..w)..'\n\n') end}


%prep
%autosetup -n hyprland-plugins-%{commit0} -p1


%build
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
for plugin in %{plugins}
do
pushd $plugin
%meson --libdir=%{_libdir}/hyprland
%meson_build
popd
done


%install
%if 0%{?redos} == 8
source /usr/lib/gcc-toolset/15-env.source
%endif
for plugin in %{plugins}
do
pushd $plugin
%meson_install
popd
done


%files
%license LICENSE
%doc README.md


%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - 0.1^%{bumpver}.git%{shortcommit0}-1
- Build for hyprland 0.54.x
