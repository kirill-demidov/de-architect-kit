"""Local run with a fake user. Listens on this computer only and is not copied into the image.

    python dev_server.py                          # admin@example.com
    DEV_USER=analyst@example.com python dev_server.py
"""

import os

import uvicorn

from portal_host.app import build_app

if __name__ == "__main__":
    user = os.environ.get("DEV_USER", "admin@example.com").lower()
    print(f"signed in as {user}")
    uvicorn.run(build_app(lambda headers: user), host="127.0.0.1", port=int(os.environ.get("PORT", "8080")))
