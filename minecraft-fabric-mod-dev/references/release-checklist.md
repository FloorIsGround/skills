# Release checklist (Modrinth and GitHub)

## Metadata

- [ ] `fabric.mod.json` has a final `id` and `name`, a one-sentence `description`, `authors`
      (`<your-handle>`), `contributors` for third-party assets and models, `contact.homepage`, and
      `sources`/`issues` once the GitHub repo exists.
- [ ] `license` lists every license that applies (for example `["MIT", "Apache-2.0"]` when bundling
      Apache models).
- [ ] The `LICENSE` file is shipped inside the jar (`jar { from("LICENSE") { rename { "${it}_<name>" } } }`).
      Third-party NOTICE and LICENSE files are included and credited in the README.
- [ ] `depends` pins `minecraft`, `fabricloader`, `fabric-api` and `java` ranges.
- [ ] The icon is at `src/main/resources/assets/<modid>/icon.png` and is referenced as `"icon"`.

## Platform policy (check before making assets)

- [ ] Re-read Modrinth's content rules for the current date. From Aug 2026:
      - Projects that are primarily AI output cannot be public.
      - Projects with a significant human contribution are allowed with the "Contains AI-generated
        content" disclosure.
      - AI-generated images are banned for the icon, gallery and description.
- [ ] Disclose AI involvement honestly. Never help disguise it.
- [ ] The icon and gallery are human-made or real in-game screenshots. Never generate them.

## Build

- [ ] Clean `./gradlew build`. The jar size is acceptable; exclude large models from the
      `sourcesJar`.
- [ ] Measurement-only source sets (load tests) and dev mods are not in the release jar.
- [ ] Full GameTest suite passes, the load-test summary is recorded, and the multiplayer matrix
      passes (see `playtest-and-multiplayer.md`).
- [ ] The README has a settings table that matches the config class defaults and bounds.

## Page

- [ ] Write the summary, feature list with screenshots, settings, compatibility (client/server
      sides required), credits and license.
- [ ] Mark the environment correctly: required on the server, optional on the client (or whatever
      the matrix proved).
- [ ] Get the user's confirmation before any upload or publish. Publishing is outward-facing.
