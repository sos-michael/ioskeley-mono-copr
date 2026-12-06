%global archive_sha256 d33cc93ff6fbab0d65abb07073caacc739fb3469ab5e62eff45c60ec15479899

Name:           ioskeley-mono-term-fonts
Version:        2.2.0
Release:        1%{?dist}
Summary:        Ioskeley Mono terminal fonts with programming ligatures
License:        OFL-1.1
URL:            https://github.com/ahatem/IoskeleyMono
Source0:        %{url}/releases/download/v%{version}/IoskeleyMono-Term.zip
Source1:        https://raw.githubusercontent.com/ahatem/IoskeleyMono/v%{version}/LICENSE
BuildArch:      noarch
BuildRequires:  unzip
BuildRequires:  fontconfig

%description
The normal-width, hinted Ioskeley Mono Term family, with programming
ligatures and arrows and box-drawing characters fitted to terminal cells.

%prep
%setup -q -c -T
echo '%{archive_sha256}  %{SOURCE0}' | sha256sum --check
unzip -q %{SOURCE0} 'Normal/Hinted/*.ttf'
cp -p %{SOURCE1} LICENSE

%install
install -d %{buildroot}%{_datadir}/fonts/%{name}
install -pm 0644 Normal/Hinted/*.ttf %{buildroot}%{_datadir}/fonts/%{name}/

%check
for style in Regular Italic Bold BoldItalic; do
    test "$(fc-scan --format '%%{family[0]}' Normal/Hinted/IoskeleyMonoTerm-$style.ttf)" = 'Ioskeley Mono Term'
done

%files
%license LICENSE
%{_datadir}/fonts/%{name}/
