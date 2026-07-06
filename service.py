from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_subjects(
    request: Request,
    db: Session,
):

    query = db.query(models.Subjects)

    subjects_all = query.all()
    subjects_all = (
        [new_data.to_dict() for new_data in subjects_all]
        if subjects_all
        else subjects_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_all": subjects_all},
    }
    return res


async def get_subjects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))

    subjects_one = query.first()

    subjects_one = (
        (
            subjects_one.to_dict()
            if hasattr(subjects_one, "to_dict")
            else vars(subjects_one)
        )
        if subjects_one
        else subjects_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_one": subjects_one},
    }
    return res


async def post_subjects(
    request: Request,
    db: Session,
    raw_data: schemas.PostSubjects,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    color_hex: str = raw_data.color_hex
    icon_name: str = raw_data.icon_name
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "user_id": user_id,
        "color_hex": color_hex,
        "icon_name": icon_name,
        "sort_order": sort_order,
        "created_at_dt": created_at_dt,
    }
    new_subjects = models.Subjects(**record_to_be_added)
    db.add(new_subjects)
    db.commit()
    db.refresh(new_subjects)
    subjects_inserted_record = new_subjects.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_inserted_record": subjects_inserted_record},
    }
    return res


async def put_subjects_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSubjectsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    color_hex: str = raw_data.color_hex
    icon_name: str = raw_data.icon_name
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))
    subjects_edited_record = query.first()

    if subjects_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "user_id": user_id,
            "color_hex": color_hex,
            "icon_name": icon_name,
            "sort_order": sort_order,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(subjects_edited_record, key, value)

        db.commit()

        db.refresh(subjects_edited_record)

        subjects_edited_record = (
            subjects_edited_record.to_dict()
            if hasattr(subjects_edited_record, "to_dict")
            else vars(subjects_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_edited_record": subjects_edited_record},
    }
    return res


async def delete_subjects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        subjects_deleted = record_to_delete.to_dict()
    else:
        subjects_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_deleted": subjects_deleted},
    }
    return res


async def get_study_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.StudySessions)

    study_sessions_all = query.all()
    study_sessions_all = (
        [new_data.to_dict() for new_data in study_sessions_all]
        if study_sessions_all
        else study_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_sessions_all": study_sessions_all},
    }
    return res


async def get_study_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudySessions)
    query = query.filter(and_(models.StudySessions.id == id))

    study_sessions_one = query.first()

    study_sessions_one = (
        (
            study_sessions_one.to_dict()
            if hasattr(study_sessions_one, "to_dict")
            else vars(study_sessions_one)
        )
        if study_sessions_one
        else study_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_sessions_one": study_sessions_one},
    }
    return res


async def post_study_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostStudySessions,
):
    subject_id: Union[int, float] = raw_data.subject_id
    subcategory_id: Union[int, float] = raw_data.subcategory_id
    questions_solved: Union[int, float] = raw_data.questions_solved
    study_time_minutes: Union[int, float] = raw_data.study_time_minutes
    notes: str = raw_data.notes
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "notes": notes,
        "subject_id": subject_id,
        "logged_at_dt": logged_at_dt,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "subcategory_id": subcategory_id,
        "questions_solved": questions_solved,
        "study_time_minutes": study_time_minutes,
    }
    new_study_sessions = models.StudySessions(**record_to_be_added)
    db.add(new_study_sessions)
    db.commit()
    db.refresh(new_study_sessions)
    study_sessions_inserted_record = new_study_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_sessions_inserted_record": study_sessions_inserted_record},
    }
    return res


async def put_study_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStudySessionsId,
):
    id: str = raw_data.id
    subject_id: Union[int, float] = raw_data.subject_id
    subcategory_id: Union[int, float] = raw_data.subcategory_id
    questions_solved: Union[int, float] = raw_data.questions_solved
    study_time_minutes: Union[int, float] = raw_data.study_time_minutes
    notes: str = raw_data.notes
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.StudySessions)
    query = query.filter(and_(models.StudySessions.id == id))
    study_sessions_edited_record = query.first()

    if study_sessions_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "subject_id": subject_id,
            "logged_at_dt": logged_at_dt,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "subcategory_id": subcategory_id,
            "questions_solved": questions_solved,
            "study_time_minutes": study_time_minutes,
        }.items():
            setattr(study_sessions_edited_record, key, value)

        db.commit()

        db.refresh(study_sessions_edited_record)

        study_sessions_edited_record = (
            study_sessions_edited_record.to_dict()
            if hasattr(study_sessions_edited_record, "to_dict")
            else vars(study_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_sessions_edited_record": study_sessions_edited_record},
    }
    return res


async def delete_study_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudySessions)
    query = query.filter(and_(models.StudySessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        study_sessions_deleted = record_to_delete.to_dict()
    else:
        study_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_sessions_deleted": study_sessions_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """xbTwb_bKid5UKNoZgnG3V5uuqGT6680gXl2zSgkkZjo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_goals(
    request: Request,
    db: Session,
):

    query = db.query(models.Goals)

    goals_all = query.all()
    goals_all = (
        [new_data.to_dict() for new_data in goals_all] if goals_all else goals_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"goals_all": goals_all},
    }
    return res


async def get_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Goals)
    query = query.filter(and_(models.Goals.id == id))

    goals_one = query.first()

    goals_one = (
        (goals_one.to_dict() if hasattr(goals_one, "to_dict") else vars(goals_one))
        if goals_one
        else goals_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"goals_one": goals_one},
    }
    return res


async def post_goals(
    request: Request,
    db: Session,
    raw_data: schemas.PostGoals,
):
    user_id: Union[int, float] = raw_data.user_id
    goal_type: str = raw_data.goal_type
    target_questions: Union[int, float] = raw_data.target_questions
    target_time_minutes: Union[int, float] = raw_data.target_time_minutes
    effective_from_dt: str = convert_to_datetime(raw_data.effective_from_dt)

    record_to_be_added = {
        "user_id": user_id,
        "goal_type": goal_type,
        "target_questions": target_questions,
        "effective_from_dt": effective_from_dt,
        "target_time_minutes": target_time_minutes,
    }
    new_goals = models.Goals(**record_to_be_added)
    db.add(new_goals)
    db.commit()
    db.refresh(new_goals)
    goals_inserted_record = new_goals.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"goals_inserted_record": goals_inserted_record},
    }
    return res


async def put_goals_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGoalsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    goal_type: str = raw_data.goal_type
    target_questions: Union[int, float] = raw_data.target_questions
    target_time_minutes: Union[int, float] = raw_data.target_time_minutes
    effective_from_dt: str = convert_to_datetime(raw_data.effective_from_dt)

    query = db.query(models.Goals)
    query = query.filter(and_(models.Goals.id == id))
    goals_edited_record = query.first()

    if goals_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "goal_type": goal_type,
            "target_questions": target_questions,
            "effective_from_dt": effective_from_dt,
            "target_time_minutes": target_time_minutes,
        }.items():
            setattr(goals_edited_record, key, value)

        db.commit()

        db.refresh(goals_edited_record)

        goals_edited_record = (
            goals_edited_record.to_dict()
            if hasattr(goals_edited_record, "to_dict")
            else vars(goals_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"goals_edited_record": goals_edited_record},
    }
    return res


async def delete_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Goals)
    query = query.filter(and_(models.Goals.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        goals_deleted = record_to_delete.to_dict()
    else:
        goals_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"goals_deleted": goals_deleted},
    }
    return res


async def get_subcategories(
    request: Request,
    db: Session,
):

    query = db.query(models.Subcategories)

    subcategories_all = query.all()
    subcategories_all = (
        [new_data.to_dict() for new_data in subcategories_all]
        if subcategories_all
        else subcategories_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subcategories_all": subcategories_all},
    }
    return res


async def get_subcategories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subcategories)
    query = query.filter(and_(models.Subcategories.id == id))

    subcategories_one = query.first()

    subcategories_one = (
        (
            subcategories_one.to_dict()
            if hasattr(subcategories_one, "to_dict")
            else vars(subcategories_one)
        )
        if subcategories_one
        else subcategories_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subcategories_one": subcategories_one},
    }
    return res


async def post_subcategories(
    request: Request,
    db: Session,
    raw_data: schemas.PostSubcategories,
):
    subject_id: Union[int, float] = raw_data.subject_id
    name: str = raw_data.name
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "sort_order": sort_order,
        "subject_id": subject_id,
        "created_at_dt": created_at_dt,
    }
    new_subcategories = models.Subcategories(**record_to_be_added)
    db.add(new_subcategories)
    db.commit()
    db.refresh(new_subcategories)
    subcategories_inserted_record = new_subcategories.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subcategories_inserted_record": subcategories_inserted_record},
    }
    return res


async def put_subcategories_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSubcategoriesId,
):
    id: str = raw_data.id
    subject_id: Union[int, float] = raw_data.subject_id
    name: str = raw_data.name
    sort_order: Union[int, float] = raw_data.sort_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Subcategories)
    query = query.filter(and_(models.Subcategories.id == id))
    subcategories_edited_record = query.first()

    if subcategories_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "sort_order": sort_order,
            "subject_id": subject_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(subcategories_edited_record, key, value)

        db.commit()

        db.refresh(subcategories_edited_record)

        subcategories_edited_record = (
            subcategories_edited_record.to_dict()
            if hasattr(subcategories_edited_record, "to_dict")
            else vars(subcategories_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subcategories_edited_record": subcategories_edited_record},
    }
    return res


async def delete_subcategories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subcategories)
    query = query.filter(and_(models.Subcategories.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        subcategories_deleted = record_to_delete.to_dict()
    else:
        subcategories_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subcategories_deleted": subcategories_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICI2dGluZG9wZUBnbWFpbC5jb20iLCAidXNlcl9pZCI6ICJjNTMwYjk2MWNmYzI0NGM4ODY4OGMxNWMxZDE2ZmE1ZCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJjNTMwYjk2MWNmYzI0NGM4ODY4OGMxNWMxZDE2ZmE1ZCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzkzMDI0OSwgImV4cGlyeV90aW1lIjogMTc4MzkzMDI0OX1ZOxIqvwHBr5CrcdF9DXbOMstGNhJ5xtVTeaybGur2LCAIFT7xYqf5GW6ksptsg3wQdt252qr4UBhm1wU_zZAL",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_7c160578093b4a1dbb411be2fd614038",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """xbTwb_bKid5UKNoZgnG3V5uuqGT6680gXl2zSgkkZjo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """xbTwb_bKid5UKNoZgnG3V5uuqGT6680gXl2zSgkkZjo=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
