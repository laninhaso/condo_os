from alembic import context

from condoos.modelos import Base

config = context.config
engine = config.attributes["engine"]  # entregue por condoos.db.migrar

with engine.connect() as conexao:
    context.configure(connection=conexao, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
    conexao.commit()
