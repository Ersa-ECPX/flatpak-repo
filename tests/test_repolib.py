import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import repolib  # noqa: E402

REPO = {"name": "ersa", "title": "Ersa apps", "url": "https://example.test/flatpak", "homepage": "https://example.test",
        "branch": "stable", "runtime_repo": "https://dl.flathub.org/repo/flathub.flatpakrepo"}
APP = {"id": "dev.ersa.Dialer", "name": "Ersa Dialer", "summary": "Phone dialer", "source": "https://example.test/Dialer.git",
       "commit": "a" * 40, "manifest": "dev.ersa.Dialer.json"}


class Shipped(unittest.TestCase):
    def test_the_shipped_configuration_loads(self):
        self.assertTrue(repolib.load_repo()["url"].startswith("https://"))
        self.assertIn("dev.ersa.Dialer", [app["id"] for app in repolib.load_apps()])


class Rebuild(unittest.TestCase):
    def test_an_app_is_built_when_nothing_is_published(self):
        self.assertEqual(repolib.to_build([APP], {}), [APP])

    def test_an_app_is_built_when_its_pinned_commit_changed(self):
        self.assertEqual(repolib.to_build([APP], {"dev.ersa.Dialer": "b" * 40}), [APP])

    def test_an_app_at_its_pinned_commit_is_left_alone(self):
        self.assertEqual(repolib.to_build([APP], {"dev.ersa.Dialer": "a" * 40}), [])


class Files(unittest.TestCase):
    def test_a_signed_flatpakrepo_has_the_key_and_the_repository_address(self):
        text = repolib.flatpakrepo(REPO, "S0VZ")
        self.assertIn("Url=https://example.test/flatpak/repo/\n", text)
        self.assertIn("GPGKey=S0VZ\n", text)

    def test_an_unsigned_flatpakrepo_has_no_key_line(self):
        self.assertNotIn("GPGKey", repolib.flatpakrepo(REPO))

    def test_a_flatpakref_names_the_app_branch_remote_and_runtime_repository(self):
        text = repolib.flatpakref(REPO, APP, "S0VZ")
        for line in ("Name=dev.ersa.Dialer", "Branch=stable", "SuggestRemoteName=ersa", "IsRuntime=false",
                     "RuntimeRepo=https://dl.flathub.org/repo/flathub.flatpakrepo", "GPGKey=S0VZ"):
            self.assertIn(line + "\n", text)

    def test_the_page_of_an_unsigned_repository_says_so(self):
        page = repolib.index_page(REPO, [APP], signed=False)
        self.assertIn("not signed", page)
        self.assertIn("--no-gpg-verify", page)

    def test_the_page_of_a_signed_repository_does_not_skip_verification(self):
        page = repolib.index_page(REPO, [APP], signed=True)
        self.assertNotIn("no-gpg-verify", page)
        self.assertNotIn("not signed", page)

    def test_the_page_escapes_what_an_app_file_says(self):
        page = repolib.index_page(REPO, [dict(APP, name="<script>x</script>")], signed=True)
        self.assertNotIn("<script>", page)


class Validation(unittest.TestCase):
    def project(self, repo_text, app_text):
        root = Path(tempfile.mkdtemp())
        (root / "apps").mkdir()
        (root / "repo.toml").write_text(repo_text)
        (root / "apps" / "x.toml").write_text(app_text)
        return root

    GOOD_REPO = '[repo]\nname="e"\ntitle="t"\nurl="https://x.test"\nhomepage="https://h"\nbranch="stable"\nruntime_repo="https://r"\n'
    GOOD_APP = 'id="a.b"\nname="n"\nsummary="s"\nsource="https://g"\nmanifest="m.json"\ncommit="' + "c" * 40 + '"\n'

    def test_a_short_commit_is_refused_because_the_build_is_pinned(self):
        root = self.project(self.GOOD_REPO, self.GOOD_APP.replace("c" * 40, "abc1234"))
        with self.assertRaisesRegex(repolib.RepoError, "40-character"):
            repolib.load_apps(root)

    def test_a_url_with_a_trailing_slash_is_refused(self):
        root = self.project(self.GOOD_REPO.replace("https://x.test", "https://x.test/"), self.GOOD_APP)
        with self.assertRaisesRegex(repolib.RepoError, "end with a slash"):
            repolib.load_repo(root)

    def test_a_missing_key_names_it(self):
        root = self.project(self.GOOD_REPO, self.GOOD_APP.replace('summary="s"\n', ""))
        with self.assertRaisesRegex(repolib.RepoError, "summary"):
            repolib.load_apps(root)


if __name__ == "__main__":
    unittest.main()
