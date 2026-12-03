YEAR = 2026
AUTHOR = "XiaoYouChR"
VERSION = "4.6.2"
MORROW_VERSION = "1.1.3"
BUILD_VERSION = MORROW_VERSION
DESKTOP_ID = "com.morrow.fetch"
DESKTOP_OBJECT_PATH = "/" + DESKTOP_ID.replace(".", "/")
LATEST_EXTENSION_VERSION = "1.0.0"
APP_NAME = "VidFino"
WEBSITE_URL = "https://vidfino.com"
SOURCE_REPO_URL = "https://github.com/orqevian/vidfino"
from app.config.paths import EXECUTABLE_DIR
LOCAL_GUIDE_URL = (EXECUTABLE_DIR.resolve() / "Morrow-Fetch-Guide.html").as_uri()
LICENSES_URL = (EXECUTABLE_DIR.resolve() / "LICENSES.html").as_uri()
AUTHOR_URL = DONATE_URL = FEEDBACK_URL = LOCAL_GUIDE_URL
