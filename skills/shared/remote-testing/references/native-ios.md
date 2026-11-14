# Native iOS install links

Use this route for an actual app installed on an iPhone away from the Mac. Expo is not involved.

## Signing and build

- Inspect the project scheme, bundle ID, team, entitlements, version, and current source tree. Inspect valid identities with `security find-identity -v -p codesigning`.
- Find the intended phone in `xcrun devicectl list devices` and locally cached provisioning profiles. Decode profiles with `security cms -D -i <profile>`. Do not assume a known phone is included in this app's profile. Check `ProvisionedDevices`, `ExpirationDate`, application identifier, entitlements, and that the signing identity has a private key.
- If the phone is already registered, it need not be connected to build and sign for it. If its UDID is missing, obtain the actual device identifier through the user's available device-management workflow. Do not substitute a simulator UDID.
- Use an existing development or ad hoc profile, or Xcode automatic signing for the intended team. Do not revoke certificates or replace release export settings. For side-by-side installation, use an existing dev target or a bundle ID suffix and separate display name through build overrides. Verify that entitlements and profiles support the suffix; apps with associated services may need explicit development configuration. If using the production bundle ID, tell the user it replaces that installed copy.
- Archive for `generic/platform=iOS`, with at most four jobs unless the project specifies otherwise. Use the requested configuration. Keep archive, export options, logs, and DerivedData outside source control. Do not build for Simulator.
- Check the installed `xcodebuild -help` for export keys. Current Xcode uses `debugging` for development signing and `release-testing` for ad hoc distribution. Export locally with `destination=export`. Do not reuse an App Store export plist with `destination=upload`.
- Inspect the exported IPA, not just the archive. Check its `Info.plist`, embedded provisioning profiles, supported platform, signatures, bundle identifiers, profile expiry, and that every executable's profile includes the target phone. Verify the extracted app with `codesign --verify --deep --strict`. Retain symbols for crash investigation.

## Host the installation

The helper `scripts/ios_install.py` packages an **already signed** IPA into a private install page and manifest. It does not build, sign, validate signing, register devices, or upload anything.

1. Create a private session directory. Start the helper server in tmux on an unused local port, serving an initially empty directory:

   ```sh
   python3 <skill>/scripts/ios_install.py serve --directory <session>/site --port 3211
   ```

2. Start a dedicated tunnel in a separate tmux split:

   ```sh
   cloudflared tunnel --url http://127.0.0.1:3211 --no-autoupdate
   ```

   Keep the exact public hostname from its log. Add `--protocol http2` only if the network blocks QUIC. Manage the server, tunnel, and any keep-awake process as one session, with cleanup scoped to their recorded processes. Do not interrupt an existing tunnel for another project.

3. Prepare the site with that HTTPS origin. The helper generates a random bearer path, reuses it for updates in the same directory, and prints the install-page URL:

   ```sh
   python3 <skill>/scripts/ios_install.py prepare \
     --ipa <export>/App.ipa --directory <session>/site \
     --public-url https://example.trycloudflare.com
   ```

   The server exposes only the page, manifest, and IPA under that bearer path. Unauthenticated paths return 404; it does not serve a directory listing. Anyone holding the link can download the IPA. Stop the session to revoke it. Avoid interactive login or cookie-only authentication on the manifest/IPA because the iOS installer fetches them separately from Safari.

4. Fetch the public page and parse its manifest. Check that bundle ID/version match the IPA and that the manifest's HTTPS package URL returns the exact IPA bytes. Check an incorrect bearer path is rejected. Give the page URL to the user, who opens it in Safari and taps Install.

5. Development-signed builds require Developer Mode. If needed, enable Settings > Privacy & Security > Developer Mode, restart, and confirm. Only user confirmation or actual device evidence proves that installation and launch worked. A successful IPA download is not installation proof.

For Railway hosting, deploy the prepared artifact and this server into a dedicated preview service, with `--host 0.0.0.0 --port "$PORT"`. Set the public URL to its generated domain and validate the same install chain. The artifact directory contains the bearer token, so keep it out of public repositories and build logs. Upload only the artifact and server, never signing keys or the Mac's credential directory. The Mac can sleep after a hosted download is ready. A hosted IPA still needs rebuilding for Swift changes.

## Updates and limits

Increment the development build number for updates, rebuild, sign, and replace the package under the same session URL. The user taps Install again. Keep profile expiry visible in the handoff when it matters. Do not promise Expo-style JavaScript reload for Swift or imply that installing the app establishes remote LLDB access.

Authoritative references, checked November 2026:

- [Apple: distribute to registered devices](https://developer.apple.com/documentation/xcode/distributing-your-app-to-registered-devices/)
- [Apple: ad hoc profiles](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile/)
- [Apple: export an iOS app and distribution manifest](https://help.apple.com/xcode/mac/current/en.lproj/dev23ea8b877.html)
- [Apple: Developer Mode](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device)
