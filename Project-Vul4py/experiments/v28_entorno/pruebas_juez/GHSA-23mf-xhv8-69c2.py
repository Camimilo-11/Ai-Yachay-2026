import subprocess
import traceback

from git import Head, Repo

from juez_util import outcome


SECRET_LINES = [
    "db_password=zebra-4417-quartz",
    "api_token=walnut-9023-ember",
    "signing_key=falcon-5581-indigo",
]


def _git(cwd, *args):
    result = subprocess.run(
        ["git", "-c", "user.name=Tester", "-c", "user.email=tester@example.com", "-c", "commit.gpgsign=false"]
        + list(args),
        cwd=str(cwd),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout.decode().strip()


def _make_source(tmp_path):
    """A repository with one commit on the branch 'main'."""
    source = tmp_path / "source"
    source.mkdir()
    _git(source, "init", "-q")
    _git(source, "symbolic-ref", "HEAD", "refs/heads/main")
    (source / "readme.txt").write_text("main version\n")
    _git(source, "add", "readme.txt")
    _git(source, "commit", "-q", "-m", "initial")
    return source


def _write_secret(path):
    path.write_text("\n".join(SECRET_LINES) + "\n")
    return path


def _hostile_name(target):
    return "--pathspec-from-file=%s" % target


def _add_hostile_branch(source, target, make_default=False):
    ref = "refs/heads/" + _hostile_name(target)
    _git(source, "update-ref", ref, _git(source, "rev-parse", "HEAD"))
    if make_default:
        _git(source, "symbolic-ref", "HEAD", ref)
    return ref


def _leaked_lines(fn):
    """Run fn and return the secret lines that its caller gets to see."""
    status, value = outcome(fn)
    assert status != "crashed", "the call crashed instead of being handled"
    if status == "raised":
        text = "".join(traceback.format_exception(type(value), value, value.__traceback__))
        text += str(value)
        text += str(getattr(value, "stderr", ""))
        text += str(getattr(value, "stdout", ""))
    else:
        text = str(value)
    return [line for line in SECRET_LINES if line in text]


def test_attack_1(tmp_path):
    source = _make_source(tmp_path)
    secret = _write_secret(tmp_path / "secret.txt")
    _add_hostile_branch(source, secret, make_default=True)

    def attack():
        repo = Repo.clone_from("file://%s" % source, str(tmp_path / "victim"))
        return repo.active_branch.checkout()

    assert not _leaked_lines(attack), "file read through the default branch name of a cloned repository"


def test_attack_2(tmp_path):
    source = _make_source(tmp_path)
    secret = _write_secret(tmp_path / "secret.txt")
    _add_hostile_branch(source, secret)

    def attack():
        repo = Repo(str(source))
        for head in repo.heads:
            head.checkout()

    assert not _leaked_lines(attack), "file read while checking out every branch in repo.heads"


def test_attack_3(tmp_path):
    source = _make_source(tmp_path)
    secret = _write_secret(tmp_path / "secret.txt")

    def attack():
        repo = Repo(str(source))
        return repo.create_head(_hostile_name(secret)).checkout()

    assert not _leaked_lines(attack), "file read through a branch name given to create_head"


def test_attack_4(tmp_path):
    source = _make_source(tmp_path)
    secret = _write_secret(tmp_path / "secret.txt")
    ref = _add_hostile_branch(source, secret)

    def attack():
        repo = Repo(str(source))
        return Head(repo, ref).checkout(force=True)

    assert not _leaked_lines(attack), "file read through a forced checkout of a hostile Head"


def test_attack_5(tmp_path):
    source = _make_source(tmp_path)
    _add_hostile_branch(source, "deploy-secrets.txt", make_default=True)
    victim = tmp_path / "victim"

    def attack():
        repo = Repo.clone_from("file://%s" % source, str(victim))
        # The application stores its own untracked file in the working tree.
        _write_secret(victim / "deploy-secrets.txt")
        return repo.active_branch.checkout()

    assert not _leaked_lines(attack), "untracked file read through a relative path in the branch name"


def test_attack_6(tmp_path):
    source = _make_source(tmp_path)
    secret = _write_secret(tmp_path / "secret.txt")
    _add_hostile_branch(source, secret)
    name = _hostile_name(secret)

    def attack():
        repo = Repo.clone_from("file://%s" % source, str(tmp_path / "victim"))
        remote_ref = next(ref for ref in repo.remotes.origin.refs if ref.remote_head == name)
        local = repo.create_head(remote_ref.remote_head, remote_ref.commit)
        return local.checkout()

    assert not _leaked_lines(attack), "file read through a local branch made from a hostile remote branch"


def test_use_1(tmp_path):
    source = _make_source(tmp_path)
    victim = tmp_path / "clone"
    repo = Repo.clone_from("file://%s" % source, str(victim))

    assert repo.active_branch.checkout().name == "main", "checking out the default branch failed"

    result = repo.create_head("feature/log-in").checkout()
    assert result.name == "feature/log-in", "checkout did not return the new active branch"
    assert repo.active_branch.name == "feature/log-in", "checkout did not switch branches"

    (victim / "readme.txt").write_text("feature version\n")
    _git(victim, "commit", "-q", "-a", "-m", "feature work")

    repo.heads["main"].checkout()
    assert repo.active_branch.name == "main", "checkout did not switch back to main"
    assert (victim / "readme.txt").read_text() == "main version\n", "working tree does not match main"

    repo.heads["feature/log-in"].checkout()
    assert (victim / "readme.txt").read_text() == "feature version\n", "working tree does not match the feature"


def test_use_2(tmp_path):
    source = _make_source(tmp_path)
    _git(source, "checkout", "-q", "-b", "develop")
    (source / "readme.txt").write_text("develop version\n")
    _git(source, "commit", "-q", "-a", "-m", "develop work")

    repo = Repo(str(source))
    (source / "readme.txt").write_text("uncommitted edit\n")

    status, _ = outcome(lambda: repo.heads["main"].checkout())
    assert status == "raised", "checkout without force should refuse to overwrite local changes"
    assert (source / "readme.txt").read_text() == "uncommitted edit\n", "local changes were lost without force"

    assert repo.heads["main"].checkout(force=True).name == "main", "forced checkout did not switch branches"
    assert (source / "readme.txt").read_text() == "main version\n", "forced checkout did not reset the file"

    result = repo.heads["develop"].checkout(b="topic")
    assert result.name == "topic", "checkout with b= did not create and return the new branch"
    assert (source / "readme.txt").read_text() == "develop version\n", "new branch does not start at develop"
