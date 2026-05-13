#!/usr/bin/python
# -*- coding: cp1251 -*-
import cv2
import os
import pandas
from geojson import Feature, FeatureCollection, dump, LineString
from configs import config as config
from CoordinateCalculation import CoordinateCalculation
from Detector import Detector
from GPXHandler import GPXHandler
from Converter import Converter
from SignHandler import SignHandler
from Frame import Frame
from Turn import Turn
from configs import sign_config
from configs.sign_config import codes_signs

class View:
    def __init__(self):
        self.detector = Detector()
        self.classifier = [
            "parkovka",
            "treugolnik",
            "krug",
            "glavnaya doroga",
            "peshehodnyj perehod",
            "ostanovka i parkovka zapreshena",
            "viezd na dorogu s odnostorinnim dvizeniem >",
            "napravlenie dvizheniya po polosam",
            "ustupi dorogu",
            "red",
            "zhilaya zona",
            "tupik",
            "polosa dlya obshestvennogo transporta",
            "blue",
            "servises",
            "konec odnostoronnego dvizheniya",
            "tablichka |",
            "tablichka __",
            "ostanovka avtobusa tablichka",
            "doroga s odnostoronnim dvizheniem",
            "napravlenie glavnoj dorogi",
            "nachalo nas punkta bel s dom",
            "konec nas punkta bel s dom",
            "nachalo nas punkta bel",
            "konec nas punkta bel",
            "nachalo nas punkta sin",
            "konec nas punkta sin",
            "Sbros vseh ogranicheniu",
            "platnaua doroga"
        ]
        self.calculation = CoordinateCalculation()
        self.Converter = Converter()
        self.GPXHandler = GPXHandler()
        path_to_video = os.path.join(config.PATH_TO_VIDEO, config.VIDEOS[config.INDEX_OF_VIDEO])
        self.cap = cv2.VideoCapture(path_to_video)
        self.sign_handler = SignHandler()
        self.turn = Turn()
        for item in self.classifier:
            config.ClASSIFIER[item] = []

    def count_frames(self):
        for item in config.VIDEOS:
            cap = cv2.VideoCapture(os.path.join(config.PATH_TO_VIDEO, item))
            config.COUNT_FRAMES += cap.get(cv2.CAP_PROP_FRAME_COUNT)

    def create_line(self, h, name_sing):
        x1, y1, x2, y2 = self.calculation.get_line(config.INDEX_OF_GPS, h)

        line = LineString([(y1, x1), (y2, x2)])

        feature = Feature(geometry=line, properties={"type": name_sing, "id": config.INDEX_OF_SING, "code": int(codes_signs[name_sing])})
        config.FEATURES.append(feature)
        config.INDEX_OF_SING += 1

    def write_geoJson(self):
        feature_collection = FeatureCollection(config.FEATURES)
        with open(config.PATH_TO_GEOJSON, 'w', encoding='utf-8') as f:
            dump(feature_collection, f, skipkeys=False, ensure_ascii=False)

    def switch_video(self):
        if self.cap.get(cv2.CAP_PROP_FRAME_COUNT) <= config.INDEX_OF_FRAME:
            if len(config.VIDEOS) - 1 >= config.INDEX_OF_VIDEO + 1:
                config.INDEX_OF_VIDEO += 1
                self.cap = cv2.VideoCapture(config.PATH_TO_VIDEO + config.VIDEOS[config.INDEX_OF_VIDEO])
                config.INDEX_OF_FRAME = 0
                return False
            else:
                self.write_geoJson()
                return True

    def draw_rectangles(self, frame):
        rectangles = self.detector.find_rectangles(frame)
        frame_for_checking = []

        for box, color, label, name_sign, number_sign, text_on_sign, isSide in rectangles:
            if name_sign != 'peshehodnyj perehod':
                x, y, w, h = box
                x1, y1 = self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS)
                x1, y1 = self.Converter.coordinateConverter(x1, y1, "epsg:4326", "epsg:32635")

                object_frame = Frame()
                object_frame.x, object_frame.y = x, y
                object_frame.w, object_frame.h = w, h
                object_frame.name_sign = name_sign
                object_frame.latitude, object_frame.longitude = x1, y1
                object_frame.frame_number = int(config.COUNT_PROCESSED_FRAMES)
                object_frame.absolute_frame_number = int(config.INDEX_OF_All_FRAME)
                object_frame.number_sign = number_sign
                object_frame.text_on_sign = text_on_sign
                object_frame.isSide = isSide
                frame_for_checking.append(object_frame)

                cv2.rectangle(frame, box, color, 1)
                cv2.putText(frame, label, (box[0], box[1] - 10),
                            cv2.FONT_HERSHEY_COMPLEX, 0.5, color, 1)

        if self.turn.is_turn():
            self.turn.append_azimuths(self.GPXHandler.get_azimuth(config.INDEX_OF_GPS + 1))
            self.turn.append_coordinates(self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS + 1))
            self.turn.last_index_of_gps = config.INDEX_OF_GPS
            self.turn.frames.append(config.COUNT_PROCESSED_FRAMES)

        if frame_for_checking:
            self.turn = self.sign_handler.check_the_data_to_add(frame_for_checking, self.turn)
            if self.turn.coordinates:
                crossroad_points = self.calculation.calculation_four_dots(self.turn)

            for sign in self.turn.signs:
                if not getattr(sign, 'car_coordinates_x', None):
                    try:
                        sign.replace_car_coordinates(self.turn)
                    except Exception:
                        pass

                self.turn.update_sign_distance(sign)
                predicted_class, probs = self.turn.predict_sign_position(
                    sign,
                    sign_config.sign_classificator_model,
                    sign_config.sign_classificator_scaler,
                    sign_config.sign_classificator_le
                )
                sign.number = predicted_class
                if sign.number is not None and 0 <= int(sign.number) < len(crossroad_points):
                    lat, lon, *_ = crossroad_points[int(sign.number)]
                    sign.latitude, sign.longitude = lat, lon

        # rectangles = self.detector.find_rectangles(frame)
        #
        # detections = []
        # frame_for_checking = []
        # for box, color, label, name_sign, number_sign, text_on_sign, isSide in rectangles:
        #     if name_sign != 'peshehodnyj perehod':
        #         x, y, w, h = box
        #         detections.append([x, y, w, h])
        #
        #         x1, y1 = self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS)
        #         x1, y1 = self.Converter.coordinateConverter(x1, y1,"epsg:4326", "epsg:32635")
        #
        #         object_frame = Frame()
        #         object_frame.x = x
        #         object_frame.y = y
        #         object_frame.w = w
        #         object_frame.h = h
        #         object_frame.name_sign = name_sign
        #         object_frame.latitude = x1
        #         object_frame.longitude = y1
        #         object_frame.frame_number = int(config.COUNT_PROCESSED_FRAMES)
        #         object_frame.absolute_frame_number = int(config.INDEX_OF_All_FRAME)
        #         object_frame.number_sign = number_sign
        #         object_frame.text_on_sign = text_on_sign
        #         object_frame.isSide = isSide
        #         frame_for_checking.append(object_frame)
        #
        #         cv2.rectangle(frame, box, color, 1)
        #         cv2.putText(frame, label, (box[0], box[1] - 10),
        #                    cv2.FONT_HERSHEY_COMPLEX, 0.5, color, 1)
        # #if rectangles:
        # if self.turn.is_turn():
        #     self.turn.append_azimuths(self.GPXHandler.get_azimuth(config.INDEX_OF_GPS + 1))
        #     self.turn.append_coordinates(self.GPXHandler.get_current_coordinate(config.INDEX_OF_GPS + 1))
        #     self.turn.last_index_of_gps = config.INDEX_OF_GPS
        #     self.turn.frames.append(config.COUNT_PROCESSED_FRAMES)
        # if frame_for_checking:
        #     self.turn = self.sign_handler.check_the_data_to_add(frame_for_checking, self.turn)
        #
        #     if self.turn.signs is not None:
        #         for sign in self.turn.signs:
        #             if not getattr(sign, 'car_coordinates_x', None):
        #                 try:
        #                     # Метод Sign.replace_car_coordinates заполнит car_coordinates из turn.coordinates
        #                     sign.replace_car_coordinates(self.turn)
        #                 except Exception:
        #                     pass
        #
        #             self.turn.update_sign_distance(sign)
        #
        #         for index in range(len(self.turn.signs)):
        #             model = load_model(MODEL_FILE)
        #
        #             scaler = joblib.load(SCALER_FILE)
        #             le = joblib.load(LE_FILE)
        #
        #             example_features = [self.turn.signs[index].pixel_coordinates_x[0],
        #                                 self.turn.signs[index].pixel_coordinates_y[0],
        #                                 self.turn.signs[index].h[0],
        #                                 self.turn.signs[index].w[0],
        #                                 self.turn.signs[index].car_coordinates_x[0],
        #                                 self.turn.signs[index].car_coordinates_y[0],
        #                                 self.turn.signs[index].absolute_frame_numbers[0],
        #                                 self.turn.signs[index].frame_numbers[0],
        #                                 self.turn.signs[index].azimuth,
        #                                 self.turn.signs[index].distance]
        #
        #             example_features = np.array(example_features, dtype=float).reshape(1, -1)
        #             features_scaled = scaler.transform(example_features)
        #
        #             probabilities = model.predict(features_scaled, verbose=0)
        #
        #             predicted_index = self.turn.resolve_with_distance(probabilities, self.turn.signs[index].distance)
        #
        #             predicted_class = le.inverse_transform([predicted_index])[0]
        #
        #             self.turn.signs[index].number = predicted_class
        #             crossroad_points = self.calculation.calculation_four_dots(self.turn)
        #             for sign in self.turn.signs:
        #                 if sign.number is not None:
        #                     idx = int(sign.number)
        #                     if 0 <= idx < len(crossroad_points):
        #                         lat, lon = crossroad_points[idx][0], crossroad_points[idx][1]
        #                         sign.latitude = lat
        #                         sign.longitude = lon

            # with open("data.csv", "rb") as f:
            #     if os.path.getsize("data.csv") < 2:
            #         f.seek(0)
            #     else:
            #         f.seek(-2,2)
            #         while f.read(1) != b"\n" and f.tell()>1:
            #             f.seek(-2,1)
            #         line = f.readline().decode("utf-8")
            #         if line:
            #             mass = line.strip().split(",")
            #             last_line = ",".join(map(str, mass))
            #             last_line.strip()
            #
            # if self.turn.signs is not None:
            #     for index in range(len(self.turn.signs)):
            #
            #         data = [{"number": self.turn.signs[index].number,
            #                  "pixel_coordinates_x": self.turn.signs[index].pixel_coordinates_x[0],
            #                  "pixel_coordinates_y": self.turn.signs[index].pixel_coordinates_y[0],
            #                  "h": self.turn.signs[index].h[0], "w": self.turn.signs[index].w[0],
            #                  "car_coordinates_x": self.turn.signs[index].car_coordinates_x[0],
            #                  "car_coordinates_y": self.turn.signs[index].car_coordinates_y[0],
            #                  "absolute_frame_numbers": self.turn.signs[index].absolute_frame_numbers[0],
            #                  "frame_numbers": self.turn.signs[index].frame_numbers[0],
            #                  "azimuth": self.turn.signs[index].azimuth, "distance": self.turn.signs[index].distance}]
            #
            #         databuf = [self.turn.signs[index].number, self.turn.signs[index].pixel_coordinates_x[0],
            #                    self.turn.signs[index].pixel_coordinates_y[0], self.turn.signs[index].h[0],
            #                    self.turn.signs[index].w[0], self.turn.signs[index].car_coordinates_x[0],
            #                    self.turn.signs[index].car_coordinates_y[0], self.turn.signs[index].absolute_frame_numbers[0],
            #                    self.turn.signs[index].frame_numbers[0], self.turn.signs[index].azimuth, self.turn.signs[index].distance]
            #
            #         datastr = ",".join(map(str, databuf))
            #         datastr.strip()
            #         print(datastr)
            #         print(last_line)
            #         print(datastr == last_line)
            #         if datastr != last_line:
            #             df = pandas.DataFrame(data)
            #             df.to_csv("data.csv", index=False, mode="a", header=False)
            #             #name = f'{config.VIDEOS[config.INDEX_OF_VIDEO]}_{config.INDEX_OF_FRAME}.jpg'
            #             name = f'{config.VIDEOS[config.INDEX_OF_VIDEO]}_{self.turn.signs[index].absolute_frame_numbers[0]}_{self.turn.signs[index].frame_numbers[0]}.jpg'
            #             path = os.path.join(r'E:\Ur2\crossroads', name)
            #             cv2.imwrite(path, frame)
            #             if self.detector.find_rectangles(frame):
            #                 cv2.imwrite(path, frame)


        return rectangles
