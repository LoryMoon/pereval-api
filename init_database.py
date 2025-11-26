import psycopg2
from dotenv import load_dotenv
import os

load_dotenv('.env')

def init_database():
    conn = psycopg2.connect(
        host=os.getenv('FSTR_DB_HOST'),
        port=os.getenv('FSTR_DB_PORT'),
        user=os.getenv('FSTR_DB_LOGIN'),
        password=os.getenv('FSTR_DB_PASS'),
        database=os.getenv('FSTR_DB_NAME')
    )
    cursor = conn.cursor()

    sql_queries = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            fam VARCHAR(100) NOT NULL,
            name VARCHAR(100) NOT NULL,
            otc VARCHAR(100),
            phone VARCHAR(50) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS coordinates (
            id SERIAL PRIMARY KEY,
            latitude DECIMAL(10, 6) NOT NULL,
            longitude DECIMAL(10, 6) NOT NULL,
            height INTEGER NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS pereval_added (
            id SERIAL PRIMARY KEY,
            beauty_title VARCHAR(255),
            title VARCHAR(255) NOT NULL,
            other_titles VARCHAR(255),
            connect TEXT,
            add_time TIMESTAMP NOT NULL,
            user_id INTEGER NOT NULL REFERENCES users(id),
            coord_id INTEGER NOT NULL REFERENCES coordinates(id),
            winter_level VARCHAR(10),
            summer_level VARCHAR(10),
            autumn_level VARCHAR(10),
            spring_level VARCHAR(10),
            status VARCHAR(20) DEFAULT 'new' CHECK (status IN ('new', 'pending', 'accepted', 'rejected')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS pereval_images (
            id SERIAL PRIMARY KEY,
            pereval_id INTEGER NOT NULL REFERENCES pereval_added(id) ON DELETE CASCADE,
            title VARCHAR(255) NOT NULL,
            image_data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    ]

    for query in sql_queries:
        cursor.execute(query)

    conn.commit()
    cursor.close()
    conn.close()
    print("Таблицы успешно созданы")

if __name__ == "__main__":
    init_database()