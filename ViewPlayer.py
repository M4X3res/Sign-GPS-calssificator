import sys
from PyQt5.QtWidgets import QApplication
from ButtonsHandler import ButtonsHandler
import os


base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
if getattr(sys, 'frozen', False):
    application_path = sys._MEIPASS
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

class ViewPlayer(ButtonsHandler):
    def __init__(self):
        super().__init__()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = ViewPlayer()
    sys.exit(app.exec_())
