"""Tests for the git workflow guardian, on throw-away repositories.

Run: python3 -m unittest discover -s .claude/skills/git-workflow-guardian/tests -v
No network, no GitHub, and the real project repository is never touched.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "guardian.py"
sys.dont_write_bytecode = True  # no __pycache__ in the repository
sys.path.insert(0, str(SCRIPT.parent))
import guardian  # noqa: E402


class Repo:
    """A temporary repository with an isolated Git configuration."""

    def __init__(self, root, name="work", bare_remote=None):
        self.path = Path(root) / name
        self.path.mkdir()
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        if bare_remote:
            self.git("remote", "add", "origin", str(bare_remote))

    def git(self, *args, check=True):
        proc = subprocess.run(["git", "-C", str(self.path), *args], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=GIT_ENV)
        if check and proc.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr.decode()}")
        return proc.stdout.decode().strip()

    def commit(self, name, content="x"):
        (self.path / name).parent.mkdir(parents=True, exist_ok=True)
        (self.path / name).write_text(content)
        self.git("add", "--", name)
        self.git("commit", "-q", "-m", f"add {name}")

    def snapshot(self):
        refs = self.git("for-each-ref", "--format=%(refname) %(objectname)")
        return refs, self.git("status", "--porcelain=v1", "--untracked-files=all"), \
            self.git("rev-parse", "HEAD", check=False)


def setUpModule():
    global TMP, GIT_ENV
    TMP = tempfile.mkdtemp(prefix="guardian-tests-")
    gitconfig = Path(TMP) / "gitconfig"
    gitconfig.write_text("[user]\n\tname = Guardian Test\n\temail = guardian@example.invalid\n"
                         "[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n")
    GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_TERMINAL_PROMPT": "0"}
    GIT_ENV.pop("GIT_GUARDIAN_POLICY", None)
    GIT_ENV.pop("GIT_GUARDIAN_ALLOW_PROTECTED", None)
    os.environ.update({"GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1"})
    os.environ.pop("GIT_GUARDIAN_POLICY", None)
    os.environ.pop("GIT_GUARDIAN_ALLOW_PROTECTED", None)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def run_cli(repo, *args, policy=None, stdin=None):
    cmd = [sys.executable, str(SCRIPT), "--repo", str(repo), "--json"]
    if policy:
        cmd += ["--policy", policy]
    proc = subprocess.run(cmd + list(args), input=stdin, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=GIT_ENV)
    out = proc.stdout.decode()
    return proc.returncode, (json.loads(out) if out.strip().startswith("{") else out)


def codes(result, level=None):
    return {f["code"] for f in result["findings"] if level is None or f["level"] == level}


def hook(repo, command, policy="current", env=None):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)})
    proc = subprocess.run([sys.executable, str(SCRIPT), "--policy", policy, "hook"],
                          input=payload.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env={**GIT_ENV, **(env or {})})
    assert proc.returncode == 0, proc.stderr.decode()
    out = proc.stdout.decode().strip()
    return json.loads(out) if out else None


def decision(result):
    return (result or {}).get("hookSpecificOutput", {}).get("permissionDecision")


class Base(unittest.TestCase):
    """main <- dev_v1 <- develop, published on a bare remote; target-policy 'dev' optional."""

    def make(self, with_remote=True, branches=("dev_v1", "develop"), name=None):
        root = tempfile.mkdtemp(dir=TMP)
        remote = None
        if with_remote:
            remote = Path(root) / "origin.git"
            subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True, env=GIT_ENV)
        repo = Repo(root, name or "work", bare_remote=remote)
        repo.commit("README.md", "init")
        for b in branches:
            repo.git("branch", b)
        if with_remote:
            repo.git("push", "-q", "origin", "main", *branches)
            repo.git("fetch", "-q", "origin")
        return repo


class BranchNames(unittest.TestCase):
    def setUp(self):
        self.current = guardian.load_policy(policy_name="current")
        self.target = guardian.load_policy(policy_name="target")

    def test_valid_current_names(self):
        for name in ("feat/ism-12-user-dashboard", "fix/ism-23-revoke-create-on-database",
                     "hotfix/ism-9-login-error", "dev_v1", "main"):
            self.assertEqual(guardian.validate_branch_name(name, self.current), [], name)

    def test_valid_target_names(self):
        for name in ("feature/user-dashboard", "feature/docker-security", "fix/login-error",
                     "docs/docker-audit", "chore/update-dependencies", "feature/ism-12-user-dashboard"):
            self.assertEqual(guardian.validate_branch_name(name, self.target), [], name)

    def test_invalid_names_both_policies(self):
        for policy in (self.current, self.target):
            for name in ("test123", "ma-feature", "nouvellebranche", "main-test", "Feature/UserDash",
                         "feature/a-b-c-d-e-f-g"):
                findings = guardian.validate_branch_name(name, policy)
                self.assertEqual([f.code for f in findings], ["GWG030"], (policy["name"], name))

    def test_missing_ticket_in_current_policy(self):
        findings = guardian.validate_branch_name("feat/user-dashboard", self.current)
        self.assertEqual([f.code for f in findings], ["GWG032"])
        self.assertIn("ism-<n>", findings[0].message)

    def test_target_prefix_is_rejected_by_current_policy(self):
        self.assertTrue(guardian.validate_branch_name("feature/user-dashboard", self.current))

    def test_suggestions(self):
        self.assertEqual(guardian.suggest_branch_name("ma-feature", self.target), "feature/ma")
        self.assertEqual(guardian.suggest_branch_name("207-audit-docker-devops", self.current),
                         "docs/ism-<n>-audit-docker-devops")
        self.assertEqual(guardian.suggest_branch_name("fix_Login Error", self.target), "fix/login-error")
        self.assertEqual(guardian.suggest_branch_name("ism-42 login bug", self.current),
                         "fix/ism-42-login-bug")

    def test_deprecated_branch_in_target(self):
        self.assertEqual([f.code for f in guardian.validate_branch_name("dev_v1", self.target)], ["GWG033"])

    def test_cli_exit_codes(self):
        code, _ = run_cli(".", "branch-name", "feat/ism-1-ok")
        self.assertEqual(code, 0)
        code, _ = run_cli(".", "branch-name", "test123")
        self.assertEqual(code, 1)


class Checks(Base):
    def test_valid_feature_branch_is_clean(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feat/ism-5-user-dashboard", "dev_v1")
        repo.commit("a.txt")
        before = repo.snapshot()
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["state"]["ancestry"]["status"], "verified")
        self.assertEqual(repo.snapshot(), before, "the check must not change the repository")

    def test_target_policy_feature_branch(self):
        repo = self.make(branches=("dev",))
        repo.git("switch", "-q", "-c", "feature/user-dashboard", "dev")
        code, result = run_cli(repo.path, "check", policy="target")
        self.assertEqual(code, 0, result)

    def test_invalid_name_and_published_branch(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "test123", "dev_v1")
        repo.git("push", "-q", "-u", "origin", "test123")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 1)
        finding = next(f for f in result["findings"] if f["code"] == "GWG030")
        self.assertIn("already published", finding["fix"])
        self.assertIn("--delete", finding["command"])

    def test_direct_work_on_main_is_blocking(self):
        repo = self.make()
        (repo.path / "README.md").write_text("changed")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 2)
        self.assertIn("GWG020", codes(result, "BLOCKING"))
        self.assertIn("git switch -c", next(f for f in result["findings"] if f["code"] == "GWG020")["command"])
        self.assertEqual((repo.path / "README.md").read_text(), "changed", "work must be preserved")

    def test_unpushed_commit_on_main_is_blocking(self):
        repo = self.make()
        repo.commit("direct.txt")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 2)
        self.assertIn("GWG020", codes(result))

    def test_clean_main_is_a_warning(self):
        repo = self.make()
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 1)
        self.assertIn("GWG021", codes(result, "WARNING"))

    def test_detached_head(self):
        repo = self.make()
        repo.git("checkout", "-q", "--detach")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 1)
        self.assertIn("GWG011", codes(result))

    def test_dirty_tree_and_staged_secret(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feat/ism-5-secret", "dev_v1")
        (repo.path / "notes.txt").write_text("wip")
        (repo.path / ".env").write_text("API_KEY=dummy")
        (repo.path / ".env.example").write_text("API_KEY=")
        repo.git("add", "--", ".env", ".env.example")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 2)
        blocking = [f for f in result["findings"] if f["code"] == "GWG040"]
        self.assertEqual(len(blocking), 1)
        self.assertIn(".env", blocking[0]["message"])
        self.assertNotIn("example", blocking[0]["message"])
        self.assertEqual(result["state"]["working_tree"], {"staged": 2, "modified": 0, "untracked": 1})

    def test_untracked_secret_not_ignored(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feat/ism-5-keys", "dev_v1")
        (repo.path / "deploy.pem").write_text("dummy")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG041", codes(result, "WARNING"))

    def test_missing_development_branch(self):
        repo = self.make(branches=())
        repo.git("switch", "-q", "-c", "feat/ism-5-orphan-base")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG050", codes(result, "WARNING"))

    def test_outdated_local_integration_branch(self):
        repo = self.make()
        other = Repo(Path(repo.path).parent, "other", bare_remote=Path(repo.path).parent / "origin.git")
        other.git("fetch", "-q", "origin")
        other.git("switch", "-q", "-c", "dev_v1", "origin/dev_v1")
        other.commit("new.txt")
        other.git("push", "-q", "origin", "dev_v1")
        repo.git("fetch", "-q", "origin")
        repo.git("switch", "-q", "-c", "feat/ism-5-late", "dev_v1")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG051", codes(result, "WARNING"))
        self.assertIn("GWG052", codes(result))

    def test_far_behind_integration_is_a_warning(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feat/ism-5-old", "dev_v1")
        repo.git("switch", "-q", "dev_v1")
        for i in range(21):
            repo.commit(f"f{i}.txt")
        repo.git("push", "-q", "origin", "dev_v1")
        repo.git("switch", "-q", "feat/ism-5-old")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG052", codes(result, "WARNING"))

    def test_missing_remote(self):
        repo = self.make(with_remote=False)
        repo.git("switch", "-q", "-c", "feat/ism-5-local", "dev_v1")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 0, result)
        self.assertIn("GWG057", codes(result, "INFO"))
        self.assertEqual(result["state"]["ancestry"]["status"], "verified")

    def test_branch_started_from_main_instead_of_dev_v1(self):
        repo = self.make()
        repo.git("switch", "-q", "dev_v1")
        repo.commit("integration-only.txt")
        repo.git("push", "-q", "origin", "dev_v1")
        repo.git("switch", "-q", "main")
        repo.commit("prod-only.txt")
        repo.git("push", "-q", "origin", "main")
        repo.git("switch", "-q", "-c", "feat/ism-5-wrong-base", "main")
        repo.commit("work.txt")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG053", codes(result, "WARNING"))
        self.assertEqual(result["state"]["ancestry"]["status"], "likely")
        self.assertEqual(result["state"]["ancestry"]["likely_base"], "origin/main")

    def test_hotfix_from_main_is_verified(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "hotfix/ism-7-login-error", "main")
        code, result = run_cli(repo.path, "check")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["state"]["ancestry"]["status"], "verified")

    def test_unrelated_history(self):
        repo = self.make()
        repo.git("switch", "-q", "--orphan", "feat/ism-5-unrelated")
        repo.git("rm", "-q", "-rf", "--cached", ".", check=False)
        repo.commit("other.txt")
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG054", codes(result, "WARNING"))
        self.assertEqual(result["state"]["ancestry"]["status"], "unknown")

    def test_merge_in_progress(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feat/ism-5-conflict", "dev_v1")
        repo.commit("README.md", "mine")
        repo.git("switch", "-q", "dev_v1")
        repo.commit("README.md", "theirs")
        repo.git("switch", "-q", "feat/ism-5-conflict")
        repo.git("merge", "-q", "dev_v1", check=False)
        code, result = run_cli(repo.path, "check")
        self.assertIn("GWG010", codes(result, "WARNING"))

    def test_target_policy_reports_migration_gap(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "feature/user-dashboard", "dev_v1")
        code, result = run_cli(repo.path, "check", policy="target")
        self.assertIn("GWG060", codes(result, "WARNING"))
        self.assertIn("GWG050", codes(result, "WARNING"))

    def test_policy_from_environment(self):
        repo = self.make(branches=("dev",))
        repo.git("switch", "-q", "-c", "feature/user-dashboard", "dev")
        proc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo.path), "--json", "check"],
                              stdout=subprocess.PIPE, env={**GIT_ENV, "GIT_GUARDIAN_POLICY": "target"})
        self.assertEqual(json.loads(proc.stdout)["state"]["policy"], "target")

    def test_unknown_policy_is_an_error(self):
        code, out = run_cli(".", "check", policy="nope")
        self.assertEqual(code, 3)

    def test_migration_report(self):
        repo = self.make()
        code, out = run_cli(repo.path, "migration")
        self.assertEqual(code, 0)
        self.assertFalse(out["report"]["target_ready"])
        self.assertEqual({f["code"] for f in out["findings"]}, {"GWG060"})
        self.assertNotIn("dev", repo.git("branch", "--list", "dev"), "nothing is created")


class PullRequests(Base):
    def test_work_branch_to_integration(self):
        repo = self.make()
        repo.git("switch", "-q", "-c", "fix/ism-3-login", "dev_v1")
        code, result = run_cli(repo.path, "pr", "--base", "dev_v1",
                               "--title", "fix(auth): handle expired sessions (ISM-3)")
        self.assertEqual(code, 0, result)

    def test_bad_title_and_missing_ticket(self):
        repo = self.make()
        code, result = run_cli(repo.path, "pr", "--base", "dev_v1", "--head", "fix/ism-3-login",
                               "--title", "Fixed stuff")
        self.assertEqual(codes(result, "WARNING"), {"GWG071", "GWG072"})

    def test_release_to_production_current_policy(self):
        repo = self.make()
        code, result = run_cli(repo.path, "pr", "--base", "main", "--head", "dev_v1")
        self.assertEqual(code, 2, "dev_v1 must go through develop")
        code, result = run_cli(repo.path, "pr", "--base", "main", "--head", "develop")
        self.assertEqual(code, 0, result)
        self.assertIn("GWG074", codes(result, "INFO"))

    def test_release_to_production_target_policy(self):
        repo = self.make(branches=("dev",))
        code, result = run_cli(repo.path, "pr", "--base", "main", "--head", "dev", policy="target")
        self.assertEqual(code, 0, result)
        code, result = run_cli(repo.path, "pr", "--base", "main", "--head", "feature/user-dashboard",
                               "--title", "feat(ui): dashboard (ISM-4)", policy="target")
        self.assertEqual(code, 2)
        self.assertIn("GWG070", codes(result, "BLOCKING"))

    def test_hotfix_to_main_is_allowed(self):
        repo = self.make()
        code, result = run_cli(repo.path, "pr", "--base", "main", "--head", "hotfix/ism-9-crash",
                               "--title", "fix(api): stop the crash (ISM-9)")
        self.assertEqual(code, 0, result)

    def test_github_metadata_is_reported_not_assumed(self):
        findings = guardian.github_pr_findings({"reviewDecision": "REVIEW_REQUIRED",
                                                "statusCheckRollup": [{"name": "Java", "conclusion": "FAILURE"}],
                                                "mergeStateStatus": "BEHIND"})
        self.assertEqual({f.code for f in findings}, {"GWG075", "GWG073", "GWG077"})


class Hook(Base):
    def setUp(self):
        self.repo = self.make()
        self.repo.git("switch", "-q", "-c", "feat/ism-5-work", "dev_v1")

    def test_read_only_commands_pass_silently(self):
        for cmd in ("git status", "git log --oneline -5", "git diff --check", "ls -la", "git stash list",
                    "git push --dry-run origin HEAD:main", "git add --dry-run ."):
            self.assertIsNone(hook(self.repo.path, cmd), cmd)

    def test_push_to_protected_branches_is_denied(self):
        for cmd in ("git push origin main", "git push origin HEAD:main", "git push origin +feat:dev_v1",
                    "cd . && git push origin develop", "git -C . push origin refs/heads/main",
                    "bash -c 'git push origin main'", "git push --all origin"):
            self.assertEqual(decision(hook(self.repo.path, cmd)), "deny", cmd)

    def test_implicit_push_from_main_is_denied(self):
        self.repo.git("switch", "-q", "main")
        self.assertEqual(decision(hook(self.repo.path, "git push")), "deny")

    def test_work_branch_push_is_allowed(self):
        self.assertIsNone(hook(self.repo.path, "git push -u origin feat/ism-5-work"))
        self.assertIsNone(hook(self.repo.path, "git push origin feat/ism-5-work 2>&1 | tail -3"))
        self.assertIsNone(hook(self.repo.path, "git push origin feat/ism-5-work > /tmp/log 2>/dev/null"))
        self.assertEqual(decision(hook(self.repo.path, "git push origin main 2>&1")), "deny")

    def test_force_push_needs_approval(self):
        self.assertEqual(decision(hook(self.repo.path, "git push --force-with-lease origin feat/ism-5-work")), "ask")
        self.assertEqual(decision(hook(self.repo.path, "git push -f origin main")), "deny")

    def test_git_add_all_is_denied(self):
        for cmd in ("git add .", "git add -A", "git add --all", "git add -- .", "git add src && git add ."):
            self.assertEqual(decision(hook(self.repo.path, cmd)), "deny", cmd)
        self.assertIsNone(hook(self.repo.path, "git add README.md src/app.py"))

    def test_commit_on_main_is_denied_with_recovery(self):
        self.repo.git("switch", "-q", "main")
        result = hook(self.repo.path, 'git commit -m "fix: quick"')
        self.assertEqual(decision(result), "deny")
        self.assertIn("git switch -c", result["hookSpecificOutput"]["permissionDecisionReason"])

    def test_protected_exception_needs_confirmation(self):
        self.repo.git("switch", "-q", "dev_v1")
        result = hook(self.repo.path, 'git commit -m "x"', env={"GIT_GUARDIAN_ALLOW_PROTECTED": "1"})
        self.assertEqual(decision(result), "ask")
        self.repo.git("switch", "-q", "main")
        result = hook(self.repo.path, 'git commit -m "x"', env={"GIT_GUARDIAN_ALLOW_PROTECTED": "1"})
        self.assertEqual(decision(result), "deny", "production never gets the exception")

    def test_commit_with_staged_secret_is_denied(self):
        (self.repo.path / ".env").write_text("K=dummy")
        self.repo.git("add", "--", ".env")
        self.assertEqual(decision(hook(self.repo.path, 'git commit -m "feat(x): y"')), "deny")

    def test_commit_on_badly_named_branch_warns(self):
        self.repo.git("switch", "-q", "-c", "ma-feature")
        result = hook(self.repo.path, 'git commit -m "feat(x): y"')
        self.assertIsNone(decision(result))
        self.assertIn("GWG030", result["systemMessage"])

    def test_destructive_commands_need_approval(self):
        (self.repo.path / "README.md").write_text("local change")
        for cmd in ("git reset --hard", "git clean -fd", "git checkout -- README.md", "git checkout README.md",
                    "git restore README.md", "git stash", "git stash drop", "git branch -D old",
                    "git switch --discard-changes dev_v1", "git rebase dev_v1", "git push origin :old-branch"):
            self.repo.git("push", "-q", "origin", "feat/ism-5-work")  # published: rebase needs approval
            self.assertEqual(decision(hook(self.repo.path, cmd)), "ask", cmd)
        self.assertEqual((self.repo.path / "README.md").read_text(), "local change", "hook never runs commands")

    def test_rename_of_published_branch_needs_approval(self):
        self.repo.git("push", "-q", "-u", "origin", "feat/ism-5-work")
        self.assertEqual(decision(hook(self.repo.path, "git branch -m feat/ism-5-renamed")), "ask")
        self.assertEqual(decision(hook(self.repo.path, "git branch -m dev_v1 dev")), "deny")

    def test_merge_into_main_is_denied(self):
        self.repo.git("switch", "-q", "main")
        self.assertEqual(decision(hook(self.repo.path, "git merge dev_v1")), "deny")

    def test_gh_commands(self):
        self.assertEqual(decision(hook(self.repo.path, "gh pr merge 12 --squash")), "deny")
        self.assertEqual(decision(hook(self.repo.path, "gh workflow run deploy.yml -f environment=prod")), "deny")
        self.assertEqual(decision(hook(self.repo.path,
                                       'gh pr create --base main --title "feat(x): y (ISM-5)"')), "deny")
        result = hook(self.repo.path, 'gh pr create --base dev_v1 --title "feat(x): y (ISM-5)" --body "Fixes ISM-5"')
        self.assertIsNone(result)
        result = hook(self.repo.path, 'gh pr create --base dev_v1 --title "update"')
        self.assertIn("GWG071", result["systemMessage"])

    def test_target_policy_protects_dev(self):
        self.assertEqual(decision(hook(self.repo.path, "git push origin dev", policy="target")), "deny")
        self.assertIsNone(decision(hook(self.repo.path, "git push origin dev")), "dev is not protected today")

    def test_heredoc_and_multiline_commands(self):
        cmd = "git commit -m \"$(cat <<'EOF'\nfeat(x): y\n\ngit push origin main\nEOF\n)\""
        self.assertIsNone(decision(hook(self.repo.path, cmd)), "text inside a message is not a command")
        self.assertEqual(decision(hook(self.repo.path, "git status\ngit push origin main")), "deny")

    def test_compound_wrapped_and_nested_commands(self):
        for cmd in ("FOO=1 git push origin main", "env -u X FOO=1 git push origin main",
                    "sudo -u dev git push origin main", "timeout 30 git push origin main",
                    "bash -lc 'git push origin main'", 'sh -ec "git push origin main"',
                    "git status && gh pr merge 209", "true; (git push origin main)",
                    'echo "$(git push origin main)"', "echo `gh pr merge 1`",
                    "eval 'git push origin main'", "cat <<EOF\n$(gh pr merge 1)\nEOF"):
            self.assertEqual(decision(hook(self.repo.path, cmd)), "deny", cmd)

    def test_heredoc_bodies_are_data(self):
        for cmd in ("cat > /tmp/x.md <<'EOF'\n- [ ] `git status && gh pr merge 209`\nEOF",
                    "cat <<EOF\ngit push origin main\nEOF\necho done",
                    "cat <<-EOF\n\tgh pr merge 1\n\tEOF"):
            self.assertIsNone(decision(hook(self.repo.path, cmd)), cmd)
        self.assertEqual(decision(hook(self.repo.path, "cat <<'EOF'\nx\nEOF\ngit push origin main")), "deny")

    def test_cd_changes_the_repository_checked(self):
        self.repo.git("switch", "-q", "dev_v1")
        with tempfile.TemporaryDirectory() as elsewhere:
            self.assertEqual(decision(hook(elsewhere, f"cd {self.repo.path} && git commit -m x")), "deny")
            self.assertIsNone(hook(self.repo.path, f"cd {elsewhere} && git commit -m x"),
                              "outside a repository git fails by itself: nothing to check")

    def test_unbalanced_quotes_warn_and_still_check(self):
        result = hook(self.repo.path, "git status 'oops")
        self.assertIsNone(decision(result))
        self.assertIn("GWG080", result["systemMessage"])
        self.assertEqual(decision(hook(self.repo.path, "git push origin main 'oops")), "deny")

    def test_unrelated_commands_take_the_fast_path(self):
        for cmd in ("ls -la", "python3 -m pytest -q", "cat .github/workflows/ci.yml", "npm run build",
                    "grep -rn digit src",
                    'python3 .claude/skills/feature-retrospective/scripts/retro.py upsert --id GH-1 '
                    '--field "Decisions=never git push origin main"'):
            self.assertIsNone(hook(self.repo.path, cmd), cmd)

    def test_broken_policy_fails_open_visibly(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push origin main"},
                              "cwd": str(self.repo.path)}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "policy.json"
            bad.write_text("{not json")
            for config in (bad, Path(tmp) / "missing.json"):
                proc = subprocess.run([sys.executable, str(SCRIPT), "--config", str(config), "hook"],
                                      input=payload, stdout=subprocess.PIPE, env=GIT_ENV)
                self.assertEqual(proc.returncode, 0)
                out = json.loads(proc.stdout)
                self.assertIn("NOT checking", out["systemMessage"])
                self.assertIsNone(decision(out), "a broken guardian must not block every command")

    def test_branch_tracking_its_base_is_not_published(self):
        self.repo.git("switch", "-q", "-c", "chore/no-ticket", "--track", "origin/dev_v1")
        git = guardian.Git(str(self.repo.path))
        self.assertFalse(guardian.is_published(git, "chore/no-ticket", "origin"))
        self.repo.git("push", "-q", "-u", "origin", "chore/no-ticket")
        self.assertTrue(guardian.is_published(git, "chore/no-ticket", "origin"))

    def test_disable_switch_and_bad_input(self):
        self.assertIsNone(hook(self.repo.path, "git push origin main", env={"GIT_GUARDIAN_DISABLE": "1"}))
        proc = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=b"not json",
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
        self.assertEqual(proc.returncode, 0, "the hook fails open")

    def test_session_start_is_quiet_when_clean(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo.path), "session-start"],
                              stdout=subprocess.PIPE, env=GIT_ENV)
        self.assertEqual(proc.stdout.strip(), b"")
        self.repo.git("switch", "-q", "main")
        (self.repo.path / "README.md").write_text("edit on main")
        proc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo.path), "session-start"],
                              stdout=subprocess.PIPE, env=GIT_ENV)
        context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("BLOCKING", context)


if __name__ == "__main__":
    unittest.main()


class SettingsIntegration(unittest.TestCase):
    """Runs the hook commands exactly as .claude/settings.json declares them, through sh."""

    ROOT = Path(__file__).resolve().parents[4]

    def setUp(self):
        self.settings = json.loads((self.ROOT / ".claude" / "settings.json").read_text())
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def command(self, event):
        hooks = [h for group in self.settings["hooks"][event] for h in group["hooks"]]
        return [h["command"] for h in hooks]

    def run_hook(self, command, payload, path=None):
        env = dict(GIT_ENV, CLAUDE_PROJECT_DIR=str(self.ROOT))
        if path is not None:
            env["PATH"] = path
        proc = subprocess.run(["/bin/sh", "-c", command], input=json.dumps(payload).encode(),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout.decode().strip()
        return json.loads(out) if out else None

    def test_one_bash_hook_without_filter(self):
        groups = self.settings["hooks"]["PreToolUse"]
        self.assertEqual([g["matcher"] for g in groups], ["Bash"])
        self.assertEqual(len(groups[0]["hooks"]), 1)
        self.assertNotIn("if", groups[0]["hooks"][0], "an 'if' filter misses bash -c and $(...)")

    def test_both_skills_are_wired(self):
        text = json.dumps(self.settings)
        self.assertIn("guardian.py", text)
        self.assertEqual(len(self.command("Stop")), 1)
        self.assertIn("retro.py", self.command("Stop")[0])
        self.assertEqual(len(self.command("SessionStart")), 2)

    def test_pre_tool_use_denies_through_the_real_command(self):
        (cmd,) = self.command("PreToolUse")
        for line in ("gh pr merge 209", "bash -c 'gh pr merge 1'", 'echo "$(gh pr merge 1)"', "ls\ngh pr merge 1"):
            out = self.run_hook(cmd, {"tool_name": "Bash", "tool_input": {"command": line}, "cwd": self.tmp.name})
            self.assertEqual(decision(out), "deny", line)
        self.assertIsNone(self.run_hook(cmd, {"tool_name": "Bash", "tool_input": {"command": "ls -la"},
                                              "cwd": self.tmp.name}))

    def test_missing_python_is_reported_not_silent(self):
        for event in ("PreToolUse", "Stop", "SessionStart"):
            for cmd in self.command(event):
                out = self.run_hook(cmd, {"tool_name": "Bash", "tool_input": {"command": "git push origin main"},
                                          "cwd": self.tmp.name, "session_id": "t"}, path="/nonexistent")
                self.assertIn("did not run", out["systemMessage"], cmd)
                self.assertIsNone(decision(out))
