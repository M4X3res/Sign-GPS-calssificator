import csv

import pandas

from configs import config
from GPXHandler import GPXHandler

from Converter import Converter
import math
from configs import config
import numpy as np
class Turn:
    def __init__(self):
        self.signs = []
        self.signs_dict = {}
        self.GPXHandler = GPXHandler()
        self.coordinates = []
        self.azimuths = []
        self.was_there_turn = False
        self.turn_directions = 'straight'
        self.turn_distance = 0
        self.frames = []
        self.segment_length = 0
        self.Converter = Converter()
        self.last_index_of_gps = 0
    def clean(self):
        self.signs = []
        self.signs_dict = {}
        self.coordinates = []
        self.azimuths = []
        self.was_there_turn = False
        self.turn_directions = 'straight'
        self.turn_distance = 0
        self.frames = []
        self.segment_length = 0
        self.last_index_of_gps = 0


    def append_azimuths(self, item):
        if not self.azimuths:
            self.azimuths.append(self.GPXHandler.get_azimuth(config.INDEX_OF_GPS))
            self.azimuths.append(item)
        else:
            if item != self.azimuths[-1]:
                self.azimuths.append(item)
    def set_direction_signs(self):
        for index in range(len(self.signs)):
            self.signs[index].is_turn = True
            self.signs[index].turn_directions = self.turn_directions
    def append_coordinates(self, item):
        if not self.coordinates:
            self.coordinates.append(self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS))
            self.coordinates.append(item)
        else:
            if item != self.coordinates[-1]:
                self.coordinates.append(item)

    #TEST
    def is_duplicate_location(self, new_sign, radius_meters=50):
        """
        Проверяет, есть ли уже знак с таким же number_sign
        в радиусе radius_meters от new_sign.
        """
        if not hasattr(self, "signs") or not self.signs:
            return False

        for sign in self.signs:
            if sign.latitude is not None and sign.longitude is not None:
                distance = self.calculate_distance(
                    sign.latitude, sign.longitude,
                    new_sign.latitude, new_sign.longitude
                )
                # проверка радиуса и номера знака
                if distance <= radius_meters and sign.number_sign == new_sign.number_sign:
                    return True
        return False
    #TEST

    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """
        Haversine: расстояние в метрах между двумя GPS (lat, lon) в градусах.
        """
        R = 6371000.0  # радиус Земли в метрах
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)

        a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return R * c

    def update_sign_distance(self, sign):
        """
        Обновляет sign.distance (в метрах).
        Логика:
         - если у Sign есть car_coordinates (EPSG:32635), берем последнюю точку и конвертируем в lat/lon;
         - затем вычисляем расстояние до начала поворота (self.coordinates[0]) если она есть,
           иначе — расстояние до текущей точки GPXHandler.get_current_coordinate(config.INDEX_OF_GPS).
        """
        # 1) получаем координату знака в WGS84 (lat, lon)
        lat_sign = None
        lon_sign = None

        # Если Sign хранит координаты автомобиля в проекции (car_coordinates_x/y) — берем последнюю
        if getattr(sign, 'car_coordinates_x', None) and getattr(sign, 'car_coordinates_y', None):
            try:
                x = sign.car_coordinates_x[-1]
                y = sign.car_coordinates_y[-1]
                # Converter возвращает (lat, lon) при трансформации из epsg:32635 -> epsg:4326
                lat_sign, lon_sign = self.Converter.coordinateConverter(x, y, "epsg:32635", "epsg:4326")
            except Exception:
                lat_sign = lon_sign = None

        # В fallback — если Sign имеет поля gps_lat/gps_lon (редко), используем их
        if lat_sign is None or lon_sign is None:
            if hasattr(sign, 'gps_lat') and hasattr(sign, 'gps_lon'):
                lat_sign = getattr(sign, 'gps_lat')
                lon_sign = getattr(sign, 'gps_lon')

        # Если не удалось получить координаты знака — ставим None и выходим
        if lat_sign is None or lon_sign is None:
            sign.distance = None
            return

        # 2) определяем точку отсчёта: начало поворота, если есть, иначе текущая GPX точка
        if self.coordinates and len(self.coordinates) > 0:
            ref_lat, ref_lon = self.coordinates[0]  # Turn.append_coordinates добавляет GPX в WGS84
        else:
            ref_lat, ref_lon = self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS)

        # 3) считаем расстояние (метры) и записываем в sign.distance
        try:
            sign.distance = round(self.calculate_distance(ref_lat, ref_lon, lat_sign, lon_sign), 3)
        except Exception:
            sign.distance = None

    def is_turn(self):
        # TODO Сделать чтобы не учитывала точки ближе метра
        delta = self.GPXHandler.get_azimuth(config.INDEX_OF_GPS + 1) - self.GPXHandler.get_azimuth(config.INDEX_OF_GPS)
        is_turn = 355 > abs(delta) > 10
        if is_turn:
            if abs(delta) > 300:
                if delta < 0:
                    self.turn_directions = 'right'
                else:
                    self.turn_directions = 'left'
            else:
                if delta < 0:
                    self.turn_directions = 'left'
                else:
                    self.turn_directions = 'right'
            self.was_there_turn = True
            return True
        else:
            return False

    def handle_turn(self):
        self.segment_length = len(self.frames) / 3
        for index in range(len(self.signs)):
            if len(self.signs[index].frame_numbers) > 3:
                self.signs[index].number = self.handle_sing(self.signs[index])

    def handle_sing(self, sign):
        max_size = self.calculation_max_size(sign)
        min_size = self.calculation_min_size(sign)
        coefficient_frames = self.calculation_coefficient_frames(sign, min_size, max_size)

        if self.calculation_different_x(sign) > 1000 and coefficient_frames > 150:
            return 7
        else:
            if sign.frame_numbers[-1] in self.frames:
                sign.distance = self.frames.index(sign.frame_numbers[-1])
            else:
                sign.distance = -1
                return 2
            if (sign.distance / (self.segment_length)) >= 2:
                if  self.turn_directions == 'right':
                    if sign.pixel_coordinates_x[1] - sign.pixel_coordinates_x[-2] < 0:
                        return 7
                if coefficient_frames < 150:
                    return 5
                else:
                    return 8
            # TODO dangerous construction

            if sign.pixel_coordinates_x[1] - sign.pixel_coordinates_x[-2] > 0:
                if sign.turn_directions == "left":
                    return 8
                elif coefficient_frames > 250:
                    return 7
            elif self.turn_directions == "right" and coefficient_frames > 150:
                return 7

            coefficient_size = self.calculation_coefficient_size(min_size, max_size)
            if coefficient_size < 5:
                return 5
            else:
                if coefficient_frames > 250:
                    return 2
                elif coefficient_frames < 150:
                    return 5
                elif max(sign.h) < 100:
                    return 5
                else:
                    return 2  # "out of categories"

    def resolve_with_distance(self, probs, distance):
        #probabilities = np.array(probs)
        best_idx = int(np.argmax(probs))
        sorted_probs = np.sort(probs[0])[::-1]
        # проверяем спорный случай
        if sorted_probs[0] - sorted_probs[1] < 0.15 and distance is not None:
            if distance < 10:  # ближние знаки (порог можно подобрать)
                return 0 if probs[0][0] > probs[0][3] else 3
            else:  # дальние
                return 1 if probs[0][1] > probs[0][2] else 2
        return best_idx

    def predict_sign_position(self, sign, model, scaler, le):

        features = [
            sign.pixel_coordinates_x[0],
            sign.pixel_coordinates_y[0],
            sign.h[0], sign.w[0],
            sign.car_coordinates_x[0], sign.car_coordinates_y[0],
            sign.absolute_frame_numbers[0],
            sign.frame_numbers[0],
            sign.azimuth,
            sign.distance
        ]
        features = np.array(features, dtype=float).reshape(1, -1)
        features_scaled = scaler.transform(features)

        probabilities = model.predict(features_scaled, verbose=0)
        predicted_index = self.resolve_with_distance(probabilities, sign.distance)
        predicted_class = le.inverse_transform([predicted_index])[0]
        return predicted_class, probabilities

    def calculation_different_x(self, sing):
        return sing.pixel_coordinates_x[-2] - min(sing.pixel_coordinates_x)
    def calculation_max_size(self, sing):
        max_index = sing.w.index(max(sing.w))
        return sing.w[max_index] * sing.h[max_index]

    def calculation_min_size(self, sing):
        min_index = sing.w.index(min(sing.w))
        return sing.w[min_index] * sing.h[min_index]
    def calculation_coefficient_frames(self, sign, min_size, max_size):
        return round((max_size - min_size) / len(sign.frame_numbers),0)

    def calculation_coefficient_size(self, min_size, max_size):
        return round(max_size/min_size,1)

    def arr_to_dict(self):
        for item in self.signs:
            if int(item.azimuth) in self.signs_dict:
                self.signs_dict[int(item.azimuth)].append(item)
            else:
                self.signs_dict[int(item.azimuth)] = [item]

    def add_points(self):
        count_points = 3
        coordinate_offset = 2
        for index in range(count_points):
            index_of_gpx = self.last_index_of_gps + index + coordinate_offset
            self.append_coordinates( self.GPXHandler.get_current_coordinate( index_of_gpx))
            self.append_azimuths(self.GPXHandler.get_azimuth(index_of_gpx))
