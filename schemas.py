import uuid
from pydantic import BaseModel, EmailStr
from typing import List, Optional

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str = "student" # Әдепкі бойынша оқушы

class UserLogin(BaseModel):
    username: str
    password: str
    
class UserResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    role: str
    connection_code: Optional[str] = None
    linked_student_id: Optional[str] = None
    
    class Config:
        from_attributes = True

class AnswerCreate(BaseModel):
    answer_text: str
    is_correct: bool

class AnswerResponse(BaseModel):
    id: uuid.UUID
    answer_text: str
    
    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    topic: str
    content_text: str
    answers: List[AnswerCreate]

class QuestionResponse(BaseModel):
    id: uuid.UUID
    topic: str
    content_text: str
    answers: List[AnswerResponse]
    
    class Config:
        from_attributes = True

class AnswerSubmit(BaseModel):
    user_id: uuid.UUID
    question_id: uuid.UUID
    answer_id: uuid.UUID

class LinkChild(BaseModel):
    parent_id: uuid.UUID
    connection_code: str