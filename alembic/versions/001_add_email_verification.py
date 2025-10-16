"""add_email_verification

Revision ID: 001_email_verification
Revises: 
Create Date: 2025-10-16

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '001_email_verification'
down_revision = None  # ⚠️ Cambia esto si tienes migraciones previas
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Agregar campos de verificación de email y tabla de tokens
    """
    
    # 1. Agregar columnas a la tabla users
    op.add_column('users', sa.Column('is_email_verified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('email_verified_at', sa.DateTime(), nullable=True))
    
    # 2. Crear tabla de tokens de verificación de email
    op.create_table(
        'email_verification_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('token', sa.String(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    
    # 3. Crear índices para búsquedas rápidas
    op.create_index('ix_email_verification_tokens_token', 'email_verification_tokens', ['token'], unique=True)
    op.create_index('ix_email_verification_tokens_user_id', 'email_verification_tokens', ['user_id'])
    
    # ✅ Migración completada


def downgrade() -> None:
    """
    Revertir los cambios
    """
    
    # 1. Eliminar índices
    op.drop_index('ix_email_verification_tokens_user_id', table_name='email_verification_tokens')
    op.drop_index('ix_email_verification_tokens_token', table_name='email_verification_tokens')
    
    # 2. Eliminar tabla de tokens
    op.drop_table('email_verification_tokens')
    
    # 3. Eliminar columnas de users
    op.drop_column('users', 'email_verified_at')
    op.drop_column('users', 'is_email_verified')
    
    print("❌ Migración revertida: campos de verificación eliminados")