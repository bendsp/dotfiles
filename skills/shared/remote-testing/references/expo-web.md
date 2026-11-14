# Expo and web previews

## Expo

Read `package.json`, app configuration, package manager lockfile, and existing Metro panes. Confirm the intended backend environment without printing secret values.

Check whether the user has a compatible development client installed. Expo Go only supports its bundled native modules; do not suggest it for an app that requires custom native code. A new native dependency or configuration needs another signed device build.

With a compatible client, start the repository's Metro script in tmux, usually equivalent to:

```sh
pnpm exec expo start --dev-client --tunnel --port <unused-port>
```

Use the actual scheme and deep link printed by the CLI. Do not invent an `exp://` or development-client URL. Follow the project's worker limit. Avoid clearing Metro caches or reinstalling dependencies without evidence they are needed.

Wait for tunnel readiness, fetch the actual development manifest and bundle, then provide the deep link or QR. A successful HTTP check or device launch request does not prove the app opened on the phone. If no client is installed, prepare one through the project's signing and distribution flow first. The server host must stay online for live reload.

Use [Expo's current development build documentation](https://docs.expo.dev/develop/development-builds/use-development-builds/) when commands or compatibility are unclear.

## Web

Start or reuse the correct checkout's dev server with pnpm and tmux. Use a Cloudflare tunnel for a temporary preview, or an existing Railway preview deployment for hosting independent of the Mac. Enable WebSocket forwarding for HMR. Apply explicit host allowlisting when the framework requires it; do not disable host checks globally to silence an error.

Protect development tools and private app data with the app's authentication, Cloudflare Access, or an authenticated proxy that supports HTTP and WebSockets. A random tunnel hostname alone is not authentication. Verify the page and one actual interaction at the public origin before handing it off.

[Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) use temporary hostnames. A stable URL needs a named tunnel with DNS setup or a hosted service.
