from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

from app.core.config import get_settings
from app.core.database import Base
from app.models import (  # noqa: F401 — registra metadatos
    AggDailyOperations,
    DimEquipment,
    DimModality,
    DimPatientClass,
    DimSite,
    DimStaff,
    DimStatus,
    DimStudy,
    EtlRun,
    FactImagingStudy,
    PasswordResetToken,
    SlaRule,
    User,
    UserSession,
)

config = context.config
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        version_table_schema="public",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        # La migración 001 crea muchas tablas; en PG corporativo suele existir
        # idle_in_transaction_session_timeout (p. ej. 60s) y corta la conexión.
        connection.execute(text("SET SESSION idle_in_transaction_session_timeout = '0'"))
        connection.execute(text("SET SESSION statement_timeout = '0'"))
        connection.execute(text("SET SESSION lock_timeout = '600s'"))

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            version_table_schema="public",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
