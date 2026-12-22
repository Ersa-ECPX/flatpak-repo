# Ersa Flatpak repository

The Flatpak repository for Ersa Compute Platform applications, published with GitHub Pages. A Flatpak repository is a static OSTree tree, so Pages
serves it as it is.

Status: the whole pipeline (`scripts/build-apps`, then `scripts/build-site`) ran once in the Flathub CI image on a developer machine, unsigned: it built
Dialer from its pinned commit, made the repository with deltas, and `flatpak remote-ls` listed `dev.ersa.Dialer` on `stable`. The GitHub workflow has not run to
the end yet (Pages is not enabled), and nothing was installed from the published site.

## Add it

```
flatpak remote-add --if-not-exists ersa https://ersa-ecpx.github.io/flatpak-repo/ersa.flatpakrepo
flatpak install ersa dev.ersa.Dialer
```

On Ersa Compute Platform, foundation adds a custom remote from the same `.flatpakrepo` file and key. The address is `url` in `repo.toml`.

## What is in it

| File | What |
|---|---|
| `repo.toml` | The repository's name, title, public address and branch. The one place the published files take their addresses from. |
| `apps/<name>.toml` | One app: its id, source repository, the **full commit** it is built from, and its manifest. A change to the commit is a release. |
| `scripts/build-apps` | Pulls the published repository, builds the apps whose pinned commit differs from `built.json`, and updates the summary and deltas. |
| `scripts/build-site` | Writes the Pages site: `repo/`, `ersa.flatpakrepo`, one `.flatpakref` per app, `built.json`, an index page. |
| `scripts/make-signing-key` | Makes the repository's signing key and says where it goes. |
| `.github/workflows/publish.yml` | Runs the tests, builds, signs and deploys on a push to `main`. |

The published site is the only storage: each run pulls the repository from the previous publication, so an app that did not change keeps its
commit and clients see no update. The cost is that the first run after a lost or broken publication starts from nothing.

## Publish an app

1. Make sure the app's own repository builds its Flatpak (Dialer's `flatpak.yml` workflow does this on every push).
2. Add `apps/<name>.toml`, or change `commit` in the existing one, and push to `main`.
3. The workflow builds that commit and publishes it.

## One-time setup

1. The GitHub repository is `Ersa-ECPX/flatpak-repo`; push this one to it.
2. Settings > Pages > Source: **GitHub Actions**.
3. Sign the repository: `scripts/make-signing-key`, then store the secret key as the repository secret `FLATPAK_GPG_PRIVATE_KEY` (the script prints
   the steps). Without it the site is published **unsigned** and the index page says so; do not add an unsigned remote on a computer you care about.
   Signatures are per commit: when the key changes, every application is rebuilt and signed again (`built.json` records the key each was built with).
4. For a custom domain (for example `flatpak.ersa.dev`): set it in Settings > Pages, uncomment `cname` and change `url` in `repo.toml`. Computers
   that added the repository under the old address keep using it, so do this before anyone relies on it.

## Not verified

- The workflow on GitHub: its first run builds in the same image, then needs Pages enabled to deploy. A plain `ubuntu-24.04` runner was tried first and
  failed: its older `appstreamcli` rejected a good build (`file-read-error`), which is why the build runs in the Flathub image.
- A signed publication: signing was checked only on an empty repository.
- `ostree pull --mirror` from the published site on the second run, and whether `flatpak install` from the published address works.
- Hosting limits: GitHub Pages sites are limited to about 1 GB and soft limits on bandwidth. A few small apps fit; a large app or many updates
  with deltas will not, and the repository then moves to Cloudflare R2 (the files stay the same; only the hosting changes).
