from fastapi import FastAPI, status
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime
import uvicorn
from database import Database

app = FastAPI(title="Pereval API", description="API для добавления данных о перевалах", version="1.0.0")

class UserModel(BaseModel):
    email: str = Field(..., description="Email пользователя")
    fam: str = Field(..., description="Фамилия")
    name: str = Field(..., description="Имя")
    otc: Optional[str] = Field(None, description="Отчество")
    phone: str = Field(..., description="Телефон")

class CoordsModel(BaseModel):
    latitude: str = Field(..., description="Широта")
    longitude: str = Field(..., description="Долгота")
    height: str = Field(..., description="Высота")

class LevelModel(BaseModel):
    winter: Optional[str] = Field(None, description="Зима")
    summer: Optional[str] = Field(None, description="Лето")
    autumn: Optional[str] = Field(None, description="Осень")
    spring: Optional[str] = Field(None, description="Весна")

class ImageModel(BaseModel):
    data: str = Field(..., description="Данные изображения")
    title: str = Field(..., description="Название изображения")

class PerevalModel(BaseModel):
    beauty_title: Optional[str] = Field(None, description="Красивое название")
    title: str = Field(..., description="Название")
    other_titles: Optional[str] = Field(None, description="Другие названия")
    connect: Optional[str] = Field(None, description="Что соединяет")
    add_time: str = Field(..., description="Время добавления")
    user: UserModel = Field(..., description="Данные пользователя")
    coords: CoordsModel = Field(..., description="Координаты")
    level: LevelModel = Field(..., description="Уровни сложности")
    images: Optional[List[ImageModel]] = Field(None, description="Изображения")

    @field_validator('add_time')
    def validate_date(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d %H:%M:%S')
            return v
        except ValueError:
            raise ValueError('Неверный формат даты. Используйте: YYYY-MM-DD HH:MM:SS')

class SubmitDataResponse(BaseModel):
    status: int = Field(..., description="HTTP статус код")
    message: Optional[str] = Field(None, description="Сообщение")
    id: Optional[int] = Field(None, description="ID добавленной записи")

db = Database()

@app.post("/submitData", response_model=SubmitDataResponse, status_code=status.HTTP_200_OK)
async def submit_data(pereval: PerevalModel):
    try:
        data = pereval.dict()
        if not db.validate_required_fields(data):
            return SubmitDataResponse(status=400, message="Bad Request: Не все обязательные поля заполнены", id=None)
        result = db.submit_pereval(data)
        return SubmitDataResponse(**result)
    except Exception as e:
        return SubmitDataResponse(status=500, message=f"Внутренняя ошибка сервера: {str(e)}", id=None)

@app.get("/")
async def root():
    return {"message": "Pereval API работает"}

@app.get("/health")
async def health_check():
    try:
        if db.test_connection():
            return {"status": "OK", "database": "connected"}
        else:
            return {"status": "Error", "database": "connection failed"}
    except Exception as e:
        return {"status": "Error", "database": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)