"""Initial migration - Create tables and indexes

Revision ID: 001
Create Date: 2026-01-28
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from datetime import datetime

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    
    # Create chat_sessions table
    op.create_table(
        'chat_sessions',
        sa.Column('session_id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(255), nullable=False),
        sa.Column('subject', sa.String(100)),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow),
        sa.Column('last_activity', sa.DateTime(), default=datetime.utcnow),
        sa.Column('summary', sa.Text()),
        sa.Column('message_count', sa.Integer(), default=0),
        sa.Column('is_active', sa.Boolean(), default=True),
    )
    
    # Indexes for chat_sessions
    op.create_index('idx_user_time', 'chat_sessions', ['user_id', 'created_at'])
    op.create_index('idx_active_sessions', 'chat_sessions', ['user_id', 'is_active'])
    
    # Create messages table
    op.create_table(
        'messages',
        sa.Column('message_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('chat_sessions.session_id'), nullable=False),
        sa.Column('user_id', sa.String(255), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('embedding', Vector(768)),
        sa.Column('tokens_used', sa.Integer()),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow),
        sa.Column('metadata', sa.JSON()),
    )
    
    # Indexes for messages
    op.create_index('idx_session_messages', 'messages', ['session_id', 'created_at'])
    op.create_index('idx_user_recent', 'messages', ['user_id', 'created_at'])
    op.create_index('idx_messages_created', 'messages', ['created_at'])
    
    # Vector similarity index (IVFFlat for fast approximate search)
    op.execute(
        """
        CREATE INDEX idx_embedding ON messages 
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
        """
    )
    
    # Create user_profiles table
    op.create_table(
        'user_profiles',
        sa.Column('user_id', sa.String(255), primary_key=True),
        sa.Column('learning_style', sa.JSON()),
        sa.Column('weak_topics', sa.JSON()),
        sa.Column('strong_topics', sa.JSON()),
        sa.Column('preference_summary', sa.Text()),
        sa.Column('total_messages', sa.Integer(), default=0),
        sa.Column('total_sessions', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow),
    )
    
    # Index for user_profiles
    op.create_index('idx_profile_updated', 'user_profiles', ['updated_at'])


def downgrade() -> None:
    op.drop_table('user_profiles')
    op.drop_table('messages')
    op.drop_table('chat_sessions')
    op.execute('DROP EXTENSION IF EXISTS vector')
