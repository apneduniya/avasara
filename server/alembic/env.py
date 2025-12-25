import sys
import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import your models
from app.models.core.base import BaseOrm
# Import all models to ensure they are registered with the metadata
from app.models.repository.opportunity import OpportunityOrm
from app.models.repository.chat import ChatOrm
from app.models.repository.users_profile import UserProfileOrm
from app.models.repository.invite_code import InviteCodeOrm
from app.models.repository.user_opportunity_interaction import UserOpportunityInteractionOrm
import sqlalchemy as sa

# Provide a lightweight stub for external Better Auth table so Alembic can resolve FKs
# This does NOT create or manage the table; it just allows autogenerate to sort dependencies.
sa.Table(
    'user',
    BaseOrm.metadata,
    sa.Column('id', sa.String(), primary_key=True),
    extend_existing=True,
)

# Exclude external auth-managed tables from autogenerate diffs
EXTERNAL_AUTH_TABLES = {"user", "account", "session", "verification"}


def _include_object(object, name, type_, reflected, compare_to):
    try:
        if type_ == "table" and name in EXTERNAL_AUTH_TABLES:
            return False
        if type_ == "column":
            table_name = getattr(getattr(object, 'table', None), 'name', None)
            if table_name in EXTERNAL_AUTH_TABLES:
                return False
        # For indexes/constraints
        table = getattr(object, 'table', None)
        table_name = getattr(table, 'name', None)
        if table_name in EXTERNAL_AUTH_TABLES:
            return False
    except Exception:
        pass
    return True

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = BaseOrm.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    # Use DATABASE_URL from environment if available, otherwise use config
    url = os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_object=_include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Use DATABASE_URL from environment if available
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        # Override sqlalchemy.url in config with environment variable
        config.set_main_option("sqlalchemy.url", database_url)
    
    # Get the configuration section and ensure url is set
    configuration = config.get_section(config.config_ini_section, {})
    if database_url:
        configuration["sqlalchemy.url"] = database_url
    
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            include_object=_include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
