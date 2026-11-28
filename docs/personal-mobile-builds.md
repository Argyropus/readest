# Personal Android and SideStore builds

`Personal mobile builds` (`.github/workflows/personal-mobile.yml`) runs on every
push to `feat/dynamic-self-host-app`. The Android and iOS jobs run independently;
existing upstream workflows are preserved. No release signing secrets are used.

## Run and download

1. If Actions is disabled on the fork, open **Actions** and enable workflows.
2. Push a commit to `feat/dynamic-self-host-app` to build automatically.
3. Open the run in **Actions → Personal mobile builds**. Download the Android or
   iOS ZIP under **Artifacts**, then extract the APK or IPA. Artifacts expire after
   14 days and include the source commit, run URL and SHA-256 checksum.
4. `workflow_dispatch` also permits manual runs with this branch selected. GitHub
   only exposes the normal **Run workflow** button once this workflow exists on
   the default branch; until then, push a commit (an empty commit is sufficient).

## Android

`Readest-android-arm64-debug.apk` is for ARM64 devices running Android 8 or later.
It is a debug build signed by Gradle's automatically generated debug key, so it
can be installed directly without a release keystore. It is larger and enables
debugging; it is intended for personal testing, not Play Store distribution.

The runner's debug key can change between runs. Android will not update an app
signed with a different key (including official Readest); back up local books
and settings before uninstalling an older copy. A stable private signing key
would be needed for reliable updates without uninstalling.

## iOS / SideStore

`Readest-ios-arm64-unsigned.ipa` contains `Payload/Readest.app` compiled for real
ARM64 iPhones/iPads, not the simulator. The project requires iOS/iPadOS 16.4 or
later. CI uses the locked Tauri CLI's `--no-sign --archive-only`, then packages
the archived app directly, avoiding Xcode's signed IPA export step. It checks
the device platform, architecture, lack of provisioning/signature, lack of
extensions and ZIP integrity.

**Compilation and packaging do not require an Apple certificate. Installation
and execution on a normal iOS device do require a valid signature and provisioning
profile.** Import the extracted IPA in SideStore; SideStore signs it using your
Apple Account. Nothing here bypasses iOS signature validation. With a free
account, apps normally need refreshing within 7 days, and the standard limit is
3 installed apps including SideStore. SideStore setup and Developer Mode remain
necessary where required by its instructions.

For this CI build only, the preparation script removes the official team's
entitlements: Sign in with Apple, universal links/associated domains, App Groups,
CarPlay and iCloud containers. It omits the share extension and home-screen widget
and removes their target dependencies before regenerating Xcode's project.
Those features, App Store purchases and official-team services are unavailable;
use ordinary server email/password authentication. Reading, Files import and
the custom server workflow remain in the app, but must be tested on a device.
The official project files and entitlements committed in Git are preserved.

## Connect your self-hosted server

In the installed app, open **Settings → Integrations → Server**, choose a custom
server, enter its HTTPS origin (for example `https://book.sseolm.com`), test the
connection, and save. The URL is selected at runtime, not baked into CI artifacts.

The server must provide `GET /api/runtime-config` with app connections enabled
(`ALLOW_APP_CONNECTIONS=true`), a public Supabase URL and anon key. Both the
Supabase auth endpoint and storage URLs must be reachable from your phone;
container-only names and `localhost` will not work. Only the public anon key may
be used in the app, never the service-role key.

If the endpoint returns 404, deploy server code that includes this endpoint;
403 means app connections are disabled. Advanced settings can override auth
configuration, but cannot supply an absent runtime-config endpoint. Updating
an app build does not migrate a running server database: follow `docker/README.md`
for server updates and migrations, with a database backup first.

## Upstream and database upgrade

This branch incorporates upstream `679dc6b2f` (0.12.26 sources), including the
numbered migrations through `035_user_sessions.sql`, while keeping the custom
server selector and `/api/runtime-config` route. Compared with the previous
0.12.16-based branch, migrations 030–035 add TTS packs, original file names,
vocabulary, CrossPoint notes, gift cards and session-management functions.

The repository's migration runner records applied file names and skips them on
later runs. It must still be run against an existing Docker database after a
backup; updating source or building an APK/IPA does not apply migrations.
No live database was inspected or migrated as part of preparing these builds.

For a deployment using this repository's Compose files, check out this branch
on the server and keep its existing `docker/.env` and volumes. Build the custom
server image from this branch, rather than pulling the official image (which
does not include the custom app-setup route). For example, after the backup:

```sh
cd docker
READEST_IMAGE=readest-personal:local docker compose -f compose.yaml -f compose.build.yaml build client
docker compose exec db /docker-entrypoint-initdb.d/zz-readest-migrations.sh
READEST_IMAGE=readest-personal:local docker compose -f compose.yaml -f compose.build.yaml up -d --no-deps client
```

Verify `https://YOUR-SERVER/api/runtime-config` returns JSON with
`ALLOW_APP_CONNECTIONS=true` set on the server. Never remove the database volume
or reinitialize the stack to perform an upgrade. Other deployment arrangements
need equivalent image deployment and migration steps.

References: [SideStore FAQ](https://docs.sidestore.io/docs/faq),
[Apple capability availability](https://developer.apple.com/help/account/reference/supported-capabilities-ios),
[Tauri CLI 2.11.4 iOS build implementation](https://github.com/tauri-apps/tauri/blob/tauri-cli-v2.11.4/crates/tauri-cli/src/mobile/ios/build.rs).
