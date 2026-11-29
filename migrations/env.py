from alembic import context
from arena.db import Base, AuthBase, engine, auth_engine

for store, metadata, connection_engine in (("game", Base.metadata, engine), ("access", AuthBase.metadata, auth_engine)):
    context.config.attributes["store"] = store
    with connection_engine.connect() as connection:
        context.configure(connection=connection, target_metadata=metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
