# Ersa Flatpak repository

The Flatpak repository for Ersa Compute Platform applications, published with GitHub Pages. A Flatpak repository is a static OSTree tree, so Pages
serves it as it is.

Status: **nothing here has run yet.** The site assembly and the `.flatpakrepo` file were checked on an empty signed repository only; building an
app, the workflow and the first publication are untested.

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
4. For a custom domain (for example `flatpak.ersa.dev`): set it in Settings > Pages, uncomment `cname` and change `url` in `repo.toml`. Computers
   that added the repository under the old address keep using it, so do this before anyone relies on it.

## Not verified

- The workflow has never run. In particular: `flatpak-builder` on the `ubuntu-24.04` runner (the AppArmor user-namespace step and
  `--disable-rofiles-fuse` are there because that is the usual failure), installing the GNOME 50 runtime with the Ubuntu `flatpak` package, and
  `ostree pull --mirror` from the published site on the second run.
- Whether `flatpak install` from the published repository works end to end.
- Hosting limits: GitHub Pages sites are limited to about 1 GB and soft limits on bandwidth. A few small apps fit; a large app or many updates
  with deltas will not, and the repository then moves to Cloudflare R2 (the files stay the same; only the hosting changes).
