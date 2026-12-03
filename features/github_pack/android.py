from http_pack.android import editFields

UI_CLASS = "com.morrow.fetch.features.github_pack.GitHubUi"


def proxySiteList() -> list[str]:
    from .config import GITHUB_PROXY_SITES
    return list(GITHUB_PROXY_SITES)


async def probeSites() -> dict[str, int]:
    from .probe import probeProxyLatencies
    return await probeProxyLatencies()
