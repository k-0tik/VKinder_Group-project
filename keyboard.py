from vk_api.keyboard import VkKeyboard, VkKeyboardColor

def get_start_keyboard():
    keyboard = VkKeyboard(one_time=True)
    keyboard.add_button("Начать", color=VkKeyboardColor.POSITIVE)
    return keyboard.get_keyboard()

def get_main_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button("Следующий", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("В избранное", color=VkKeyboardColor.POSITIVE)
    keyboard.add_line()
    keyboard.add_button("Добавить в ЧС", color=VkKeyboardColor.NEGATIVE)
    keyboard.add_button('Список избранных', color=VkKeyboardColor.SECONDARY)
    return keyboard.get_keyboard()
