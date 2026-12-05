from datetime import datetime
import vk_api
from vk_api.exceptions import ApiError

class VkClient:
    def __init__(self, user_token: str):
        self.vk = vk_api.VkApi(token=user_token).get_api()

    def get_user_info(self, user_id: int):
        try:
            res = self.vk.users.get(
                user_ids=user_id,
                fields='bdate,sex,city'
            )
        except Exception as e:
            print(f"ОШИБКА VK API: {e}") 
            return None
        if not res:
            return None

        user = res[0]

        sex = user.get('sex')
        if sex == 1:
            gender = 'женский'
        elif sex == 2:
            gender = 'мужской'
        else:
            gender = None

        city_data = user.get('city')
        city = city_data.get('title') if city_data else None
        city_id = city_data.get('id') if city_data else None

        age = None
        bdate = user.get('bdate')
        if bdate and len(bdate.split('.')) == 3:
            birth_year = int(bdate.split('.')[2])
            age = datetime.today().year - birth_year

        return {
            'vk_id': user['id'],
            'name': user['first_name'],
            'surname': user['last_name'],
            'age': age,
            'gender': gender,
            'city': city,
            'city_id': city_id,
            'profile_link': f"https://vk.com/{user['id']}"
        }

    def get_city_id(self, city_name: str):
        res = self.vk.database.getCities(
            country_id=1,
            q=city_name,
            count=1
        )
        items = res.get('items')
        if items:
            first_city = items[0]
            return first_city['id'], first_city['title']
        return None, None

    def search_users(self, city_id: int, gender: str, age: int, offset: int = 0) -> list[dict]:
        if gender == 'мужской':
            target_sex = 1
            target_gender = 'женский'
        else:
            target_sex = 2
            target_gender = 'мужской'

        res = self.vk.users.search(
            city=city_id,
            sex=target_sex,
            age_from=age - 3,
            age_to=age + 3,
            has_photo=1,
            count=50,
            offset=offset,
            fields='is_closed,city,bdate'
        )

        candidates = []
        for item in res.get('items', []):
            if item.get('is_closed'):
                continue

            cand_age = age
            bdate = item.get('bdate')
            if bdate and len(bdate.split('.')) == 3:
                cand_age = datetime.today().year - int(bdate.split('.')[2])

            cand_city = item.get('city', {}).get('title', 'Не указан')

            candidates.append({
                'vk_id': item['id'],
                'name': item['first_name'],
                'surname': item['last_name'],
                'age': cand_age,
                'gender': target_gender,
                'city': cand_city,
                'profile_link': f"https://vk.com/{item['id']}"
            })

        return candidates

    def get_top_photos(self, owner_id: int) -> list[dict]:
        try:
            res = self.vk.photos.get(
                owner_id=owner_id,
                album_id='profile',
                extended=1
            )
        except ApiError:
            return []

        items = res.get('items', [])
        if not items:
            return []


        top_photos = sorted(
            items,
            key=lambda photo: photo['likes']['count'],
            reverse=True
        )[:3]

        result = []
        for photo in top_photos:
            result.append({
                'attachment_key': f"photo{owner_id}_{photo['id']}",
                'likes_count': photo['likes']['count']
            })

        return result
