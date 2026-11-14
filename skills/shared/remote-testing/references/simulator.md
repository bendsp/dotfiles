# Optional simulator stream

Use this only when the user wants a browser simulator or accepts it as a fallback. It does not install the app on their phone.

Select an explicit simulator UDID and reuse the existing native build/run workflow. Use the available ios-simulator-browser skill when present. Start `pnpm dlx serve-sim@0.1.49 <UDID> --host 127.0.0.1 --port <port> --panes none --fit` in tmux with a generated `SERVE_SIM_AUTH_TOKEN` environment variable. Keep the token in a private file, not the command line or repo. This version was verified with Xcode 27 in November 2026; inspect current CLI help before changing versions.

Tunnel the loopback port through Cloudflare. The browser link is `https://<hostname>/#token=<token>`. Verify unauthenticated remote stream requests return 401 and authenticated requests render real frames. Test a remote tap and restore the requested starting screen. Leave `--allow-exec` off.

If frames work but taps do nothing on Xcode 27, inspect `serve-sim doctor -d <UDID> --json`. `device_hub_input_shadowed: true` points to the documented guest HID issue. `serve-sim repair-input -d <UDID>` restarts the guest UI and closes its apps. Run it only for the task's simulator, restart its serve-sim session, reopen the app, and retest. Do not claim input works merely because the browser logged a tap.

Use exit traps for the session's server, tunnel, and keep-awake processes. `serve-sim --kill <UDID>` must always be scoped to the owned simulator. Never use an unscoped kill. Keep active user sessions running until they are done or request stopping.

[serve-sim documentation](https://github.com/EvanBacon/serve-sim/tree/main/packages/serve-sim)
