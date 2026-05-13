#! /usr/bin/env python
# -*- coding: utf-8 -*-
import copy
import os.path
import re

import cv2
import easyocr
import numpy as np
from skimage.color import rgb2gray
import difflib
from  LaneDetector import LaneDetector
from ultralytics import YOLO

import configs.config
from configs.sign_config import *
from utils import resource_path
reader = easyocr.Reader(['be'])


class Detector:
    def __init__(self):
        self.Conf_threshold = 0.5
        self.NMS_threshold = 0.5
        self.city_names = []
        self.COLORS = [(0, 255, 0), (0, 0, 255), (255, 0, 0),
                       (255, 255, 0), (255, 0, 255), (0, 255, 255)]
        self.class_name = []
        classes_file = resource_path("static/classes.txt")
        with open(classes_file, 'r', encoding='utf-8') as f:
            self.class_name = [cname.strip() for cname in f.readlines()]
        model_file = resource_path("CNN_side/best.pt")
        self.model = YOLO(model_file)  # Замените 'yolov8n.pt' на путь к вашей модели, если нужно
        self.counter = 0
        self.LaneDetector = LaneDetector()
    def find_rectangles(self, frame):
        results = self.model.predict(frame, iou=0.1, conf=0.5, imgsz=608, verbose=False)
        boxes = results[0].boxes.xyxy.cpu().numpy().astype(int)
        isSides = results[0].boxes.cls.cpu().numpy().astype(int)
        results = []
        for (isSide, box) in zip(isSides, boxes):
            isSide = not bool(isSide)
            w = box[2] - box[0]
            h = box[3] - box[1]
            box[2] = w
            box[3] = h

            minImg = self.__get_minImg(box, frame)

            img = cv2.resize(minImg, dsize=(32, 32))
            # img = rgb2gray(img)

            result = rube_modal.predict(img, conf=0.8)[0]
            #lll = float(result.probs.top1conf.cpu().numpy())
            #print(lll)
            if result and float(result.probs.top1conf.cpu().numpy()) > 0.7:
                class_name = result.names[np.argmax(result.probs.data.tolist())]
                #Инороировать пешеходный переход
                if class_name != "5.16.2":
                    if class_name == "7.13":
                        class_name = "7.13.1"
                    if class_name == "5.7.1-5.7.2":
                        class_name = "5.7.1"
                    res = self.__find_sign(img, class_name)
                    if res != -1:
                        text_on_sign = self.text_handler(minImg, res, class_name)

                        color = (0, 255, 0)  # self.COLORS[int(class_id) % len(self.COLORS)]
                        label = fr"{class_name}"

                        item = [box, color, label, class_name, res, text_on_sign, isSide]
                        results.append(item)

                        city_name = os.path.basename(configs.config.PATH_TO_GPX).replace(".gpx", "")

                        #path_to_cut_dirs = r"E:\Ur2\cut"
                        #path_to_cut_type = os.path.join(path_to_cut_dirs, res)
                        #if not os.path.isfile(path_to_cut_type):
                        #    os.makedirs(path_to_cut_type, exist_ok=True)
                        #img_name = f'{city_name}-{configs.config.VIDEOS[configs.config.INDEX_OF_VIDEO]}-{self.counter}-{res}.jpg'
                        #path_to_img = os.path.join(path_to_cut_type, img_name)
                        #cv2.imwrite(path_to_img, minImg)

                        #path_to_txt_dirs = r"E:\Ur2\txt"
                        #path_to_txt_type = os.path.join(path_to_txt_dirs, res)
                        #if not os.path.isfile(path_to_txt_type):
                        #    os.makedirs(path_to_txt_type, exist_ok=True)
                        #line = f'{configs.config.INDEX_OF_FRAME} {configs.config.VIDEOS[configs.config.INDEX_OF_VIDEO]} {box[0]} {box[1]} {w} {h} {configs.config.INDEX_OF_VIDEO} {res}'
                        #txt_name = f'{city_name}-{configs.config.INDEX_OF_FRAME} {configs.config.VIDEOS[configs.config.INDEX_OF_VIDEO]}.txt'
                        #path_to_txt = os.path.join(path_to_txt_type, txt_name)
                        #file = open(path_to_txt, "w")
                        #file.write(line)
                        #file.close()
        return results

    def remove_all_chars(self, input_string):
        return ''.join(char for char in input_string if char.isalnum())

    def find_similar_word(self, word, word_list):
        matches = difflib.get_close_matches(word, word_list)
        return matches

    def text_handler(self, minImg, res, class_name):
        text = ''
        if res in type_signs_with_text:
            text = self.read_text(minImg)
        if class_name in name_signs_city:
            text = self.read_text(minImg)
            text = self.remove_all_chars(text).lower()
            if self.city_names:
                text = difflib.get_close_matches(text, self.city_names)
            else:
                file_s = resource_path("static/cities_be.txt")
                with open(file_s, 'r', encoding='utf-8') as file:
                    # Читаем строки из файла и помещаем их в массив
                    lines = file.readlines()
                for line in lines:
                    self.city_names.append(line.replace('\n', '').lower())
                text = difflib.get_close_matches(text, self.city_names)
                pass
        if not text:
            return ""
        return text

    def read_text(self, minImg):
        result = reader.readtext(minImg)
        if len(result) == 0:
            return ""
            # оставить только цифры
            # result = re.sub(r'\D', '', result[0][1])
        return result[0][1]

    def __get_minImg(self, box, frame):
        x, y, w, h = box
        x1 = x + w
        y1 = y + h
        minImg = frame[y:y1, x:x1]
        return minImg

    def __find_sign(self, img, class_name):
        # Увеличиваем счетчик
        self.counter += 1
        # Инициализация переменной результата
        result_type = ""
        # Проверяем, есть ли модель для данного класса
        if class_name in model_dict:
            model = model_dict[class_name]
            model = model(img)[0]
            if float(model.probs.top1conf.cpu().numpy()) < 0.6:
                return -1
            result_type = model.names[np.argmax(model.probs.data.tolist())]
            # Обработка особых случаев для класса "treugolnik"
            if class_name == "treugolnik":
                model = model_dict["treugolnik"](img)[0]
                result_type = model.names[np.argmax(model.probs.data.tolist())]
                if result_type in sub_models:
                    sub_model = sub_models[result_type]
                    sub_model = sub_model(img)[0]
                    result_type = sub_model.names[np.argmax(sub_model.probs.data.tolist())]
        else:
            if class_name == "5.8":
                result_type = self.LaneDetector.find_signs(img)
            else:
                # Возвращаем тип из YOLO, если модели не найдены
                result_type = class_name

        # Если результат пустой, присваиваем "empty"
        if result_type == "":
            result_type = class_name
        return result_type
