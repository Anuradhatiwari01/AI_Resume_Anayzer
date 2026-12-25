"""How the Docker image starts: update the database tables, then serve.

One process, because loading the libraries twice took half a minute on the free server.
"""

import os

import uvicorn
from alembic import command
from alembic.config import Config

command.upgrade(Config("alembic.ini"), "head")
# No access log: it records visitor addresses, and the app logs each request itself.
uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), access_log=False)
