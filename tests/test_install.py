"""End-to-end installer checks in a private HOME and two local Git checkouts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "my home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            self.env.pop(key, None)
        self.repo = self.root / "test checkout"
        self.repo.mkdir()
        for folder in ("config", "assets", "scripts"):
            shutil.copytree(ROOT / folder, self.repo / folder)
        shutil.copy2(ROOT / "install.sh", self.repo)
        self.target = self.home / ".config/waybar/style.css"
        self.state = self.home / ".local/state/purple-hypr-rise"

    def run_cmd(self, *args, cwd=None, ok=True):
        result = subprocess.run(args, cwd=cwd or self.repo, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_dry_install_update_conflict_and_backup(self):
        (self.repo / "config/hypr/.selected-wallpaper").write_text("private.jpg")
        self.run_cmd("./install.sh", "--dry-run")
        self.assertFalse(list(self.home.iterdir()))
        self.run_cmd("./install.sh")
        self.assertFalse((self.home / ".config/hypr/.selected-wallpaper").exists())
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertTrue(os.access(self.home / ".local/bin/purple-settings", os.X_OK))
        self.assertTrue((self.home / ".config/swappy/config").exists())
        self.assertIn("0 changes", self.run_cmd("./install.sh"))
        original = self.target.read_bytes()
        (self.repo / "config/waybar/style.css").write_text("update")
        self.run_cmd("./install.sh")
        self.assertEqual(self.target.read_text(), "update")
        self.target.write_text("user edit")
        self.assertIn("KEEP local", self.run_cmd("./install.sh"))
        self.assertEqual(self.target.read_text(), "user edit")
        self.run_cmd("./install.sh", "--replace")
        copies = [p.read_bytes() for p in self.state.glob("*/.config/waybar/style.css")]
        self.assertCountEqual(copies, [original, b"user edit"])
        self.assertEqual(self.target.read_text(), "update")

    def test_links_and_existing_config(self):
        config = self.home / ".config"
        config.mkdir()
        outside = self.root / "outside"
        outside.mkdir()
        (config / "waybar").symlink_to(outside)
        (config / "hypr").mkdir()
        lua = config / "hypr/hyprland.lua"
        lua.write_text("personal monitor")
        self.run_cmd("./install.sh")
        self.assertEqual(lua.read_text(), "personal monitor")
        lua.unlink()
        lua.symlink_to(outside / "missing")
        self.run_cmd("./install.sh", "--replace")
        self.assertTrue(lua.is_symlink())
        self.assertFalse(list(outside.iterdir()))

    def test_auto_pull_and_existing_hook(self):
        def commit():
            self.run_cmd("git", "add", ".")
            self.run_cmd("git", "-c", "user.email=test@example.invalid", "-c",
                         "user.name=Installer Test", "commit", "-m", "fixture")
        self.run_cmd("git", "init", "-b", "main")
        commit()
        clone = self.root / "second clone"
        self.run_cmd("git", "clone", str(self.repo), str(clone))
        hook = clone / ".git/hooks/post-merge"
        hook.write_text("custom")
        self.run_cmd("./install.sh", "--auto", cwd=clone, ok=False)
        self.assertEqual(hook.read_text(), "custom")
        hook.rename(hook.with_suffix(".original"))
        self.run_cmd("./install.sh", "--auto", cwd=clone)
        self.assertTrue(os.access(hook, os.X_OK))
        (self.repo / "config/waybar/style.css").write_text("git update")
        lua = self.home / ".config/hypr/hyprland.lua"
        lua.write_text("local settings")
        commit()
        self.run_cmd("git", "pull", "--ff-only", cwd=clone)
        self.assertEqual(self.target.read_text(), "git update")
        self.assertEqual(lua.read_text(), "local settings")
        self.run_cmd("./install.sh", "--no-auto", cwd=clone)
        self.assertFalse(hook.exists())

    def test_waybar_and_wallpaper_compatibility(self):
        self.run_cmd("./install.sh")
        config = self.home / ".config"
        bar = json.loads((config / "waybar/config.jsonc").read_text())
        for side in ("left", "center", "right"):
            for module in bar["modules-" + side]:
                self.assertIn(module, bar)
        hypr = config / "hypr"
        (hypr / "legacy.jpg").touch()
        (hypr / ".selected-wallpaper").write_text("legacy.jpg")
        self.run_cmd("python3", "-B", "-c", """
import wallpaper as w
assert w.current() == w.root / "legacy.jpg"
(w.folder / "legacy.jpg").touch()
assert w.current() == w.folder / "legacy.jpg"
assert len(w.images()) == 2
w.selection.write_text("../unrelated")
assert w.current() == w.folder / "wallpaper22.png"
""", cwd=config / "waybar/scripts")
