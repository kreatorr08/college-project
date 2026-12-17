from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import delete, select
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Message, Session, User
from app.schemas import ChatResponse, MessageCreate, MessageResponse, SessionResponse
from app.services.chatbot import generate_response

router = APIRouter(prefix="/chat/sessions", tags=["Чат"])
Database = Annotated[DBSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def owned_session(session_id: Annotated[int, Path(gt=0, le=2**63 - 1)],
                  user: CurrentUser, db: Database) -> Session:
    session = db.get(Session, session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(404, "Чат не найден")
    return session


Chat = Annotated[Session, Depends(owned_session)]


@router.post("", status_code=201)
async def create_session(user: CurrentUser, db: Database) -> SessionResponse:
    session = Session(user_id=user.id)
    db.add(session)
    await run_in_threadpool(db.commit)
    return SessionResponse.model_validate(session)


@router.post("/{session_id}/messages", status_code=201)
async def send_message(data: MessageCreate, chat: Chat, db: Database) -> ChatResponse:
    question = Message(session_id=chat.id, role="user", content=data.content)
    answer = Message(session_id=chat.id, role="assistant", content=generate_response(data.content))
    db.add_all([question, answer])
    await run_in_threadpool(db.commit)
    return ChatResponse(user_message=question, bot_message=answer)


@router.get("/{session_id}/messages")
async def history(chat: Chat, db: Database) -> list[MessageResponse]:
    query = select(Message).where(Message.session_id == chat.id).order_by(Message.id)
    rows = await run_in_threadpool(lambda: db.scalars(query).all())
    return [MessageResponse.model_validate(row) for row in rows]


@router.delete("/{session_id}/messages", status_code=204)
async def clear(chat: Chat, db: Database) -> None:
    await run_in_threadpool(db.execute, delete(Message).where(Message.session_id == chat.id))
    await run_in_threadpool(db.commit)
