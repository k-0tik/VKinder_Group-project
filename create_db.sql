CREATE table if not EXISTS users (
    id SERIAL PRIMARY KEY,
    vk_id BIGINT UNIQUE NOT NULL,
    name VARCHAR(50) NOT NULL,
    surname VARCHAR(50) NOT NULL,
    age INTEGER NOT NULL,
    gender VARCHAR(10) NOT NULL CHECK (gender IN ('женский', 'мужской')),
    city VARCHAR(50) NOT NULL,
    profile_link TEXT NOT NULL
);

CREATE table if not EXISTS user_photos (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    likes_count INTEGER NOT NULL DEFAULT 0,
    attachment_key VARCHAR(100) UNIQUE NOT NULL,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE if not EXISTS users_relations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    target_user_id INTEGER NOT NULL,
    is_in_favorites BOOLEAN NOT NULL DEFAULT FALSE,
    is_in_blacklist BOOLEAN NOT NULL DEFAULT FALSE,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE CASCADE,

    CONSTRAINT unique_user_target UNIQUE (user_id, target_user_id),
    CONSTRAINT check_is_favorite_blacklist CHECK (NOT (is_in_favorites = TRUE AND is_in_blacklist = TRUE))
);