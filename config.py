import os
from dotenv import load_dotenv

load_dotenv()

GROUP_TOKEN = os.getenv("GROUP_TOKEN")
USER_TOKEN = os.getenv("USER_TOKEN")

DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", 5432)
if not GROUP_TOKEN or not USER_TOKEN:
    raise ValueError("не заданы GROUP_TOKEN или USER_TOKEN")


# # Код для проверки токена

# import requests


# class VK:

#    def __init__(self, access_token, user_id, version='5.199'):
#        self.token = access_token
#        self.id = user_id
#        self.version = version
#        self.params = {'access_token': self.token, 'v': self.version}


#    def users_info(self):
#        url = 'https://api.vk.com/method/users.get'
#        params = {'user_ids': self.id}
#        response = requests.get(url, params={**self.params, **params})
#        return response.json()

# access_token = USER_TOKEN
# user_id = ''
# vk = VK(access_token, user_id)

# print(vk.users_info())