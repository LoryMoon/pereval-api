from fastapi import FastAPI, status, HTTPException, Query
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
        data = pereval.model_dump()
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





class PerevalResponse(BaseModel):
    id: int = Field(..., description="ID перевала")
    beauty_title: Optional[str] = Field(None, description="Красивое название")
    title: str = Field(..., description="Название")
    other_titles: Optional[str] = Field(None, description="Другие названия")
    connect: Optional[str] = Field(None, description="Что соединяет")
    add_time: str = Field(..., description="Время добавления")
    status: str = Field(..., description="Статус модерации")
    user: UserModel = Field(..., description="Данные пользователя")
    coords: CoordsModel = Field(..., description="Координаты")
    level: LevelModel = Field(..., description="Уровни сложности")
    images: Optional[List[ImageModel]] = Field(None, description="Изображения")


class PerevalShortResponse(BaseModel):
    id: int = Field(..., description="ID перевала")
    beauty_title: Optional[str] = Field(None, description="Красивое название")
    title: str = Field(..., description="Название")
    other_titles: Optional[str] = Field(None, description="Другие названия")
    connect: Optional[str] = Field(None, description="Что соединяет")
    add_time: str = Field(..., description="Время добавления")
    status: str = Field(..., description="Статус модерации")


class UpdateResponse(BaseModel):
    state: int = Field(..., description="1 - успешно, 0 - ошибка")
    message: Optional[str] = Field(None, description="Сообщение")


@app.get("/submitData/{pereval_id}", response_model=PerevalResponse, status_code=status.HTTP_200_OK)
async def get_pereval(pereval_id: int):
    pereval = db.get_pereval_by_id(pereval_id)
    if not pereval:
        raise HTTPException(status_code=404, detail="Перевал не найден")

    user_data = {
        'email': pereval['email'],
        'fam': pereval['fam'],
        'name': pereval['name'],
        'otc': pereval['otc'],
        'phone': pereval['phone']
    }

    coords_data = {
        'latitude': str(pereval['latitude']),
        'longitude': str(pereval['longitude']),
        'height': str(pereval['height'])
    }

    level_data = {
        'winter': pereval.get('winter'),
        'summer': pereval.get('summer'),
        'autumn': pereval.get('autumn'),
        'spring': pereval.get('spring')
    }

    response_data = {
        'id': pereval['id'],
        'beauty_title': pereval['beauty_title'],
        'title': pereval['title'],
        'other_titles': pereval['other_titles'],
        'connect': pereval['connect'],
        'add_time': pereval['add_time'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(pereval['add_time'], 'strftime') else
        pereval['add_time'],
        'status': pereval['status'],
        'user': user_data,
        'coords': coords_data,
        'level': level_data,
        'images': pereval.get('images', [])
    }

    return PerevalResponse(**response_data)


@app.patch("/submitData/{pereval_id}", response_model=UpdateResponse, status_code=status.HTTP_200_OK)
async def update_pereval(pereval_id: int, pereval: PerevalModel):
    try:
        data = pereval.model_dump()
        if not db.validate_required_fields(data):
            return UpdateResponse(state=0, message="Bad Request: Не все обязательные поля заполнены")

        result = db.update_pereval(pereval_id, data)
        return UpdateResponse(**result)

    except Exception as e:
        return UpdateResponse(state=0, message=f"Внутренняя ошибка сервера: {str(e)}")


@app.get("/submitData/", response_model=List[PerevalShortResponse], status_code=status.HTTP_200_OK)
async def get_pereval_by_email(user__email: str = Query(..., description="Email пользователя")):
    perevals = db.get_pereval_by_email(user__email)
    if perevals is None:
        raise HTTPException(status_code=500, detail="Ошибка сервера")

    if not perevals:
        return []

    for pereval in perevals:
        if hasattr(pereval['add_time'], 'strftime'):
            pereval['add_time'] = pereval['add_time'].strftime('%Y-%m-%d %H:%M:%S')

    return [PerevalShortResponse(**p) for p in perevals]

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)