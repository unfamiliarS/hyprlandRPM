%global fonts_commit d50d12f162efc7bde4ce60f64b03949c56c9f317
%global icons_commit 10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7
%global fonts_url https://raw.githubusercontent.com/google/fonts/%{fonts_commit}/ofl
%global icons_url https://raw.githubusercontent.com/google/material-design-icons/%{icons_commit}

Name:           end4-fonts
Version:        2026.05.11
Release:        1%{?dist}
Summary:        Fonts for illogical-impulse
License:        Apache-2.0 AND OFL-1.1
URL:            https://github.com/end-4/dots-hyprland
Source0:        %{icons_url}/variablefont/MaterialSymbolsRounded%5BFILL,GRAD,opsz,wght%5D.ttf#/MaterialSymbolsRounded.ttf
Source1:        %{icons_url}/LICENSE#/MaterialSymbolsRounded.txt
Source2:        %{fonts_url}/readexpro/ReadexPro%5BHEXP,wght%5D.ttf#/ReadexPro.ttf
Source3:        %{fonts_url}/readexpro/OFL.txt#/ReadexPro.txt
Source4:        %{fonts_url}/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf#/SpaceGrotesk.ttf
Source5:        %{fonts_url}/spacegrotesk/OFL.txt#/SpaceGrotesk.txt
Source6:        %{fonts_url}/rubik/Rubik%5Bwght%5D.ttf#/Rubik.ttf
Source7:        %{fonts_url}/rubik/OFL.txt#/Rubik.txt
Source8:        %{fonts_url}/rubik/Rubik-Italic%5Bwght%5D.ttf#/Rubik-Italic.ttf

BuildArch:      noarch
Requires:       fontconfig
Requires:       jetbrainsmono-nerd-fonts
Requires:       material-icons-fonts
Requires:       twitter-twemoji-fonts

%description
Material Symbols Rounded, Material Icons, Readex Pro, Space Grotesk and Rubik
for the illogical-impulse panel, widgets and launcher.

%prep
%setup -q -c -T
cp -p %{SOURCE1} %{SOURCE3} %{SOURCE5} %{SOURCE7} .

%build

%install
install -Dpm644 -t %{buildroot}%{_datadir}/fonts/%{name} \
    %{SOURCE0} %{SOURCE2} %{SOURCE4} %{SOURCE6} %{SOURCE8}

%files
%license *.txt
%{_datadir}/fonts/%{name}/
