from alembic import context

from app.config import Settings
from app.db import make_engine
from app.db.models import Base

# Tests pass their own address; otherwise DATABASE_URL is used.
url = context.config.attributes.get("database_url") or Settings().database_url
if not url:
    raise SystemExit("DATABASE_URL is not set.")

with make_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
