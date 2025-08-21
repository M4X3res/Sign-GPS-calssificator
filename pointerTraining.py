import pyautogui
import time
import random

INTERVAL = 300

while True:
    x, y = pyautogui.position()
    offset_x = random.randint(-15,15)
    offset_y = random.randint(-15, 15)

    duration = random.uniform(0.1, 0.4)

    pyautogui.moveTo(x+offset_x, y+offset_y, duration=duration)

    time.sleep(random.uniform(0.5, 1.5))
    pyautogui.moveTo(x,y,duration)

    time.sleep(INTERVAL)