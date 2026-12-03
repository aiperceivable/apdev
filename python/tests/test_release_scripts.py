"""Tests for release.sh tag prefix and GitHub release title resolution."""

from __future__ import annotations

import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PYTHON_SCRIPT = Path(__file__).resolve().parents[1] / "src" / "apdev" / "release.sh"
TS_SCRIPT = REPO_ROOT / "typescript" / "release.sh"
RUST_SCRIPT = REPO_ROOT / "rust" / "release.sh"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def _init_git_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=root, check=True)
    subprocess.run(
        ["git", "remote", "add", "origin", "https://github.com/example/demo.git"],
        cwd=root,
        check=True,
    )


def _write_manifest(
    pkg_dir: Path, lang: str, name: str, version: str, tag_prefix: str = ""
) -> None:
    pkg_dir.mkdir(parents=True, exist_ok=True)
    if lang == "python":
        extra = f'\n[tool.apdev]\ntag_prefix = "{tag_prefix}"\n' if tag_prefix else ""
        (pkg_dir / "pyproject.toml").write_text(
            textwrap.dedent(
                f"""\
                [project]
                name = "{name}"
                version = "{version}"
                """
            )
            + extra,
            encoding="utf-8",
        )
    elif lang == "typescript":
        data: dict[str, object] = {"name": name, "version": version}
        if tag_prefix:
            data["apdev"] = {"tag_prefix": tag_prefix}
        (pkg_dir / "package.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    elif lang == "rust":
        extra = f'\n[package.metadata.apdev]\ntag_prefix = "{tag_prefix}"\n' if tag_prefix else ""
        (pkg_dir / "Cargo.toml").write_text(
            textwrap.dedent(
                f"""\
                [package]
                name = "{name}"
                version = "{version}"
                """
            )
            + extra,
            encoding="utf-8",
        )
    else:
        raise ValueError(f"Unsupported lang: {lang}")


def _run_banner(script: Path, cwd: Path, extra_env: dict[str, str] | None = None) -> str:
    env = {**os.environ}
    env.pop("TAG_PREFIX", None)
    env.pop("RELEASE_TITLE", None)
    env.pop("PROJECT_NAME", None)
    env.pop("GITHUB_REPO", None)
    env.pop("GITHUB_ACCOUNT", None)
    if extra_env:
        env.update(extra_env)

    result = subprocess.run(
        ["bash", str(script)],
        input="0\n",
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    return _strip_ansi(result.stdout)


@pytest.mark.parametrize(
    ("lang", "script", "rel_dir", "pkg_name", "version", "expected_tag", "expected_title"),
    [
        # Single-package root repos (apflow, apexe)
        (
            "python",
            PYTHON_SCRIPT,
            "",
            "apflow",
            "0.24.3",
            "python/v0.24.3",
            "apflow (Python) v0.24.3",
        ),
        (
            "typescript",
            TS_SCRIPT,
            "",
            "apflow-js",
            "0.2.0",
            "typescript/v0.2.0",
            "apflow-js (TypeScript) v0.2.0",
        ),
        ("rust", RUST_SCRIPT, "", "apexe", "0.16.0", "rust/v0.16.0", "apexe (Rust) v0.16.0"),
        # Single-product multi-language monorepo (apcore, apdev)
        (
            "python",
            PYTHON_SCRIPT,
            "python",
            "apcore",
            "0.34.0",
            "python/v0.34.0",
            "apcore (Python) v0.34.0",
        ),
        (
            "typescript",
            TS_SCRIPT,
            "typescript",
            "apcore-js",
            "0.34.0",
            "typescript/v0.34.0",
            "apcore-js (TypeScript) v0.34.0",
        ),
        ("rust", RUST_SCRIPT, "rust", "apcore", "0.34.0", "rust/v0.34.0", "apcore (Rust) v0.34.0"),
        # Multi-surface multi-language monorepo (apcore-surfaces)
        (
            "python",
            PYTHON_SCRIPT,
            "mcp/python",
            "apcore-mcp",
            "0.5.0",
            "mcp/python/v0.5.0",
            "apcore-mcp (Python) v0.5.0",
        ),
        (
            "typescript",
            TS_SCRIPT,
            "cli/typescript",
            "apcore-cli",
            "0.3.0",
            "cli/typescript/v0.3.0",
            "apcore-cli (TypeScript) v0.3.0",
        ),
        (
            "rust",
            RUST_SCRIPT,
            "a2a/rust",
            "apcore-a2a",
            "0.2.0",
            "a2a/rust/v0.2.0",
            "apcore-a2a (Rust) v0.2.0",
        ),
    ],
)
def test_release_script_auto_tag_and_title(
    tmp_path: Path,
    lang: str,
    script: Path,
    rel_dir: str,
    pkg_name: str,
    version: str,
    expected_tag: str,
    expected_title: str,
) -> None:
    if not script.is_file():
        pytest.skip(f"{script} not present")
    if lang == "typescript" and shutil.which("node") is None:
        pytest.skip("node not available on PATH")

    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / rel_dir if rel_dir else tmp_path
    _write_manifest(pkg_dir, lang, pkg_name, version)

    out = _run_banner(script, pkg_dir)
    assert f"Tag:         {expected_tag}" in out
    assert f"Release:     {expected_title}" in out


@pytest.mark.parametrize(
    ("lang", "script"),
    [
        ("python", PYTHON_SCRIPT),
        ("typescript", TS_SCRIPT),
        ("rust", RUST_SCRIPT),
    ],
)
def test_release_script_config_and_env_overrides(tmp_path: Path, lang: str, script: Path) -> None:
    if not script.is_file():
        pytest.skip(f"{script} not present")
    if lang == "typescript" and shutil.which("node") is None:
        pytest.skip("node not available on PATH")

    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "nested" / lang
    _write_manifest(pkg_dir, lang, "apcore-mcp", "1.2.3", tag_prefix="custom/prefix")

    out_cfg = _run_banner(script, pkg_dir)
    assert "Tag:         custom/prefix/v1.2.3" in out_cfg

    out_env = _run_banner(
        script,
        pkg_dir,
        extra_env={
            "TAG_PREFIX": "/env/prefix/",
            "RELEASE_TITLE": "Custom Release Title 1.2.3",
        },
    )
    assert "Tag:         env/prefix/v1.2.3" in out_env
    assert "Release:     Custom Release Title 1.2.3" in out_env

    out_bare = _run_banner(script, pkg_dir, extra_env={"TAG_PREFIX": ""})
    assert "Tag:         v1.2.3" in out_bare


@pytest.mark.parametrize(
    ("lang", "script", "menu_step", "rel_dir", "pkg_name", "expected_tag", "expected_title"),
    [
        (
            "python",
            PYTHON_SCRIPT,
            "7",
            "mcp/python",
            "apcore-mcp",
            "mcp/python/v0.5.0",
            "apcore-mcp (Python) v0.5.0",
        ),
        (
            "typescript",
            TS_SCRIPT,
            "7",
            "cli/typescript",
            "apcore-cli",
            "cli/typescript/v0.5.0",
            "apcore-cli (TypeScript) v0.5.0",
        ),
        (
            "rust",
            RUST_SCRIPT,
            "6",
            "a2a/rust",
            "apcore-a2a",
            "a2a/rust/v0.5.0",
            "apcore-a2a (Rust) v0.5.0",
        ),
    ],
)
def test_release_scripts_pass_title_to_gh_release_create(
    tmp_path: Path,
    lang: str,
    script: Path,
    menu_step: str,
    rel_dir: str,
    pkg_name: str,
    expected_tag: str,
    expected_title: str,
) -> None:
    if not script.is_file():
        pytest.skip(f"{script} not present")
    if lang == "typescript" and shutil.which("node") is None:
        pytest.skip("node not available on PATH")

    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / rel_dir
    _write_manifest(pkg_dir, lang, pkg_name, "0.5.0")

    gh_log = tmp_path / "gh.log"
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_gh = fake_bin / "gh"
    fake_gh.write_text(
        textwrap.dedent(
            f"""\
            #!/bin/bash
            if [ "$1" = "auth" ] && [ "$2" = "status" ]; then
                exit 0
            fi
            if [ "$1" = "release" ] && [ "$2" = "view" ]; then
                exit 1
            fi
            printf '%s\\n' "$@" > "{gh_log}"
            exit 0
            """
        ),
        encoding="utf-8",
    )
    fake_gh.chmod(0o755)

    env = {**os.environ, "PATH": f"{fake_bin}:{os.environ['PATH']}"}
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_TOKEN", None)
    env.pop("TAG_PREFIX", None)
    env.pop("RELEASE_TITLE", None)

    result = subprocess.run(
        ["bash", str(script)],
        input=f"{menu_step}\ny\n0\n",
        capture_output=True,
        text=True,
        cwd=pkg_dir,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    args = gh_log.read_text(encoding="utf-8").splitlines()
    assert args[:3] == ["release", "create", expected_tag]
    title_idx = args.index("--title")
    assert args[title_idx + 1] == expected_title


def _start_pypi_stub(
    available_paths: set[str],
    *,
    error_status: int = 404,
) -> tuple[http.server.HTTPServer, str]:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path in available_paths:
                body = b'{"info": {"version": "0.5.0"}}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(error_status)
                self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def _make_isolated_bin(tmp_path: Path, *, include_uvx: bool = False) -> tuple[Path, Path]:
    """Create a minimal PATH directory without pip or twine."""
    fake_bin = tmp_path / "isolated_bin"
    fake_bin.mkdir()
    for tool in (
        "awk",
        "basename",
        "bash",
        "cat",
        "cut",
        "dirname",
        "git",
        "grep",
        "head",
        "ls",
        "mkdir",
        "rm",
        "sed",
        "tail",
        "tr",
        "wc",
    ):
        found = shutil.which(tool)
        if found:
            (fake_bin / tool).symlink_to(found)

    # Provide python/python3 shims that work normally (including urllib)
    # while simulating an environment where twine is not installed.
    py_shim = textwrap.dedent(
        f"""\
        #!/bin/bash
        if [ "$1" = "-c" ] && [ "$2" = "import twine" ]; then
            exit 1
        fi
        exec "{sys.executable}" "$@"
        """
    )
    for name in ("python", "python3"):
        shim = fake_bin / name
        shim.write_text(py_shim, encoding="utf-8")
        shim.chmod(0o755)

    uvx_log = tmp_path / "uvx.log"
    if include_uvx:
        fake_uvx = fake_bin / "uvx"
        fake_uvx.write_text(
            textwrap.dedent(
                f"""\
                #!/bin/bash
                printf '%s\\n' "$@" > "{uvx_log}"
                exit 0
                """
            ),
            encoding="utf-8",
        )
        fake_uvx.chmod(0o755)

    return fake_bin, uvx_log


def test_python_release_checks_pypi_without_pip_and_uses_uvx_fallback(tmp_path: Path) -> None:
    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "python"
    _write_manifest(pkg_dir, "python", "apcore", "0.5.0")
    dist_dir = pkg_dir / "dist"
    dist_dir.mkdir()
    (dist_dir / "apcore-0.5.0-py3-none-any.whl").write_bytes(b"wheel")

    fake_bin, uvx_log = _make_isolated_bin(tmp_path, include_uvx=True)
    server, base_url = _start_pypi_stub(available_paths=set())
    try:
        env = {
            **os.environ,
            "PATH": str(fake_bin),
            "PYPI_API_BASE": base_url,
        }
        env.pop("PYPI_REPOSITORY", None)

        result = subprocess.run(
            ["bash", str(PYTHON_SCRIPT)],
            input="8\ny\n0\n",
            capture_output=True,
            text=True,
            cwd=pkg_dir,
            env=env,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    out = _strip_ansi(result.stdout)
    assert result.returncode == 0, result.stderr + out
    assert "pip not available" not in out
    assert "Version 0.5.0 not found on PyPI" in out
    assert "Successfully uploaded to PyPI" in out
    assert uvx_log.read_text(encoding="utf-8").splitlines() == [
        "--from",
        "twine>=6.1.0",
        "twine",
        "upload",
        "-r",
        "pypi",
        "dist/apcore-0.5.0-py3-none-any.whl",
    ]


def test_python_release_skips_upload_when_version_exists_on_pypi_without_pip(
    tmp_path: Path,
) -> None:
    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "python"
    _write_manifest(pkg_dir, "python", "apcore", "0.5.0")

    fake_bin, _ = _make_isolated_bin(tmp_path, include_uvx=False)
    server, base_url = _start_pypi_stub(available_paths={"/pypi/apcore/0.5.0/json"})
    try:
        env = {
            **os.environ,
            "PATH": str(fake_bin),
            "PYPI_API_BASE": base_url,
        }
        env.pop("PYPI_REPOSITORY", None)

        result = subprocess.run(
            ["bash", str(PYTHON_SCRIPT)],
            input="8\nn\n0\n",
            capture_output=True,
            text=True,
            cwd=pkg_dir,
            env=env,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    out = _strip_ansi(result.stdout)
    assert result.returncode == 0, result.stderr + out
    assert "Version 0.5.0 already exists on PyPI" in out
    assert "Skipped PyPI upload (version already exists)" in out


def test_python_release_reports_apdev_release_extra_when_twine_and_uvx_missing(
    tmp_path: Path,
) -> None:
    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "python"
    _write_manifest(pkg_dir, "python", "apcore", "0.5.0")

    fake_bin, _ = _make_isolated_bin(tmp_path, include_uvx=False)
    server, base_url = _start_pypi_stub(available_paths=set())
    try:
        env = {
            **os.environ,
            "PATH": str(fake_bin),
            "PYPI_API_BASE": base_url,
        }
        env.pop("PYPI_REPOSITORY", None)

        result = subprocess.run(
            ["bash", str(PYTHON_SCRIPT)],
            input="8\n0\n",
            capture_output=True,
            text=True,
            cwd=pkg_dir,
            env=env,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    out = _strip_ansi(result.stdout)
    assert result.returncode == 0, result.stderr + out
    assert "Error: twine not found" in out
    assert "apdev[release]" in out


def test_python_release_quotes_uvx_manual_upload_hint_when_skipped(tmp_path: Path) -> None:
    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "python"
    _write_manifest(pkg_dir, "python", "apcore", "0.5.0")

    fake_bin, _ = _make_isolated_bin(tmp_path, include_uvx=True)
    server, base_url = _start_pypi_stub(available_paths=set())
    try:
        env = {
            **os.environ,
            "PATH": str(fake_bin),
            "PYPI_API_BASE": base_url,
        }
        env.pop("PYPI_REPOSITORY", None)

        result = subprocess.run(
            ["bash", str(PYTHON_SCRIPT)],
            input="8\nn\n0\n",
            capture_output=True,
            text=True,
            cwd=pkg_dir,
            env=env,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    out = _strip_ansi(result.stdout)
    assert result.returncode == 0, result.stderr + out
    assert "Upload manually with: uvx --from 'twine>=6.1.0' twine upload -r pypi dist/*" in out


def test_python_release_summary_reports_unable_to_verify_on_pypi_error(tmp_path: Path) -> None:
    _init_git_repo(tmp_path)
    pkg_dir = tmp_path / "python"
    _write_manifest(pkg_dir, "python", "apcore", "0.5.0")

    fake_bin, _ = _make_isolated_bin(tmp_path, include_uvx=False)
    # A fake pip on PATH must NOT override an unverifiable JSON API response.
    fake_pip = fake_bin / "pip"
    fake_pip.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
    fake_pip.chmod(0o755)

    server, base_url = _start_pypi_stub(available_paths=set(), error_status=503)
    try:
        env = {
            **os.environ,
            "PATH": str(fake_bin),
            "PYPI_API_BASE": base_url,
        }
        env.pop("PYPI_REPOSITORY", None)

        result = subprocess.run(
            ["bash", str(PYTHON_SCRIPT)],
            input="9\n0\n",
            capture_output=True,
            text=True,
            cwd=pkg_dir,
            env=env,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    out = _strip_ansi(result.stdout)
    assert result.returncode == 0, result.stderr + out
    assert "PyPI: Unable to verify" in out
    assert "PyPI: Not uploaded yet" not in out
