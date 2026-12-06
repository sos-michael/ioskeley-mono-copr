import json
import os
from pathlib import Path
import re
import subprocess
import sys

from copr.v3 import Client

SPEC = Path('ioskeley-mono-term-fonts.spec')
OWNER, PROJECT = 'grantson', 'ioskeley-mono'


def update_spec():
    release = json.loads(subprocess.check_output([
        'gh', 'api', 'repos/ahatem/IoskeleyMono/releases/latest',
    ]))
    tag = release['tag_name']
    if not re.fullmatch(r'v[0-9]+(?:\.[0-9]+){1,3}', tag):
        raise ValueError(f'Unexpected upstream release tag {tag!r}')
    asset = next(a for a in release['assets'] if a['name'] == 'IoskeleyMono-Term.zip')
    digest = asset['digest'].removeprefix('sha256:')
    if not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('Upstream did not provide a SHA-256 archive digest')

    spec = SPEC.read_text()
    old_version = re.search(r'^Version:\s+(\S+)$', spec, re.M)[1]
    serial = int(re.search(r'^Release:\s+(\d+)%', spec, re.M)[1])
    old_digest = re.search(r'^%global archive_sha256 (\w+)$', spec, re.M)[1]
    version = tag[1:]
    changed = (old_version, old_digest) != (version, digest)
    if changed:
        serial = serial + 1 if version == old_version else 1
        spec = re.sub(r'^(Version:[ \t]+)\S+', lambda m: m[1] + version, spec, flags=re.M)
        spec = re.sub(r'^(Release:[ \t]+)\d+', lambda m: m[1] + str(serial), spec, flags=re.M)
        SPEC.write_text(spec.replace(old_digest, digest))
        subprocess.run(['git', 'add', '--', str(SPEC)], check=True)
    # Public GitHub repositories need activity to keep scheduled checks enabled.
    if changed or os.environ['GITHUB_EVENT_NAME'] == 'schedule':
        message = f'Package {tag}-{serial}' if changed else f'Monthly release check: {tag}'
        subprocess.run(['git', 'commit', '--allow-empty', '-m', message], check=True)
        subprocess.run(['git', 'push', 'origin', 'HEAD:main'], check=True)
    return f'{version}-{serial}'


def main():
    version = update_spec()
    client = Client.create_from_config_file()
    cli = str(Path(sys.executable).with_name('copr-cli'))
    latest = next(iter(client.build_proxy.get_list(OWNER, PROJECT, pagination={'limit': 1})), None)
    if latest and latest.state not in {'succeeded', 'failed', 'canceled', 'skipped'}:
        subprocess.run([cli, 'watch-build', str(latest.id)], check=False)
        latest = client.build_proxy.get(latest.id)
    targets = set(client.project_proxy.get(OWNER, PROJECT).chroot_repos)
    if (latest and latest.state == 'succeeded' and latest.source_package['version'] == version
            and targets.issubset(latest.chroots)):
        print(f'{version} is already built for all configured targets.')
        return
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    url = f'https://raw.githubusercontent.com/{os.environ["GITHUB_REPOSITORY"]}/{commit}/{SPEC}'
    subprocess.run([cli, 'build', f'{OWNER}/{PROJECT}', url], check=True)


if __name__ == '__main__':
    main()
