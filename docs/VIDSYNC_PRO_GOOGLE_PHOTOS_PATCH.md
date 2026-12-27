# VidSync Pro — Google Photos patch scope

Target package: `com.zixzorash.vidsyncpro`

## Patch currently included

**VidSync Pro • Google Photos Quota Disclosure**

This is a deliberately narrow APK-level patch. It replaces the four legacy Pixel XL / Pixel 2 UI labels that imply guaranteed unlimited storage with wording that accurately states that Google account eligibility and storage policy apply.

It does **not** change the upload protocol, OAuth flow, account credentials, device identity, quota enforcement, or Google Photos server behavior. It does not unlock or claim unlimited storage.

## Why the upload-engine update is not implemented in this Morphe provider

The VidSync Pro source currently contains its own Kotlin implementation under:

- `GooglePhotosStorageProvider.kt`
- `providers/lumen/LumenGooglePhotosClient.kt`
- `providers/lumen/LumenUploadHashCache.kt`
- `providers/lumen/LumenGoogleAuthClient.kt`

The requested reliability improvements (chunked/resumable transfer, pause/resume offsets, cache migration, queue recovery, per-account token-refresh locking, and remote-dedup throttling) require coordinated changes to these source files and their tests. A Morphe patch only sees the compiled APK DEX/resources; it cannot safely transplant the latest Lumen Kotlin implementation into VidSync Pro without matching and verifying the exact target methods, call graph, dependencies, and app version.

Do not represent this disclosure patch as an upload-engine update. The actual engine work belongs in the VidSync Pro source repository, followed by a fresh APK build and device tests.

## Compatibility and verification

- Package: `com.zixzorash.vidsyncpro`
- The current VidSync Pro source declares `versionName = 1.0.0`, but the patch intentionally does not pin a version until a release APK and its DEX fingerprints have been inspected.
- The patch only targets exact UI string constants. If a future APK changes those strings, the patch will have no matching replacements and must be reviewed against that APK.
- Build the Morphe bundle with `./gradlew --no-daemon :patches:buildAndroid`.
- Test on a copy of the APK first. Confirm that both Thai and English labels are updated and that sign-in, upload, albums, and other storage providers remain unchanged.

## Upstream reference

Lumen's recent releases include upload queue, background recovery, account isolation, and remote dedup reliability work. These are useful source-level references, not drop-in Morphe patches.
