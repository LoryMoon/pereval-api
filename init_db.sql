-- Улучшенная нормализованная структура БД для перевалов

-- Таблица пользователей
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    fam VARCHAR(100) NOT NULL,
    name VARCHAR(100) NOT NULL,
    otc VARCHAR(100),
    phone VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица координат
CREATE TABLE IF NOT EXISTS coordinates (
    id SERIAL PRIMARY KEY,
    latitude DECIMAL(10, 6) NOT NULL,
    longitude DECIMAL(10, 6) NOT NULL,
    height INTEGER NOT NULL
);

-- Таблица перевалов
CREATE TABLE IF NOT EXISTS pereval_added (
    id SERIAL PRIMARY KEY,
    beauty_title VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    other_titles VARCHAR(255),
    connect TEXT,
    add_time TIMESTAMP NOT NULL,

    -- Внешние ключи
    user_id INTEGER NOT NULL REFERENCES users(id),
    coord_id INTEGER NOT NULL REFERENCES coordinates(id),

    -- Уровни сложности (ранее хранились в JSON)
    winter_level VARCHAR(10),
    summer_level VARCHAR(10),
    autumn_level VARCHAR(10),
    spring_level VARCHAR(10),

    -- Статус модерации
    status VARCHAR(20) DEFAULT 'new' CHECK (status IN ('new', 'pending', 'accepted', 'rejected')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица изображений
CREATE TABLE IF NOT EXISTS pereval_images (
    id SERIAL PRIMARY KEY,
    pereval_id INTEGER NOT NULL REFERENCES pereval_added(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    image_data TEXT, -- В реальном приложении лучше хранить путь к файлу или использовать облачное хранилище
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для улучшения производительности
CREATE INDEX IF NOT EXISTS idx_pereval_user_id ON pereval_added(user_id);
CREATE INDEX IF NOT EXISTS idx_pereval_status ON pereval_added(status);
CREATE INDEX IF NOT EXISTS idx_pereval_title ON pereval_added(title);
CREATE INDEX IF NOT EXISTS idx_images_pereval_id ON pereval_images(pereval_id);
CREATE INDEX IF NOT EXISTS idx_user_email ON users(email);

