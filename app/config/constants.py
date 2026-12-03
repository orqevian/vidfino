import json
from pathlib import Path
import sys

productPath = (Path(sys.executable).resolve().parent if "__compiled__" in globals()
               else Path(__file__).resolve().parents[2]) / "product.json"
product = json.loads(productPath.read_text(encoding="utf-8"))
YEAR = 2026
AUTHOR = "XiaoYouChR"
VERSION = product["engineVersion"]
MORROW_VERSION = product["version"]
BUILD_VERSION = MORROW_VERSION
DESKTOP_ID = "com.morrow.fetch"
DESKTOP_OBJECT_PATH = "/" + DESKTOP_ID.replace(".", "/")
LATEST_EXTENSION_VERSION = product["extensionVersion"]
APP_NAME = product["name"]
WEBSITE_URL = product["website"]
SOURCE_REPO_URL = product["source"]
from app.config.paths import EXECUTABLE_DIR
LOCAL_GUIDE_URL = (EXECUTABLE_DIR.resolve() / "Morrow-Fetch-Guide.html").as_uri()
LICENSES_URL = (EXECUTABLE_DIR.resolve() / "LICENSES.html").as_uri()
AUTHOR_URL = DONATE_URL = FEEDBACK_URL = LOCAL_GUIDE_URL
