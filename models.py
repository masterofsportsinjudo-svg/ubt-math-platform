import uuid
import random
import string
from sqlalchemy import Column, String, Boolean, Integer, ForeignKey
from database import Base

def generate_code():
    # Ата-аналарға арналған 6 әріп/саннан тұратын бірегей код генераторы
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(String, default="student") # student, admin, teacher, parent
    connection_code = Column(String, unique=True, default=generate_code) 
    linked_student_id = Column(String, ForeignKey("users.id"), nullable=True) 

class UserStat(Base):
    __tablename__ = "user_stats"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"))
    total_points = Column(Integer, default=0)
    current_streak = Column(Integer, default=0)
    max_streak = Column(Integer, default=0)

class Question(Base):
    __tablename__ = "questions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    topic = Column(String)
    content_text = Column(String)

class Answer(Base):
    __tablename__ = "answers"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String, ForeignKey("questions.id", ondelete="CASCADE"))
    answer_text = Column(String)
    is_correct = Column(Boolean, default=False)