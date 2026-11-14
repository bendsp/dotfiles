---
name: remote-testing
description: Set up remote app testing from a phone, including signed native iOS install links, Expo development connections, and web previews. Use when the user asks to test away from their computer or requests remote testing or remote debugging. Prefer a real phone install when they ask for a mobile development build.
---

# Remote testing

Deliver a usable link for the current project and explain what runs on the phone. Detect the stack from the repository before choosing a workflow.

| Project and intent | Delivery |
| --- | --- |
| Native iOS app on the user's iPhone | Signed device IPA and HTTPS install page. Read [native-ios.md](references/native-ios.md). |
| Expo app with a compatible development client | Expo tunnel and the actual development-client deep link. Read [expo-web.md](references/expo-web.md). |
| Web app | Dev server through Cloudflare, or an existing Railway preview. Read [expo-web.md](references/expo-web.md). |
| User explicitly wants a simulator in a browser | Token-protected simulator stream. Read [simulator.md](references/simulator.md). |

An iOS development build does not require Expo. A native Swift app needs a rebuilt binary for code changes. A tunnel changes network reachability; it does not add hot reload, sign an app, or make a simulator build installable on a phone. A downloadable build does not automatically provide a live debugger connection.

## Run and deliver

1. Inspect project instructions, current checkout, existing terminal processes, and signing or development-client configuration. Reuse a healthy session for this checkout. Do not silently return a preview of another branch.
2. Use the available tmux skill for long-running processes. Keep the default Codex pane free. Record the exact pane IDs, ports, checkout, device, and logs in a private session directory outside the repo. Keep credentials and private install links out of source control.
3. Follow the chosen reference. Prefer pnpm for JavaScript tooling. Bound native builds to the project's limit, or four jobs when no limit is specified. Preserve existing release configuration.
4. Prefer Cloudflare for a temporary local tunnel. Prefer Railway for a hosted artifact or web preview that should survive the Mac sleeping. Inspect an existing project before deploying, and honor the user's hosting choice. A tunnel directly through Cloudflare needs no Railway relay. Use a named Cloudflare tunnel only when an existing hostname and account access are available or the user has requested configuring them.
5. Verify the actual public route and its access control. For installs, check the signed artifact, profile, manifest, and downloaded bytes. For an interactive stream, see a real frame and verify a remote tap. For Expo, verify the bundle is available and distinguish that from a confirmed phone launch.
6. Give the user the exact link, what to tap, any required phone setup, how updates arrive, and whether the host must remain awake. Keep signing/export proof separate from installation and launch on the user's phone. Stop only the session's own processes when requested or no longer needed; preserve active sessions the user is using.

When the request is only a feasibility question, answer it before launching a build. When a build or remote test setup is already authorized, continue the work and use the question as steering.
