import os
import uuid
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List

import models, schemas, security
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

if not os.path.exists("static"):
    os.makedirs("static")

app = FastAPI(title="ҰБТ Математика Платформасы PRO")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    return FileResponse("static/index.html")

# ================= АВТОРИЗАЦИЯ ЖӘНЕ РӨЛДЕР =================
@app.post("/api/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(or_(models.User.email==user.email, models.User.username==user.username)).first()
    if existing: raise HTTPException(status_code=400, detail="Бұл пошта немесе логин тіркеліп қойған.")
    hashed_pw = security.get_password_hash(user.password)
    db_user = models.User(username=user.username, email=user.email, password_hash=hashed_pw, role=user.role)
    db.add(db_user)
    db.flush() 
    if user.role == "student":
        db.add(models.UserStat(user_id=db_user.id))
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/api/login")
def login_user(user: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if not db_user or not security.verify_password(user.password, db_user.password_hash):
        raise HTTPException(status_code=401, detail="Логин немесе құпия сөз қате.")
    return {"message": "Сәтті кірдіңіз!", "user_id": db_user.id, "role": db_user.role}

@app.get("/api/profile/{user_id}", response_model=schemas.UserResponse)
def get_profile(user_id: str, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user: raise HTTPException(status_code=404, detail="Табылмады")
    return user

# ================= АДМИН ФУНКЦИЯЛАРЫ =================
@app.post("/api/questions", response_model=schemas.QuestionResponse)
def create_question(question: schemas.QuestionCreate, db: Session = Depends(get_db)):
    db_q = models.Question(topic=question.topic, content_text=question.content_text)
    db.add(db_q)
    db.flush()
    for ans in question.answers:
        db.add(models.Answer(question_id=db_q.id, answer_text=ans.answer_text, is_correct=ans.is_correct))
    db.commit()
    db.refresh(db_q)
    return db_q

@app.put("/api/questions/{q_id}")
def update_question(q_id: str, question: schemas.QuestionCreate, db: Session = Depends(get_db)):
    db_q = db.query(models.Question).filter(models.Question.id == q_id).first()
    if not db_q: raise HTTPException(status_code=404, detail="Сұрақ табылмады")
    db_q.topic = question.topic
    db_q.content_text = question.content_text
    db.query(models.Answer).filter(models.Answer.question_id == q_id).delete()
    for ans in question.answers:
        db.add(models.Answer(question_id=db_q.id, answer_text=ans.answer_text, is_correct=ans.is_correct))
    db.commit()
    return {"message": "Жаңартылды"}

@app.delete("/api/questions/{q_id}")
def delete_question(q_id: str, db: Session = Depends(get_db)):
    db_q = db.query(models.Question).filter(models.Question.id == q_id).first()
    if not db_q: raise HTTPException(status_code=404, detail="Сұрақ табылмады")
    db.query(models.Answer).filter(models.Answer.question_id == q_id).delete()
    db.delete(db_q)
    db.commit()
    return {"message": "Өшірілді"}

@app.get("/api/questions", response_model=List[schemas.QuestionResponse])
def get_questions(db: Session = Depends(get_db)):
    return db.query(models.Question).all()

# ================= ОҚУШЫ / МҰҒАЛІМ / АТА-АНА ФУНКЦИЯЛАРЫ =================
@app.post("/api/submit")
def submit_answer(sub: schemas.AnswerSubmit, db: Session = Depends(get_db)):
    ans = db.query(models.Answer).filter(models.Answer.id == str(sub.answer_id)).first()
    if not ans: raise HTTPException(status_code=400, detail="Қате жауап ID")
    stat = db.query(models.UserStat).filter(models.UserStat.user_id == str(sub.user_id)).first()
    if ans.is_correct:
        if stat:
            stat.total_points += 10
            stat.current_streak += 1
            if stat.current_streak > stat.max_streak: stat.max_streak = stat.current_streak
            db.commit()
        return {"result": "Дұрыс!", "is_correct": True}
    else:
        if stat:
            stat.current_streak = 0
            db.commit()
        corr = db.query(models.Answer).filter(models.Answer.question_id==str(sub.question_id), models.Answer.is_correct==True).first()
        return {"result": "Қате", "is_correct": False, "correct_answer_id": corr.id if corr else None}

@app.get("/api/stats/{user_id}")
def get_stats(user_id: str, db: Session = Depends(get_db)):
    stat = db.query(models.UserStat).filter(models.UserStat.user_id == user_id).first()
    return {"total_points": stat.total_points if stat else 0, "max_streak": stat.max_streak if stat else 0}

@app.get("/api/teacher/students")
def get_all_students(db: Session = Depends(get_db)):
    students = db.query(models.User).filter(models.User.role == "student").all()
    res = []
    for s in students:
        stat = db.query(models.UserStat).filter(models.UserStat.user_id == s.id).first()
        res.append({"username": s.username, "points": stat.total_points if stat else 0, "streak": stat.max_streak if stat else 0})
    return res

@app.post("/api/parent/link")
def link_child(data: schemas.LinkChild, db: Session = Depends(get_db)):
    parent = db.query(models.User).filter(models.User.id == str(data.parent_id)).first()
    child = db.query(models.User).filter(models.User.connection_code == data.connection_code).first()
    if not child or child.role != "student": raise HTTPException(status_code=404, detail="Оқушы табылмады немесе код қате")
    parent.linked_student_id = child.id
    db.commit()
    return {"message": "Бала сәтті жалғанды", "child_name": child.username}

@app.get("/api/leaderboard")
def get_leaderboard(db: Session = Depends(get_db)):
    stats = db.query(models.UserStat).order_by(models.UserStat.total_points.desc()).limit(10).all()
    return [{"username": db.query(models.User).filter(models.User.id==s.user_id).first().username, "points": s.total_points} for s in stats if db.query(models.User).filter(models.User.id==s.user_id).first()]