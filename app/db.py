from collections.abc import AsyncGenerator
import uuid

from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime 
from fastapi_users.db import SQLAlchemyBaseUserTableUUID, SQLAlchemyUserDatabase
from fastapi import Depends

DATABASE_URL = "sqlite+aiosqlite:///./test.db"

# create a base class for declarative models, essentially we cannot directly inhert from declarative base
class Base(DeclarativeBase):
    pass

class User(SQLAlchemyBaseUserTableUUID, Base):
    posts = relationship("Post", back_populates="user")

# create a data model for storing a post (import DeclarativeBase)
class Post(Base):   
    __tablename__ = "posts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Map the ORM attribute `user_id` to the DB column `user_id` (nullable for existing rows).
    user_id = Column("user_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=True)
    caption = Column(Text) 
    url = Column(String, nullable=False) 
    file_type = Column(String, nullable=False) 
    file_name = Column(String, nullable=False)
    file_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow) 

    user = relationship("User", back_populates="posts")

# create an async engine
engine = create_async_engine(DATABASE_URL)
# create an async session maker
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)

# create a function to get an async session
async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)    
        #this is gonna find all the classes that inherit from DeclarativeBase and it's gonna create them in the database

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session   
        #it is going to get a session which will allow us to actually access the database and write and read from it asynchronously 

async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User)