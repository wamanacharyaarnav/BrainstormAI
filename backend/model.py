from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    project_name = Column(String, default="New Project")
    goal = Column(Text, default="")
    progress = Column(Integer, default=0)


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer)
    role = Column(String)
    content = Column(Text)


class ProjectState(Base):
    __tablename__ = "project_state"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))

    goal = Column(Text, default="")
    difficulty = Column(String, default="unknown")
    project_scale = Column(String, default="unknown")

    concepts = Column(Text, default="[]")
    short_term_features = Column(Text, default="[]")
    long_term_features = Column(Text, default="[]")

    challenges = Column(Text, default="[]")
    summary = Column(Text, default="")