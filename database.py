import os
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Any, List, Optional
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

    def get_connection(self):
        try:
            conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.login,
                password=self.password,
                database=self.database,
                cursor_factory=RealDictCursor
            )
            return conn
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")
            return None

    def test_connection(self):
        conn = self.get_connection()
        if conn:
            conn.close()
            return True
        return False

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

    def submit_pereval(self, data: Dict[str, Any]):
        conn = self.get_connection()
        if not conn:
            return {"status": 500, "message": "Ошибка подключения к базе данных", "id": None}

        try:
            with conn.cursor() as cursor:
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

                conn.commit()
                return {"status": 200, "message": "Отправлено успешно", "id": pereval_id}

        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка при добавлении перевала: {e}")
            return {"status": 500, "message": f"Ошибка при выполнении операции: {str(e)}", "id": None}
        finally:
            conn.close()

    def get_pereval_by_id(self, pereval_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        if not conn:
            return None

        try:
            with conn.cursor() as cursor:
                query = """
                SELECT 
                    pa.id,
                    pa.beauty_title,
                    pa.title,
                    pa.other_titles,
                    pa.connect,
                    pa.add_time,
                    pa.winter_level as winter,
                    pa.summer_level as summer,
                    pa.autumn_level as autumn,
                    pa.spring_level as spring,
                    pa.status,
                    u.email,
                    u.fam,
                    u.name,
                    u.otc,
                    u.phone,
                    c.latitude,
                    c.longitude,
                    c.height
                FROM pereval_added pa
                JOIN users u ON pa.user_id = u.id
                JOIN coordinates c ON pa.coord_id = c.id
                WHERE pa.id = %s
                """
                cursor.execute(query, (pereval_id,))
                pereval = cursor.fetchone()

                if not pereval:
                    return None

                # Получаем изображения
                image_query = """
                SELECT title, image_data as data
                FROM pereval_images
                WHERE pereval_id = %s
                """
                cursor.execute(image_query, (pereval_id,))
                images = cursor.fetchall()

                result = dict(pereval)
                result['images'] = images
                return result

        except Exception as e:
            logger.error(f"Ошибка при получении перевала: {e}")
            return None
        finally:
            conn.close()

    def update_pereval(self, pereval_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        conn = self.get_connection()
        if not conn:
            return {"state": 0, "message": "Ошибка подключения к базе данных"}

        try:
            with conn.cursor() as cursor:
                # Проверяем статус перевала
                status_query = "SELECT status FROM pereval_added WHERE id = %s"
                cursor.execute(status_query, (pereval_id,))
                result = cursor.fetchone()

                if not result:
                    return {"state": 0, "message": "Перевал не найден"}

                if result['status'] != 'new':
                    return {"state": 0, "message": "Редактирование запрещено: статус не 'new'"}

                # Обновляем координаты
                coord_query = """
                UPDATE coordinates 
                SET latitude = %s, longitude = %s, height = %s
                WHERE id = (
                    SELECT coord_id FROM pereval_added WHERE id = %s
                )
                """
                cursor.execute(coord_query, (
                    float(data['coords']['latitude']),
                    float(data['coords']['longitude']),
                    int(data['coords']['height']),
                    pereval_id
                ))

                # Обновляем данные перевала
                pereval_query = """
                UPDATE pereval_added 
                SET beauty_title = %s, title = %s, other_titles = %s, connect = %s,
                    winter_level = %s, summer_level = %s, autumn_level = %s, spring_level = %s
                WHERE id = %s
                """
                cursor.execute(pereval_query, (
                    data.get('beauty_title'),
                    data['title'],
                    data.get('other_titles'),
                    data.get('connect'),
                    data['level'].get('winter', ''),
                    data['level'].get('summer', ''),
                    data['level'].get('autumn', ''),
                    data['level'].get('spring', ''),
                    pereval_id
                ))

                # Удаляем старые изображения и добавляем новые
                delete_images_query = "DELETE FROM pereval_images WHERE pereval_id = %s"
                cursor.execute(delete_images_query, (pereval_id,))

                if data.get('images'):
                    image_query = """
                    INSERT INTO pereval_images (pereval_id, title, image_data)
                    VALUES (%s, %s, %s)
                    """
                    for image in data['images']:
                        cursor.execute(image_query, (
                            pereval_id,
                            image['title'],
                            image['data']
                        ))

                conn.commit()
                return {"state": 1, "message": "Данные успешно обновлены"}

        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка при обновлении перевала: {e}")
            return {"state": 0, "message": f"Ошибка при обновлении: {str(e)}"}
        finally:
            conn.close()

    def get_pereval_by_email(self, email: str) -> Optional[List[Dict[str, Any]]]:
        conn = self.get_connection()
        if not conn:
            return None

        try:
            with conn.cursor() as cursor:
                query = """
                SELECT 
                    pa.id,
                    pa.beauty_title,
                    pa.title,
                    pa.other_titles,
                    pa.connect,
                    pa.add_time,
                    pa.status,
                    u.email,
                    u.fam,
                    u.name,
                    u.otc,
                    u.phone
                FROM pereval_added pa
                JOIN users u ON pa.user_id = u.id
                WHERE u.email = %s
                ORDER BY pa.add_time DESC
                """
                cursor.execute(query, (email,))
                perevals = cursor.fetchall()

                return [dict(pereval) for pereval in perevals]

        except Exception as e:
            logger.error(f"Ошибка при получении перевалов по email: {e}")
            return None
        finally:
            conn.close()