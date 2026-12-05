from random import randrange
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

from config import GROUP_TOKEN, USER_TOKEN
from vk_client import VkClient
from keyboard import get_start_keyboard, get_main_keyboard
from database import (
    get_db_connection,
    init_database,
    get_user_from_db,
    save_user,
    save_user_photos,
    get_top_photos,
    find_candidate,
    add_relation,
    get_favorites,
)

def send_msg(vk, user_id: int, message: str, keyboard=None, attachment: str = None):
    params = {
        'user_id': user_id,
        'message': message,
        'random_id': randrange(10 ** 7),
    }
    if keyboard:
        params['keyboard'] = keyboard
    if attachment:
        params['attachment'] = attachment
    vk.messages.send(**params)

def load_more_candidates(vk_client: VkClient, city_id: int, gender: str, age: int, offset: int) -> int:
    candidates = vk_client.search_users(
        city_id=city_id,
        gender=gender,
        age=age,
        offset=offset,
    )
    for cand in candidates:
        existing = get_user_from_db(cand['vk_id'])
        if existing:
            cand_db_id = existing[0]
        else:
            cand_db_id = save_user(
                vk_id=cand['vk_id'],
                name=cand['name'],
                surname=cand['surname'],
                age=cand['age'],
                gender=cand['gender'],
                city=cand['city'],
                profile_link=cand['profile_link'],
            )
        photos = vk_client.get_top_photos(cand['vk_id'])
        if photos:
            save_user_photos(cand_db_id, photos)

    return offset + len(candidates)

def main():
    conn = get_db_connection()
    init_database(conn)

    vk_session = vk_api.VkApi(token=GROUP_TOKEN)
    vk = vk_session.get_api()
    longpoll = VkLongPoll(vk_session)
    vk_client = VkClient(USER_TOKEN)

    user_states = {}
    print('Бот VKinder запущен...')

    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW or not event.to_me:
            continue

        vk_id = event.user_id
        text = event.text.strip()
        text_lower = text.lower()

        if vk_id not in user_states:
            user_states[vk_id] = {'offset': 0, 'current_target_id': None, 'step': None}
        state = user_states[vk_id]


        if state.get('step') == 'ask_age':
            if not text.isdigit() or not (14 <= int(text) <= 99):
                send_msg(vk, vk_id, 'Введите корректный возраст числом (например, 25):')
                continue
            state['age'] = int(text)
            state['step'] = None
            text_lower = 'начать'

        elif state.get('step') == 'ask_gender':
            if text_lower not in ('мужской', 'женский'):
                send_msg(vk, vk_id, 'Напишите ваш пол: «мужской» или «женский»:')
                continue
            state['gender'] = text_lower
            state['step'] = None
            text_lower = 'начать'

        elif state.get('step') == 'ask_city':
            city_id, city_title = vk_client.get_city_id(text)
            if not city_id:
                send_msg(vk, vk_id, 'Город не найден. Введите название точнее:')
                continue
            state['city_id'] = city_id
            state['city'] = city_title
            state['step'] = None
            text_lower = 'начать'


            if text_lower in ('начать', 'привет', 'старт'):
                info = vk_client.get_user_info(vk_id)
                if not info:
                    send_msg(vk, vk_id, 'Не удалось получить данные профиля ВК.')
                    continue

                age = state.get('age') or info['age']
                gender = state.get('gender') or info['gender']
                city = state.get('city') or info['city']
                city_id = state.get('city_id') or info['city_id']

                if not age:
                    state['step'] = 'ask_age'
                    send_msg(vk, vk_id, 'В профиле скрыт год рождения. Укажите ваш возраст:')
                    continue
                if not gender:
                    state['step'] = 'ask_gender'
                    send_msg(vk, vk_id, 'В профиле не указан пол. Напишите «мужской» или «женский»:')
                    continue
                if not city or not city_id:
                    state['step'] = 'ask_city'
                    send_msg(vk, vk_id, 'В профиле не указан город. Введите ваш город:')
                    continue

                db_user = get_user_from_db(vk_id)
                if db_user:
                    db_id = db_user[0]
                else:
                    db_id = save_user(
                        vk_id=vk_id,
                        name=info['name'],
                        surname=info['surname'],
                        age=age,
                        gender=gender,
                        city=city,
                        profile_link=info['profile_link'],
                    )

                state.update({
                    'db_id': db_id,
                    'age': age,
                    'gender': gender,
                    'city': city,
                    'city_id': city_id,
                })

                send_msg(
                    vk,
                    vk_id,
                    f'Привет, {info["name"]}! Нажми «Следующий», чтобы начать поиск.',
                    keyboard=get_main_keyboard(),
                )


            elif text_lower == 'следующий':
                if 'db_id' not in state:
                    send_msg(vk, vk_id, 'Нажмите «Начать».', keyboard=get_start_keyboard())
                    continue

                target_gender = 'женский' if state['gender'] == 'мужской' else 'мужской'
                min_age = max(18, state['age'] - 3)
                max_age = state['age'] + 3

                candidate = find_candidate(
                    user_id=state['db_id'],
                    target_gender=target_gender,
                    city=state['city'],
                    min_age=min_age,
                    max_age=max_age,
                )

                if not candidate:
                    state['offset'] = load_more_candidates(
                        vk_client=vk_client,
                        city_id=state['city_id'],
                        gender=state['gender'],
                        age=state['age'],
                        offset=state['offset'],
                    )
                    candidate = find_candidate(
                        user_id=state['db_id'],
                        target_gender=target_gender,
                        city=state['city'],
                        min_age=min_age,
                        max_age=max_age,
                    )

                if not candidate:
                    send_msg(vk, vk_id, 'Анкеты по вашим параметрам закончились.', keyboard=get_main_keyboard())
                    continue

                cand_db_id = candidate[0]
                state['current_target_id'] = cand_db_id

                photos_rows = get_top_photos(cand_db_id)
                attachments = ','.join(row[0] for row in photos_rows)

                msg = f'{candidate[2]} {candidate[3]}, {candidate[4]}\n{candidate[7]}'
                send_msg(vk, vk_id, msg, keyboard=get_main_keyboard(), attachment=attachments)


            elif text_lower == 'в избранное':
                target_id = state.get('current_target_id')
                if not target_id or 'db_id' not in state:
                    send_msg(vk, vk_id, 'Сначала нажмите «Следующий».', keyboard=get_main_keyboard())
                    continue
            add_relation(state['db_id'], target_id, 'favorite')
            send_msg(vk, vk_id, 'Добавлено в избранное!', keyboard=get_main_keyboard())


        elif text_lower == 'добавить в чс':
            target_id = state.get('current_target_id')
            if not target_id or 'db_id' not in state:
                send_msg(vk, vk_id, 'Сначала нажмите «Следующий».', keyboard=get_main_keyboard())
                continue

            add_relation(state['db_id'], target_id, 'blacklist')
            send_msg(vk, vk_id, 'Добавлено в чёрный список.', keyboard=get_main_keyboard())


        elif text_lower == 'список избранных':
            if 'db_id' not in state:
                send_msg(vk, vk_id, 'Нажмите «Начать».', keyboard=get_start_keyboard())
                continue

            favorites = get_favorites(state['db_id'])
            if not favorites:
                send_msg(vk, vk_id, 'Список избранных пуст.', keyboard=get_main_keyboard())
                continue

            send_msg(vk, vk_id, 'Ваши избранные анкеты:')
            for item in favorites:
                user_row = item['user']
                photos_rows = item['photos']
                attachments = ','.join(row[0] for row in photos_rows)
                msg = f'{user_row[1]} {user_row[2]}\n{user_row[3]}'
                send_msg(vk, vk_id, msg, keyboard=get_main_keyboard(), attachment=attachments)

        else:
            send_msg(
                vk,
                vk_id,
                'Используйте кнопки ниже:',
                keyboard=get_main_keyboard() if 'db_id' in state else get_start_keyboard(),
            )
if __name__ == '__main__':
    main()
