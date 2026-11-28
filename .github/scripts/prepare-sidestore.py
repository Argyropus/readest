"""Modify only the CI checkout for a Personal Team/SideStore device build.

Run from apps/readest-app after ios init and restoring tracked customizations.
The official Xcode project and entitlements in Git remain unchanged.
"""

import plistlib
from pathlib import Path

import yaml


apple = Path('src-tauri/gen/apple')
project_path = apple / 'project.yml'
project = yaml.safe_load(project_path.read_text(encoding='utf-8'))
targets = project['targets']
app = targets['Readest_iOS']

# Both extensions depend on the official App Group and consume extra App IDs.
for name in ('ShareExtension', 'ReadestWidget'):
    del targets[name]
app['dependencies'] = [dep for dep in app['dependencies'] if 'target' not in dep]
for source in app['sources']:
    if source['path'] == 'Readest_iOS':
        source['excludes'] = ['CarPlayBootstrap.m', 'CarPlaySceneDelegate.swift']

for settings in (project['settingGroups']['app']['base'], app['settings']['base']):
    settings['DEVELOPMENT_TEAM'] = ''
    settings['CODE_SIGNING_ALLOWED'] = False
    settings['CODE_SIGNING_REQUIRED'] = False
    settings['CODE_SIGN_IDENTITY'] = ''

project_path.write_text(yaml.safe_dump(project, sort_keys=False), encoding='utf-8')
entitlements = apple / 'Readest_iOS/Readest_iOS.entitlements'
with entitlements.open('wb') as stream:
    # Sign in with Apple, associated domains, App Groups, CarPlay and iCloud
    # belong to the official team and cannot be reused by a personal fork.
    plistlib.dump({}, stream)

# Tauri merges the source Info plist into the generated one at build time.
for path in (Path('src-tauri/Info-ios.plist'), apple / 'Readest_iOS/Info.plist'):
    with path.open('rb') as stream:
        info = plistlib.load(stream)
    info.pop('NSUbiquitousContainers', None)
    scenes = info.get('UIApplicationSceneManifest', {}).get('UISceneConfigurations', {})
    scenes.pop('CPTemplateApplicationSceneSessionRoleApplication', None)
    with path.open('wb') as stream:
        plistlib.dump(info, stream)

print('SideStore: main app only; no official-team entitlements, iCloud or CarPlay scenes.')
