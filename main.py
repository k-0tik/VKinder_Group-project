from random import randrange
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
from config import GROUP_TOKEN, USER_TOKEN
from vk_client import VkClient
from database import get_db_connection, init_database, get_user_from_db, save_user
from keyboard import get_start_keyboard, get_main_keyboard


token = GROUP_TOKEN
vkclient = VkClient(USER_TOKEN)


user_states = {} # Будем хранить состояние пользователя тут, на случай если нужно будет запросить инфу

def write_msg(user_id, message, keyboard=None, attachment=None):
    params = {'user_id': user_id, 'message': message, 'random_id': randrange(10 ** 7)}
    if keyboard: 
        params['keyboard'] = keyboard
    if attachment: 
        params['attachment'] = attachment
        
    vk.method('messages.send', params)



if __name__ == "__main__":

    # Подключение к БД
    conn = get_db_connection() 
    # Создание табличек
    init_database(conn)
    conn.close()
    print("База данных готова к работе")

    # Инициализация клавиатуры
    get_start_keyboard()

    # "Прослушка" от бота
    vk = vk_api.VkApi(token=token)
    longpoll = VkLongPoll(vk)

    for event in longpoll.listen():
        if event.type == VkEventType.MESSAGE_NEW:

            if event.to_me:
                request = event.text

                if request == "Начать":
                    user = get_user_from_db(event.user_id)
                    if user:
                        write_msg(event.user_id, f"С возвращением, {event.user_id}!", keyboard=get_main_keyboard())
                    else:
                        user_info = vkclient.get_user_info(event.user_id)
                        if user_info['city'] and user_info['age']:
                            save_user(
                                user_info['vk_id'], user_info['name'], user_info['surname'], 
                                user_info['age'], user_info['gender'], user_info['city'], 
                                user_info['profile_link'])
                            write_msg(event.user_id, f"Привет, {event.user_id}!", keyboard=get_main_keyboard())
                        elif not user_info['city']:
                            # Если скрыта инфа про город на страничке
                            write_msg(event.user_id, f"Привет, {event.user_id}! Пожалуйста, укажи свой город")
                            user_states[event.user_id] = 'waiting_city'
                        elif not user_info['age']:
                            # Если скрыта инфа про возраст на страничке
                            write_msg(event.user_id, f"Привет, {event.user_id}! Пожалуйста, укажи свой возраст")
                            user_states[event.user_id] = 'waiting_age'
                elif request == "Следующий":
                    write_msg(event.user_id, "Ищу Дзынь..!")
                elif request == "В избранное":
                    write_msg(event.user_id, "Лайк!")
                elif request == "Добавить в ЧС":
                    write_msg(event.user_id, "Блокирую пользователя")
                else:
                    current_state = user_states.get(event.user_id)

                    if current_state == 'waiting_city':
                        user_info = vkclient.get_user_info(event.user_id)
                        user_info['city'] = request
                        save_user(
                        user_info['vk_id'], user_info['name'], user_info['surname'], 
                        user_info['age'], user_info['gender'], user_info['city'], 
                        user_info['profile_link'])
                        del user_states[event.user_id]
                        write_msg(event.user_id, "Город сохранен. Нажми 'Следующий', чтобы начать поиск.", keyboard=get_main_keyboard())
                    elif current_state == 'waiting_age':
                        user_info = vkclient.get_user_info(event.user_id)
                        user_info['age'] = int(request)
                        save_user(
                        user_info['vk_id'], user_info['name'], user_info['surname'], 
                        user_info['age'], user_info['gender'], user_info['city'], 
                        user_info['profile_link'])
                        del user_states[event.user_id]
                        write_msg(event.user_id, "Возраст сохранен. Нажми 'Следующий', чтобы начать поиск.", keyboard=get_main_keyboard())
                    else:
                        write_msg(event.user_id, "Не поняла вашего ответа...")