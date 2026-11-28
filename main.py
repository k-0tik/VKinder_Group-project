from database import get_db_connection, init_database

if __name__ == "__main__":

    # Подключение к БД
    conn = get_db_connection() 
    # Создание табличек
    init_database(conn)
    conn.close()
    print("База данных готова к работе")