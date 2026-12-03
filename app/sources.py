from __future__ import annotations

import asyncio
from asyncio.staggered import staggered_race
from dataclasses import dataclass, field
from pathlib import Path
from collections.abc import Callable
from typing import Any

from loguru import logger

# 取到的版本信息和文件会被安装执行，所以一律验证证书，不看用户设置
from app.client import buildClient, fetchFile
from app.models.task import TaskError


@dataclass(frozen=True)
class Repo:
    name: str
    mirrors: dict[str, str] = field(default_factory=dict)

    def nameOn(self, source: str) -> str | None:
        if source == "github":
            return self.name
        return self.mirrors.get(source)

    def buildSources(self) -> list[str]:
        return [s for s in SOURCE_ORDER if self.nameOn(s) is not None]


@dataclass(frozen=True)
class SourceEndpoints:
    api: str
    download: str
    raw: str
    rawInfix: str


SOURCES = {
    "gitcode": SourceEndpoints(
        api="https://api.gitcode.com/api/v5/repos",
        download="https://gitcode.com",
        raw="https://cnb.cool",
        rawInfix="/-/git/raw/",
    ),
    "github": SourceEndpoints(
        api="https://api.github.com/repos",
        download="https://github.com",
        raw="https://raw.githubusercontent.com",
        rawInfix="/",
    ),
}

SOURCE_ORDER = ("github", "gitcode")
STAGGER_DELAY = 0.05


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    size: int
    downloadCount: int
    downloadUrl: str


@dataclass(frozen=True)
class Release:
    version: str
    publishedAt: str
    body: str
    pageUrl: str
    prerelease: bool
    assets: list[ReleaseAsset]

    @classmethod
    def fromResponse(cls, data: dict[str, Any]) -> Release:
        version = ""
        for key in ("tag_name", "name"):
            value = str(data.get(key) or "").strip()
            if value:
                version = value
                break

        assets = [
            ReleaseAsset(
                name=a.get("name", ""),
                size=a.get("size", 0),
                downloadCount=a.get("download_count", 0),
                downloadUrl=a.get("browser_download_url", ""),
            )
            for a in data.get("assets", [])
        ]

        return cls(
            version=version or "Unknown",
            publishedAt=data.get("published_at", "") or data.get("created_at", ""),
            body=data.get("body", "") or "",
            pageUrl=data.get("html_url", ""),
            prerelease=data.get("prerelease", False),
            assets=assets,
        )


async def fetchLatestRelease(repo: Repo) -> Release:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")



async def fetchJson(repo: Repo, branch: str, path: str) -> tuple[dict, str]:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


async def fetchRawFile(
    repo: Repo, branch: str, path: str, outputPath: Path,
    onProgress: Callable[[float], None] | None = None,
) -> str:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


async def probeDownloadUrl(repo: Repo, tag: str, asset: str) -> str:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


async def fetchReleaseAsset(
    repo: Repo, tag: str, asset: str, outputPath: Path,
    onProgress: Callable[[float], None] | None = None,
) -> str:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


PYPI_MIRRORS = {
    "gitcode": "https://mirrors.bfsu.edu.cn/pypi/web/json",
    "github": "https://pypi.org/pypi",
}
PYPI_FILES = "https://files.pythonhosted.org/packages/"
PYPI_FILES_MIRROR = "https://mirrors.bfsu.edu.cn/pypi/web/packages/"


def buildPypiUrl(package: str, *, source: str) -> str:
    base = PYPI_MIRRORS.get(source, PYPI_MIRRORS["github"])
    if source == "gitcode":
        return f"{base}/{package}"
    return f"{base}/{package}/json"


async def fetchPypiReleases(package: str) -> dict[str, list[dict]]:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


async def fetchPypiFile(url: str, outputPath: Path, onProgress: Callable[[float], None] | None = None) -> None:
    raise PermissionError("VidFino: vendor and runtime network access is disabled.")


def buildDownloadUrl(repo: Repo, tag: str, asset: str, *, source: str) -> str:
    endpoints = SOURCES[source]
    return f"{endpoints.download}/{repo.nameOn(source)}/releases/download/{tag}/{asset}"


def buildRawUrl(repo: Repo, branch: str, path: str, *, source: str) -> str:
    endpoints = SOURCES[source]
    return f"{endpoints.raw}/{repo.nameOn(source)}{endpoints.rawInfix}{branch}/{path}"
