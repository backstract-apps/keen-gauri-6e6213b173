from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Goals(BaseModel):
    user_id: int
    goal_type: str
    target_questions: Optional[Union[int, float]]=None
    target_time_minutes: Optional[Union[int, float]]=None
    effective_from_dt: Optional[Any]=None


class ReadGoals(BaseModel):
    user_id: int
    goal_type: str
    target_questions: Optional[Union[int, float]]=None
    target_time_minutes: Optional[Union[int, float]]=None
    effective_from_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class StudySessions(BaseModel):
    subject_id: int
    subcategory_id: int
    questions_solved: Optional[Union[int, float]]=None
    study_time_minutes: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadStudySessions(BaseModel):
    subject_id: int
    subcategory_id: int
    questions_solved: Optional[Union[int, float]]=None
    study_time_minutes: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Subcategories(BaseModel):
    subject_id: int
    name: str
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadSubcategories(BaseModel):
    subject_id: int
    name: str
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Subjects(BaseModel):
    user_id: int
    name: str
    color_hex: str
    icon_name: Optional[str]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadSubjects(BaseModel):
    user_id: int
    name: str
    color_hex: str
    icon_name: Optional[str]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostSubjects(BaseModel):
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    color_hex: str = Field(..., max_length=7)
    icon_name: Optional[str]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSubjectsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    color_hex: str = Field(..., max_length=7)
    icon_name: Optional[str]=None
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStudySessions(BaseModel):
    subject_id: Union[int, float] = Field(...)
    subcategory_id: Union[int, float] = Field(...)
    questions_solved: Optional[Union[int, float]]=None
    study_time_minutes: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStudySessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    subject_id: Union[int, float] = Field(...)
    subcategory_id: Union[int, float] = Field(...)
    questions_solved: Optional[Union[int, float]]=None
    study_time_minutes: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGoals(BaseModel):
    user_id: Union[int, float] = Field(...)
    goal_type: str = Field(..., max_length=10)
    target_questions: Optional[Union[int, float]]=None
    target_time_minutes: Optional[Union[int, float]]=None
    effective_from_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGoalsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    goal_type: str = Field(..., max_length=10)
    target_questions: Optional[Union[int, float]]=None
    target_time_minutes: Optional[Union[int, float]]=None
    effective_from_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSubcategories(BaseModel):
    subject_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSubcategoriesId(BaseModel):
    id: str = Field(..., max_length=100)
    subject_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    sort_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetSubjectsIdQueryParams(BaseModel):
    """Query parameter validation for get_subjects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSubjectsIdQueryParams(BaseModel):
    """Query parameter validation for delete_subjects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStudySessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_study_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStudySessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_study_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGoalsIdQueryParams(BaseModel):
    """Query parameter validation for get_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGoalsIdQueryParams(BaseModel):
    """Query parameter validation for delete_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSubcategoriesIdQueryParams(BaseModel):
    """Query parameter validation for get_subcategories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSubcategoriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_subcategories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
