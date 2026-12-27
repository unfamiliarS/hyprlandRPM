Name:           cpptrace
Version:        1.0.4
Release:        1%{?dist}
Summary:        C++ stack traces for Quickshell crash reports
License:        MIT
URL:            https://github.com/jeremy-rifkin/cpptrace
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz

BuildRequires:  cmake >= 3.15
BuildRequires:  gcc-c++
BuildRequires:  ninja-build
BuildRequires:  pkgconfig(libunwind)
BuildRequires:  binutils
Requires:       binutils

%description
C++ library for collecting and symbolizing stack traces.

%package devel
Summary:        Development files for cpptrace
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers and CMake targets for applications using cpptrace.

%prep
%autosetup

%build
# Quickshell checks can_signal_safe_unwind() at configure time.
%cmake -GNinja \
    -DCPPTRACE_BUILD_SHARED=ON \
    -DCPPTRACE_BUILD_TESTING=OFF \
    -DCPPTRACE_DISABLE_CXX_20_MODULES=ON \
    -DCPPTRACE_UNWIND_WITH_LIBUNWIND=ON \
    -DCPPTRACE_GET_SYMBOLS_WITH_ADDR2LINE=ON \
    -DCPPTRACE_ADDR2LINE_PATH=%{_bindir}/addr2line
%cmake_build

%install
%cmake_install

%files
%license LICENSE
%doc README.md
%{_libdir}/libcpptrace.so.1*

%files devel
%{_includedir}/cpptrace/
%{_includedir}/ctrace/
%{_libdir}/cmake/cpptrace/
%{_libdir}/libcpptrace.so
