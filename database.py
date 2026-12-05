import psycopg
from config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME

def get_db_connection():
    conn = psycopg.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    return conn


def init_database(conn):
    cursor = conn.cursor()

    with open('create_db.sql', 'r', encoding='utf-8') as sql_file:
        sql_script = sql_file.read()
    cursor.execute(sql_script)

    conn.commit()
    cursor.close()


def get_user_from_db(vk_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE vk_id = %s", (vk_id,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()
    return user


def save_user(vk_id, name, surname, age, gender, city, profile_link):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO users (vk_id, name, surname, age, gender, city, profile_link) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (vk_id, name, surname, age, gender, city, profile_link))
    id = cursor.fetchone()[0]
    conn.commit()

    cursor.close()
    conn.close()
    return id


def get_top_photos(candidate_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT attachment_key FROM user_photos WHERE user_id = %s ORDER BY likes_count DESC LIMIT 3",
                   (candidate_id,))
    top_photos = cursor.fetchall()

    cursor.close()
    conn.close()
    return top_photos


def find_candidate(user_id, target_gender, city, min_age, max_age):
    conn = get_db_connection()
    cursor = conn.cursor()

    request = """
        SELECT * FROM users 
        WHERE gender = %s AND city = %s AND (age BETWEEN %s AND %s) AND id != %s 
        AND id NOT IN (SELECT target_user_id FROM users_relations WHERE user_id = %s)
        ORDER BY RANDOM() LIMIT 1
    """

    cursor.execute(request, (target_gender, city, min_age, max_age, user_id, user_id,))
    candidate = cursor.fetchone()

    cursor.close()
    conn.close()
    return candidate


def add_relation(user_id, target_user_id, action):
    conn = get_db_connection()
    cursor = conn.cursor()

    is_fav = False
    is_black = False

    if action == 'favorite':
        is_fav = True
    elif action == 'blacklist':
        is_black = True

    request = """
        INSERT INTO users_relations (user_id, target_user_id, is_in_favorites, is_in_blacklist)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id, target_user_id)
        DO UPDATE SET
            is_in_favorites = EXCLUDED.is_in_favorites, 
            is_in_blacklist = EXCLUDED.is_in_blacklist;
    """

    cursor.execute(request, (user_id, target_user_id, is_fav, is_black))
    conn.commit()

    cursor.close()
    conn.close()
    return True


def get_favorites(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    result = []

    request = """
        SELECT users.id, users.name, users.surname, users.profile_link 
        FROM users
        JOIN users_relations ON users.id = users_relations.target_user_id
        WHERE users_relations.user_id = %s AND users_relations.is_in_favorites = TRUE
    """

    cursor.execute(request, (user_id,))
    favorites = cursor.fetchall()

    cursor.close()
    conn.close()

    for fav in favorites:
        fav_id = fav[0]
        photos = get_top_photos(fav_id)
        result.append({'user': fav, 'photos': photos})

    return result

def save_user_photos(user_id: int, photos: list[dict]):
    conn = get_db_connection()
    cursor = conn.cursor()
    for photo in photos:
        cursor.execute(
            """
            INSERT INTO user_photos (user_id, likes_count, attachment_key)
            VALUES (%s, %s, %s)
            ON CONFLICT (attachment_key) DO UPDATE SET likes_count = EXCLUDED.likes_count
            """,
            (user_id, photo['likes_count'], photo['attachment_key'])
        )
    conn.commit()
    cursor.close()
    conn.close()
    
