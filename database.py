import psycopg

def get_db_connection():
    conn = psycopg.connect(
        host='localhost',
        dbname='vkinder_db',
        user='postgres',
        password='postgres',
        port='5432'
    )
    return conn


def init_database(conn):
    cursor = conn.cursor()

    with open('create_db.sql', 'r', encoding='utf-8') as sql_file:
        sql_script = sql_file.read()

    cursor.execute(sql_script)

    conn.commit()
    cursor.close()

# def get_user_from_db():
#     return 'бубубубубебебебе'

# def add_to_favorites():
#     return 'бубубубубебебебе'

# def add_to_blacklist():
#     return 'бубубубубебебебе'