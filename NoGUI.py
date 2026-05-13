import os
import sys
import cv2
from concurrent.futures import ThreadPoolExecutor, as_completed
from PyQt5.QtWidgets import QApplication, QFileDialog
from tqdm import tqdm

from View import View
from configs import config


def reset_config():
    """Сброс глобальных переменных между обработкой папок"""
    config.INDEX_OF_VIDEO = 0
    config.INDEX_OF_FRAME = 0
    config.COUNT_PROCESSED_FRAMES = 0
    config.INDEX_OF_All_FRAME = 0
    config.FEATURES = []


def process_folder(folder_path):
    """
    Обрабатывает одну папку с видео.
    """
    folder_name = os.path.basename(folder_path)
    geojson_file = os.path.join(folder_path, f"{folder_name}_знаки.geojson")

    if os.path.exists(geojson_file):
        print(f"[INFO] Файл {geojson_file} уже существует, пропускаем папку.")
        return

    print(f"[INFO] Начинаем обработку папки: {folder_name}")

    reset_config()
    view_instance = View()

    config.PATH_TO_VIDEO = folder_path
    config.VIDEOS = [f for f in os.listdir(folder_path) if f.lower().endswith((".mp4", ".avi", ".mov"))]

    if not config.VIDEOS:
        print(f"[WARNING] Нет видеофайлов в папке: {folder_name}")
        return

    # Прогресс-бар по видео
    for video_file in tqdm(config.VIDEOS, desc=f"Обработка видео в {folder_name}", unit="файл"):
        cap = cv2.VideoCapture(os.path.join(folder_path, video_file))
        view_instance.cap = cap

        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        # Прогресс-бар по кадрам
        with tqdm(total=frame_count, desc=f"Кадры {video_file}", leave=False, unit="кадр") as frame_bar:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                view_instance.draw_rectangles(frame)
                config.COUNT_PROCESSED_FRAMES += 1
                config.INDEX_OF_FRAME += 1
                config.INDEX_OF_All_FRAME += 1
                frame_bar.update(1)

        cap.release()

    view_instance.write_geoJson()
    print(f"[INFO] Завершена обработка папки: {folder_name}")


def main():
    app = QApplication(sys.argv)

    root_folder = QFileDialog.getExistingDirectory(None, "Выберите корневую папку для обработки")
    if not root_folder:
        print("[ERROR] Папка не выбрана, завершение работы.")
        return

    subfolders = [os.path.join(root_folder, d) for d in os.listdir(root_folder)
                  if os.path.isdir(os.path.join(root_folder, d))]

    if not subfolders:
        print("[WARNING] Нет подпапок для обработки.")
        return

    MAX_THREADS = 4

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        future_to_folder = {executor.submit(process_folder, folder): folder for folder in subfolders}

        for future in as_completed(future_to_folder):
            folder = future_to_folder[future]
            try:
                future.result()
            except Exception as exc:
                print(f"[ERROR] Ошибка при обработке папки {folder}: {exc}")

    print("[INFO] Все папки обработаны.")
    sys.exit()


if __name__ == "__main__":
    main()