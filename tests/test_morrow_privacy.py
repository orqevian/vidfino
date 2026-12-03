"""User-facing privacy promises of the personal build."""
from pathlib import Path

import pytest

from app.bootstrap_list import fetchBytes
from app.sources import (
    Repo, fetchJson, fetchLatestRelease, fetchPypiFile, fetchPypiReleases,
    fetchRawFile, fetchReleaseAsset, probeDownloadUrl,
)


@pytest.mark.parametrize("operation", [
    lambda: fetchLatestRelease(Repo("XiaoYouChR/Ghost-Downloader-3")),
    lambda: fetchJson(Repo("XiaoYouChR/Ghost-Downloader-3"), "main", "versions.json"),
    lambda: fetchPypiReleases("yt-dlp"),
    lambda: fetchPypiFile("https://files.pythonhosted.org/example.whl", Path("never-created.whl")),
    lambda: fetchBytes("https://trackerslist.com/best.txt"),
])
async def test_refuse_vendor_and_subscription_downloads(operation):
    with pytest.raises(PermissionError, match="VidFino"):
        await operation()


def test_keep_huggingface_direct_even_with_saved_mirror():
    from huggingface_pack.config import huggingFaceConfig, selectedMirrorSite
    old = huggingFaceConfig.selectedSite.value
    try:
        huggingFaceConfig.selectedSite.value = "https://hf-mirror.com"
        assert selectedMirrorSite() == ""
    finally:
        huggingFaceConfig.selectedSite.value = old


def test_do_not_route_github_downloads_to_proxy(engine):
    from github_pack.config import githubConfig
    from github_pack.pack import GitHubPack, GitHubParser
    from app.models.task import TaskOptions
    old = githubConfig.enabled.value
    try:
        githubConfig.enabled.value = True
        parser = GitHubParser(GitHubPack(None))
        assert not parser.match(TaskOptions(url="https://github.com/example/repo/releases/download/v1/file.zip"))
    finally:
        githubConfig.enabled.value = old


def test_manual_update_is_disabled(engine):
    from app.services.update_service import UpdateService
    service = UpdateService(engine.coroutineRunner)
    service.check()
    service.download("app")
    assert service.infoById("app") is None
    assert not service.canSelfUpdate()
    assert not service.apply()
