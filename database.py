import os
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Any
import logging
from dotenv import load_dotenv

load_dotenv('.env')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.host = os.getenv('FSTR_DB_HOST')
        self.port = os.getenv('FSTR_DB_PORT')
        self.login = os.getenv('FSTR_DB_LOGIN')
        self.password = os.getenv('FSTR_DB_PASS')
        self.database = os.getenv('FSTR_DB_NAME')
        self.conn = None

    def connect(self):
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.login,
                password=self.password,
                database=self.database,
                cursor_factory=RealDictCursor
            )
            logger.info("Успешное подключение к БД")
            return True
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")
            return False

    def disconnect(self):
        if self.conn:
            self.conn.close()

    def test_connection(self):
        try:
            if self.connect():
                self.disconnect()
                return True
            return False
        except Exception as e:
            return False

    def submit_pereval(self, data: Dict[str, Any]):
        if not self.conn and not self.connect():
            return {"status": 500, "message": "Ошибка подключения к базе данных", "id": None}

        try:
            with self.conn.cursor() as cursor:
                user_query = """
                INSERT INTO users (email, fam, name, otc, phone)
                VALUES (%(email)s, %(fam)s, %(name)s, %(otc)s, %(phone)s)
                ON CONFLICT (email) DO UPDATE SET
                    fam = EXCLUDED.fam,
                    name = EXCLUDED.name,
                    otc = EXCLUDED.otc,
                    phone = EXCLUDED.phone
                RETURNING id
                """
                cursor.execute(user_query, data['user'])
                user_id = cursor.fetchone()['id']

                coord_query = """
                INSERT INTO coordinates (latitude, longitude, height)
                VALUES (%(latitude)s, %(longitude)s, %(height)s)
                RETURNING id
                """
                cursor.execute(coord_query, {
                    'latitude': float(data['coords']['latitude']),
                    'longitude': float(data['coords']['longitude']),
                    'height': int(data['coords']['height'])
                })
                coord_id = cursor.fetchone()['id']

                pereval_query = """
                INSERT INTO pereval_added 
                (beauty_title, title, other_titles, connect, add_time, user_id, coord_id, 
                 winter_level, summer_level, autumn_level, spring_level, status)
                VALUES (%(beauty_title)s, %(title)s, %(other_titles)s, %(connect)s, 
                        %(add_time)s, %(user_id)s, %(coord_id)s, 
                        %(winter)s, %(summer)s, %(autumn)s, %(spring)s, 'new')
                RETURNING id
                """
                pereval_data = {
                    'beauty_title': data.get('beauty_title'),
                    'title': data['title'],
                    'other_titles': data.get('other_titles'),
                    'connect': data.get('connect'),
                    'add_time': data['add_time'],
                    'user_id': user_id,
                    'coord_id': coord_id,
                    'winter': data['level'].get('winter', ''),
                    'summer': data['level'].get('summer', ''),
                    'autumn': data['level'].get('autumn', ''),
                    'spring': data['level'].get('spring', '')
                }
                cursor.execute(pereval_query, pereval_data)
                pereval_id = cursor.fetchone()['id']

                if data.get('images'):
                    image_query = """
                    INSERT INTO pereval_images (pereval_id, title, image_data)
                    VALUES (%(pereval_id)s, %(title)s, %(data)s)
                    """
                    for image in data['images']:
                        cursor.execute(image_query, {
                            'pereval_id': pereval_id,
                            'title': image['title'],
                            'data': image['data']
                        })

                self.conn.commit()
                return {"status": 200, "message": "Отправлено успешно", "id": pereval_id}

        except Exception as e:
            self.conn.rollback()
            return {"status": 500, "message": f"Ошибка при выполнении операции: {str(e)}", "id": None}

    def validate_required_fields(self, data: Dict[str, Any]) -> bool:
        required_fields = ['title', 'add_time', 'user', 'coords', 'level']
        for field in required_fields:
            if field not in data:
                return False
        user_required = ['email', 'fam', 'name', 'phone']
        for field in user_required:
            if field not in data['user']:
                return False
        coord_required = ['latitude', 'longitude', 'height']
        for field in coord_required:
            if field not in data['coords']:
                return False
        return True