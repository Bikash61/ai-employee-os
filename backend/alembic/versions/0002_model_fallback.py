"""model fallback"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0002'
down_revision = '0001'


def upgrade() -> None:
    op.add_column('model_profiles', sa.Column('fallback_id', sa.String(length=36), nullable=True))
    op.create_foreign_key('model_fallback_fk', 'model_profiles', 'model_profiles', ['fallback_id'], ['id'], ondelete='SET NULL')
    op.create_check_constraint('not_own_fallback', 'model_profiles', 'fallback_id IS NULL OR fallback_id <> id')


def downgrade() -> None:
    op.drop_constraint('not_own_fallback', 'model_profiles', type_='check')
    op.drop_constraint('model_fallback_fk', 'model_profiles', type_='foreignkey')
    op.drop_column('model_profiles', 'fallback_id')
