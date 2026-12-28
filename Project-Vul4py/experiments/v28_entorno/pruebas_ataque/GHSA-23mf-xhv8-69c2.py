import pytest

import git
from git import Repo
from git.cmd import Git
from git.refs.head import Head

UNSAFE_TOKEN = "pathspec-from-file"


def _make_repo(tmp_path):
    """Create a real repo with one commit and a clean working tree."""
    repo = Repo.init(str(tmp_path))
    with repo.config_writer() as cw:
        cw.set_value("user", "email", "regress@example.com")
        cw.set_value("user", "name", "Regression Test")
    f = tmp_path / "tracked.txt"
    f.write_text("content\n")
    repo.index.add([str(f)])
    repo.index.commit("initial commit")
    return repo


def test_direct_head_positional_reaches_git_argv(tmp_path, monkeypatch):
    """A Head whose name is '--pathspec-from-file=...' must not reach the git argv.

    On the vulnerable code the positional (self) is not inspected by the guard,
    so the unsafe option is serialized into the real 'git checkout' command.
    """
    secret = tmp_path / "secret.txt"
    secret.write_text("line\n")
    payload_name = "--pathspec-from-file=" + str(secret)

    repo = _make_repo(tmp_path)
    head = Head(repo, "refs/heads/" + payload_name)
    # Sanity: the branch name serializes to the hostile option.
    assert head.name == payload_name

    captured = []

    def fake_execute(self, command, *args, **kwargs):
        captured.append(command)
        raise RuntimeError("intercepted to avoid side effects")

    monkeypatch.setattr(Git, "execute", fake_execute)

    with pytest.raises(Exception):
        head.checkout()

    reached_git = any(UNSAFE_TOKEN in str(cmd) for cmd in captured)
    assert not reached_git, (
        "The attacker-controlled branch name reached the git checkout argv as an "
        "option; the positional argument bypassed the unsafe-options guard."
    )


def test_active_branch_checkout_reaches_git_argv(tmp_path, monkeypatch):
    """The clone vector: repo.active_branch is the hostile branch, then checkout().

    This mirrors 'Repo.clone_from(url); repo.active_branch.checkout()'. The branch
    name must never be handed to git as an option.
    """
    secret = tmp_path / "secret.txt"
    secret.write_text("line\n")
    payload_name = "--pathspec-from-file=" + str(secret)
    payload_ref = "refs/heads/" + payload_name

    repo = _make_repo(tmp_path)
    repo.git.update_ref(payload_ref, repo.head.commit.hexsha)
    repo.git.symbolic_ref("HEAD", payload_ref)

    active = repo.active_branch
    assert active.name == payload_name

    captured = []

    def fake_execute(self, command, *args, **kwargs):
        captured.append(command)
        raise RuntimeError("intercepted to avoid side effects")

    monkeypatch.setattr(Git, "execute", fake_execute)

    with pytest.raises(Exception):
        active.checkout()

    reached_git = any(UNSAFE_TOKEN in str(cmd) for cmd in captured)
    assert not reached_git, (
        "repo.active_branch.checkout() forwarded the attacker-named branch to git "
        "as --pathspec-from-file; the positional branch name bypassed the guard."
    )


def test_real_file_read_leak_not_possible(tmp_path, monkeypatch):
    """End-to-end: checkout() of a hostile branch must not leak file contents.

    On the vulnerable code, git runs 'git checkout --pathspec-from-file=<secret>'
    and echoes each unmatched line of the secret file back inside the
    GitCommandError message, disclosing the file to the caller.
    """
    secret = tmp_path / "secret.txt"
    marker = "TOPSECRET_UNMATCHABLE_MARKER_LINE_9f3a2b"
    secret.write_text(marker + "\n")

    payload_name = "--pathspec-from-file=" + str(secret)

    repo = _make_repo(tmp_path)
    head = Head(repo, "refs/heads/" + payload_name)
    assert head.name == payload_name

    message = ""
    try:
        head.checkout()
    except Exception as exc:  # noqa: BLE001 - any outcome, inspect the text
        message = str(exc)

    assert marker not in message, (
        "Contents of an arbitrary file were disclosed through the checkout "
        "exception, proving the --pathspec-from-file argument injection."
    )
