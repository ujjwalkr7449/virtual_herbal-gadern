from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.main import CustomRemedy, JournalNote, NoteInput, RemedyInput, User, current_user, db_session

router = APIRouter()

@router.get("/api/notes")
def list_notes(user: User = Depends(current_user), db: Session = Depends(db_session)):
    rows = db.scalars(select(JournalNote).where(JournalNote.user_id == user.id).order_by(JournalNote.created_at.desc())).all()
    return [{"id": row.id, "title": row.title, "body": row.body, "date": row.created_at.date().isoformat()} for row in rows]

@router.post("/api/notes", status_code=status.HTTP_201_CREATED)
def create_note(data: NoteInput, user: User = Depends(current_user), db: Session = Depends(db_session)):
    row = JournalNote(user_id=user.id, title=data.title.strip(), body=data.body.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "title": row.title, "body": row.body, "date": row.created_at.date().isoformat()}

@router.delete("/api/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, user: User = Depends(current_user), db: Session = Depends(db_session)):
    row = db.scalar(select(JournalNote).where(JournalNote.id == note_id, JournalNote.user_id == user.id))
    if not row: raise HTTPException(404, "Note not found.")
    db.delete(row); db.commit()

@router.get("/api/remedies/mine")
def list_custom_remedies(user: User = Depends(current_user), db: Session = Depends(db_session)):
    rows = db.scalars(select(CustomRemedy).where(CustomRemedy.user_id == user.id).order_by(CustomRemedy.created_at.desc())).all()
    return [{"id": row.id, "title": row.title, "ingredients": row.ingredients, "instructions": row.instructions, "date": row.created_at.date().isoformat()} for row in rows]

@router.post("/api/remedies/mine", status_code=status.HTTP_201_CREATED)
def create_custom_remedy(data: RemedyInput, user: User = Depends(current_user), db: Session = Depends(db_session)):
    row = CustomRemedy(user_id=user.id, title=data.title.strip(), ingredients=data.ingredients.strip(), instructions=data.instructions.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "title": row.title, "ingredients": row.ingredients, "instructions": row.instructions, "date": row.created_at.date().isoformat()}

@router.delete("/api/remedies/mine/{remedy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_custom_remedy(remedy_id: int, user: User = Depends(current_user), db: Session = Depends(db_session)):
    row = db.scalar(select(CustomRemedy).where(CustomRemedy.id == remedy_id, CustomRemedy.user_id == user.id))
    if not row: raise HTTPException(404, "Saved remedy not found.")
    db.delete(row); db.commit()
