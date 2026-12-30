"""Rutas para saber y cambiar el idioma."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.db.database import database_path
from app.language import Language, current_language, save_language

router = APIRouter(prefix="/api/language", tags=["Idioma"])


class LanguageData(BaseModel):
    language: Language


@router.get("")
def get_language() -> LanguageData:
    return LanguageData(language=current_language())


@router.put("", status_code=204)
def set_language(data: LanguageData) -> None:
    save_language(database_path().parent, data.language)
