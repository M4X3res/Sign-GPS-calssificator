import json
import os

import flask
import geojson
import gpxpy
import jinja2
from PyQt5.QtCore import pyqtSignal, QObject
from flask import Flask, request, send_from_directory, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO
from geojson import LineString, Feature, FeatureCollection
from engineio.async_drivers import threading
import requests

from utils import resource_path
from CoordinateCalculation import CoordinateCalculation
from GPXHandler import GPXHandler
from configs import config
from configs.sign_config import type_signs_with_text, codes_signs, signs_with_various_text, type_signs_city
from PIL import Image, ImageDraw, ImageFont

# Пути к ресурсам
TEMPLATES_DIR = resource_path("templates")
STATIC_DIR = resource_path("static")
SIGNS_DIR = resource_path("sings")
SIGNS_TEXT_DIR = resource_path("sings_text")
CLASSES_FILE = resource_path("static/classes.txt")

# Jinja environment
jinja_env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATES_DIR), autoescape=True)

class SignalChangePoint(QObject):
    signal = pyqtSignal()

class Server:
    def __init__(self):
        self.app = Flask(__name__, template_folder=TEMPLATES_DIR, static_folder=STATIC_DIR)
        CORS(self.app)
        self.number_point = 0
        self.changePoint = SignalChangePoint()
        self.GPXHandler = GPXHandler()
        self.socketio = SocketIO()
        self.socketio.init_app(self.app, cors_allowed_origins="*", async_mode="threading")

        @self.app.route('/')
        def index():
            template = jinja_env.get_template('index.html')
            return template.render()

        @self.app.route("/track")
        def get_track():
            result = []
            with open(config.PATH_TO_GPX, 'r', encoding='utf-8') as gpx_file:
                gpx = gpxpy.parse(gpx_file)
                for track in gpx.tracks:
                    for segment in track.segments:
                        for point in segment.points:
                            result.append([point.latitude, point.longitude])
            return result

        @self.app.route("/geojson")
        def get_geojson():
            with open(config.PATH_TO_GEOJSON, encoding='utf-8') as f:
                data = geojson.load(f)["features"]
                new_object = []
                for item in data:
                    arr = {
                        "coordinates": item["geometry"]["coordinates"],
                        "azimuth": float(item["properties"]["azimuth"]),
                        "type": item["properties"]["type"],
                        "id": item["properties"]["id"],
                        "description": item["properties"].get("SEM250", "")
                    }
                    new_object.append(arr)
                return new_object

        @self.app.route("/extra_layer")
        def extra_layer():
            with open(config.PATH_TO_EXTRA_LAYERS, encoding='utf-8') as f:
                data = geojson.load(f)["features"]
                buildings = []
                streets = []
                for item in data:
                    if item["properties"]['name'] == "ОТДЕЛЬНЫЕ СТРОЕНИЯ":
                        buildings.append(item)
                    elif item["properties"]['name'] == "РЕБРО":
                        streets.append(item)
                return {"buildings": buildings, "streets": streets}

        @self.app.route("/img_type/<image_id>")
        def get_img_type(image_id):
            # Если есть дефис, разделяем type и description
            if '-' in image_id:
                type_img, description = image_id.split('-')
                # Формируем путь через resource_path и os.path.join
                image_path = os.path.join(SIGNS_TEXT_DIR, f"V{type_img}-{description}.png")

                if type_img in signs_with_various_text:
                    if not os.path.exists(image_path) and description != '':
                        # Берём базовое изображение через resource_path
                        base_image_path = resource_path(f"sings_text/V{type_img}.png")
                        base_image = Image.open(base_image_path)

                        draw = ImageDraw.Draw(base_image)
                        font_size = 20
                        font_path = resource_path("assets/fonts/arial.ttf")
                        if type_img in type_signs_city:
                            font_size = 12
                        font = ImageFont.truetype(font_path, font_size)

                        # Позиция текста
                        if type_img == "8.2.2":
                            h = int(round(base_image.size[0] / 8, 0))
                            w = int(round(base_image.size[1] / 2, 0))
                        elif type_img in type_signs_city:
                            h = int(round(base_image.size[0] / 10, 0))
                            w = int(round(base_image.size[1] / 5, 0))
                        else:
                            h = int(round(base_image.size[0] / 3, 0))
                            w = int(round(base_image.size[1] / 3, 0))

                        # description может быть русским, Pillow корректно его отрисует
                        draw.text((h, w), description, fill="black", font=font)

                        # Сохраняем изображение, путь также безопасно формируем
                        base_image.save(image_path)

                return flask.send_file(image_path, as_attachment=True)

            else:
                # Без дефиса
                if 'V' in image_id:
                    image_path = os.path.join(SIGNS_DIR, image_id)
                else:
                    image_path = os.path.join(SIGNS_DIR, f"V{image_id}.png")
                return flask.send_file(image_path, as_attachment=True)

        @self.app.route("/create_new_line")
        def create_new_line():
            old_line = [float(item) for item in request.args.get('old_line').split(',')]
            new_coordinates =[float(item) for item in request.args.get('new_point').split(',')]
            new_line = CoordinateCalculation.calculate_new_line(old_line, new_coordinates)
            new_line = f'{round(new_line[1],7)},{round(new_line[0],7)}'
            return new_line

        @self.app.route("/save_track")
        def save_track():
            index_offset_track = int(request.args.get('index_offset_track'))
            self.GPXHandler.transform_file(index_offset_track)
            return str(index_offset_track)

        @self.app.route("/change_azimuth")
        def change_azimuth():
            second_line = [float(item) for item in request.args.get('line').split(",")]
            lon1, lat1, lon2, lat2 = second_line
            old_direction = CoordinateCalculation.calculate_direction(lon1, lat1, lon2, lat2)[0]
            return str(old_direction)

        @self.app.route("/jamp")
        def jamp():
            jamp_value = int(request.args.get('jampValue'))
            config.SECONDS_ALL_VIDEO += jamp_value
            self.number_point = config.SECONDS_ALL_VIDEO
            self.changePoint.signal.emit()
            self.change_dot(self.number_point)
            return str(self.number_point)

        @self.app.route("/switch_point")
        def switch_point():
            number_new_point = int(request.args.get('currentNumber'))
            self.number_point = number_new_point
            self.changePoint.signal.emit()
            self.change_dot(number_new_point)
            return str(number_new_point)

        @self.app.route("/all_img")
        def get_all_img():
            img_names = os.listdir(SIGNS_DIR)
            return img_names

        @self.app.route("/chack_type_existence")
        def chack_type_existence():
            sign_type = request.args.get('type')
            return str(sign_type in codes_signs)

        @self.app.route('/save_geojson', methods=['POST'])
        def receive_data():
            new_data = request.get_json()
            if new_data is None:
                return jsonify({'error': 'No data provided'}), 400
            features = []
            for item in new_data:
                line = LineString(item["line"])
                properties = {"type": item["type"], "azimuth": item["azimuth"], "id": item["id"], "code": int(codes_signs[item["type"]])}
                if item["type"] in type_signs_with_text:
                    properties['MVALUE'] = item["description"]
                    properties['SEM250'] = item["description"]
                features.append(Feature(geometry=line, properties=properties))
            feature_collection = FeatureCollection(features)
            with open(config.PATH_TO_GEOJSON, 'w', encoding='utf-8') as f:
                geojson.dump(feature_collection, f, skipkeys=False, ensure_ascii=False)
            return jsonify({'message': 'Data received successfully'}), 200

    def run(self):
        self.app.run(port=int(os.environ.get("PORT", 3000)))

    def change_dot(self, number):
        self.socketio.emit("change_dot", number)