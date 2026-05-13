import os
import re

from PyQt5 import QtGui
from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QUrl, QSize, QSizeF
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer
from PyQt5.QtMultimediaWidgets import QVideoWidget, QGraphicsVideoItem
from PyQt5.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QVBoxLayout,
    QWidget, QListWidget, QListWidgetItem, QLineEdit, QBoxLayout, QGridLayout, QGraphicsView, QGraphicsScene,
)

from pandas.core.dtypes.inference import is_number

from configs import config


class VideoPlayerWidget(QWidget):
    def __init__(self, server, parent=None):
        super().__init__(parent)

        self.server = server
        self.index_of_video = 0

        self.graphics_view = QGraphicsView(self)
        self.scene = QGraphicsScene(self)
        self.graphics_view.setScene(self.scene)

        self.mediaPlayer = QMediaPlayer(None, QMediaPlayer.VideoSurface)
        self.video_item = QGraphicsVideoItem()
        self.scene.addItem(self.video_item)
        #self.videoWidget = QVideoWidget()
        self.mediaPlayer.setVideoOutput(self.video_item)
        self.zoom_factor = 1.0


        self.playButton = QPushButton()
        self.playButton.setEnabled(False)
        icon = self.style().standardIcon(QStyle.SP_MediaPlay)
        self.playButton.setIcon(icon)
        self.playButton.setIconSize(QSize(50,50))
        self.playButton.clicked.connect(self.play)

        self.positionSlider = QSlider(Qt.Horizontal)
        self.positionSlider.setRange(0, 0)
        self.positionSlider.sliderMoved.connect(self.setPosition)

        self.errorLabel = QLabel()
        self.errorLabel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)


        control_layout = QHBoxLayout()
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.addWidget(self.playButton)
        control_layout.addWidget(self.positionSlider)

        layout_player = QVBoxLayout()
        layout_player.addWidget(self.graphics_view)
        layout_player.addLayout(control_layout)
        layout_player.addWidget(self.errorLabel)

        setting_layout = QHBoxLayout()

        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["1.0x", "0.05x", "0.1x", "0.25x", "0.5x", "0.75x", "1.5x", "2.0x", "2.5x", "3.0x", "3.5x", "3.5x", "4.0x", "4.5x", "5.0x"])
        self.speed_combo.setFixedWidth(100)
        self.speed_combo.currentIndexChanged.connect(self.change_speed)
        self.speed_combo.move(0,0)

        self.button_plus = QPushButton("+", self)
        self.button_minus = QPushButton("-", self)

        self.button_plus.clicked.connect(self.jamp_plus)
        self.button_minus.clicked.connect(self.jamp_minus)

        self.button_plus.setFixedWidth(25)
        self.button_minus.setFixedWidth(25)
        layout_jamp_buttons = QVBoxLayout()
        layout_jamp_buttons.addWidget(self.button_plus)
        layout_jamp_buttons.addWidget(self.button_minus)
        self.textbox_jamp_value = QLineEdit(self)
        self.textbox_jamp_value.setFixedWidth(50)
        self.textbox_jamp_value.setText('10')
        setting_layout.addWidget(self.speed_combo)
        setting_layout.addWidget(self.textbox_jamp_value)
        setting_layout.addLayout(layout_jamp_buttons)
        setting_layout.addSpacing(1000)
        layout_player.addLayout(setting_layout)

        self.listVideos = QListWidget()
        self.listVideos.setFixedWidth(100)
        for item in config.VIDEOS:
            QListWidgetItem(item, self.listVideos)
        self.listVideos.itemClicked.connect(self.change_video)

        layout = QHBoxLayout()
        layout.addLayout(layout_player)
        layout.addWidget(self.listVideos)
        self.setLayout(layout)
        # Connect signals
        self.mediaPlayer.stateChanged.connect(self.mediaStateChanged)
        self.mediaPlayer.positionChanged.connect(self.positionChanged)
        self.mediaPlayer.durationChanged.connect(self.durationChanged)

        self.current_path_of_video = os.path.join(config.PATH_TO_VIDEO, config.VIDEOS[self.index_of_video])
        self.mediaPlayer.setMedia(QMediaContent(QUrl.fromLocalFile(self.current_path_of_video)))
        self.playButton.setEnabled(True)

        self.server.changePoint.signal.connect(self.on_clicked)

        self.mediaPlayer.positionChanged.connect(self.change_dot)
#r"E:\Urban\vid\test\Testing\19,03,24-Зембин-\100GOPRO\GOPR0463.MP4"
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Увеличиваем масштаб при двойном клике
            self.zoom_factor *= 1.3  # Увеличение масштаба на 50%
        if event.button() == Qt.RightButton:
            self.zoom_factor /= 1.3
        if self.zoom_factor < 1.0 or self.zoom_factor > 5.0:
            self.zoom_factor = 1.0

        self.scene.setSceneRect(0,0,self.graphics_view.width()*self.zoom_factor,self.graphics_view.height()*self.zoom_factor)
        self.video_item.setSize(QSizeF(self.graphics_view.width()*self.zoom_factor,self.graphics_view.height()*self.zoom_factor))

    def resizeEvent(self, event):
        self.video_item.setSize(QSizeF(self.graphics_view.width(), self.graphics_view.height()))
    def keyPressEvent(self, event):
        print(event.key())
        #if event.key() == QtCore.Qt.Key_Q:
        #    self._counter += 1
        #    self._label.setText('Клавиша Q нажата {} раз'.format(self._counter))
        event.accept()
    def jamp_plus(self):
        jamp_value = self.textbox_jamp_value.text()
        if re.match("^\d+?\.\d+?$", jamp_value) is None and jamp_value != '':
            self.jamp(int(jamp_value))
    def jamp_minus(self):
        jamp_value = self.textbox_jamp_value.text()
        if re.match("^\d+?\.\d+?$", jamp_value) is None:
            jamp_value = int('-'+jamp_value)
            self.jamp(jamp_value)
    def jamp(self, value):
        position = self.mediaPlayer.position()  + (value*1000)
        position = position  % 1060000
        self.mediaPlayer.setPosition(int(position))

    def change_speed(self):
        speed_value = float(self.speed_combo.currentText().replace("x", ""))  # Извлекаем значение скорости
        self.mediaPlayer.setPlaybackRate(speed_value)
    def on_clicked(self):
        position = self.server.number_point * 1000
        self.index_of_video = int(position/ 1060000)
        position = position  % 1060000
        self.set_media(config.VIDEOS[self.index_of_video])
        self.mediaPlayer.setPosition(int(position))
        self.play()

    def change_dot(self):
        seconds_current_video = round(self.mediaPlayer.position() / 1000, 0)
        seconds_all_video = (self.index_of_video * 1060) + seconds_current_video
        config.SECONDS_ALL_VIDEO = seconds_all_video
        self.server.change_dot(int(seconds_all_video))

    def change_video(self, clicked_item):
        self.change_color_current_video(clicked_item)
        self.set_media(clicked_item.text())
        self.index_of_video = config.VIDEOS.index(clicked_item.text())
        self.play()
    def set_media(self, vidio_name):
        self.current_path_of_video = os.path.join(config.PATH_TO_VIDEO, vidio_name)
        self.mediaPlayer.setMedia(QMediaContent(QUrl.fromLocalFile(self.current_path_of_video)))

    def change_color_current_video(self, clicked_item):
        for i in range(self.listVideos.count()):
            item = self.listVideos.item(i)
            item.setBackground(QtGui.QColor(255, 255, 255))
        clicked_item.setBackground(QtGui.QColor(234, 230, 202))

    def play(self):
        if self.mediaPlayer.state() == QMediaPlayer.PlayingState:
            self.mediaPlayer.pause()
        else:
            self.mediaPlayer.play()

    def mediaStateChanged(self, state):
        if self.mediaPlayer.state() == QMediaPlayer.PlayingState:
            self.playButton.setIcon(
                self.style().standardIcon(QStyle.SP_MediaPause)
            )
        else:
            self.playButton.setIcon(
                self.style().standardIcon(QStyle.SP_MediaPlay)
            )

    def positionChanged(self, position):
        self.positionSlider.setValue(position)

    def durationChanged(self, duration):
        self.positionSlider.setRange(0, duration)

    def setPosition(self, position):
        self.mediaPlayer.setPosition(position)
