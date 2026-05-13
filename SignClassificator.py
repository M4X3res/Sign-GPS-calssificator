import os
import csv
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
#from tensorflow.keras import Sequential, layers, Input
from tensorflow.keras.models import load_model
import joblib
import warnings

class SignClassificator:

    def __init__(self, row_csv_file, folder, learning_data, target_column):
        self.row_csv_file = row_csv_file
        self.folder = folder
        self.learning_data = learning_data
        self.target_column = target_column
        self.file_names = self._load_file_names()
        self.model_file = "small_models/SignClassificator.keras"
        self.scaler_file = "small_models/SignClassificator_scaler.pkl"
        self.le_file = "small_models/SignClassificator_le.pkl"

        self.model = None
        self.scaler = None
        self.label_encoder = None

        if os.path.exists(self.model_file):
            print("Loading existing model...")
            self.model = load_model(self.model_file)
            if os.path.exists(self.scaler_file):
                self.scaler = joblib.load(self.scaler_file)
            if os.path.exists(self.le_file):
                self.label_encoder = joblib.load(self.le_file)
            print("Model, scaler, and label encoder loaded.")


    def _load_file_names(self):
        return [os.path.splitext(f)[0] for f in os.listdir(self.folder)]

    def load_learning_data(self, col1_index, col2_index):
        with open(self.row_csv_file, newline="", encoding="utf-8") as f_in:
            reader = csv.reader(f_in)
            header = next(reader, None)
            rows = list(reader)
        with open(self.learning_data, "w", newline="", encoding="utf-8") as f_out:
            writer = csv.writer(f_out)
            if header:
                writer.writerow(header)
            for name in self.file_names:
                for row in rows:
                    if len(row) <= max(col1_index, col2_index):
                        continue
                    val1, val2 = str(row[col1_index]).strip(), str(row[col2_index]).strip()
                    target = f"{val1}_{val2}"
                    print(target)
                    if target in name:
                        writer.writerow(row)
                        break

    def train_model(self, test_size=0.2, epochs=50, batch_size=16):
        df = pd.read_csv(self.learning_data)

        if self.target_column not in df.columns:
            raise ValueError('Target column not found')

        print("Columns in dataset:", df.columns.tolist())


        x = df.drop(columns=[self.target_column]).astype(float)
        y = df[self.target_column]


        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)

        x_train, x_test, y_train, y_test = train_test_split(
            x, y_encoded, test_size=test_size, random_state=42
        )

        self.scaler = StandardScaler()
        x_train = self.scaler.fit_transform(x_train)
        x_test = self.scaler.transform(x_test)

        num_features = x_train.shape[1]
        num_classes = len(self.label_encoder.classes_)

        self.model = Sequential([
            Input(shape=(num_features,)),
            layers.Dense(64, activation='relu'),
            layers.Dense(32, activation='relu'),
            layers.Dense(num_classes, activation='softmax')
        ])

        self.model.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )

        self.model.fit(
            x_train, y_train,
            validation_split=0.2,
            epochs=epochs,
            batch_size=batch_size,
            verbose=1
        )

        loss, acc = self.model.evaluate(x_test, y_test)
        print(f"Test accuracy: {acc:.2%}")

        self.model.save(self.model_file)
        joblib.dump(self.scaler, self.scaler_file)
        joblib.dump(self.label_encoder, self.le_file)
        print("Model, scaler, and label encoder saved.")

    def predict(self, features):
        if self.model is None or self.scaler is None:
            raise RuntimeError("Model not trained. Call train_model() first or ensure model file exists.")

        features_scaled = self.scaler.transform([features])
        probabilities = self.model.predict(features_scaled, verbose=0)
        predicted_class = probabilities.argmax(axis=1)[0]
        warnings.filterwarnings("ignore", message="X does not have valid feature names")
        if self.label_encoder is not None:
            predicted_class = self.label_encoder.inverse_transform([predicted_class])[0]

        return predicted_class, probabilities[0]


if __name__ == "__main__":
    classifier = SignClassificator(
        "data.csv",
        r'E:\Ur2\crossroads',
        "learning_data.csv",
        "number"
    )


    #classifier.load_learning_data(col1_index=7, col2_index=8)
    if classifier.model is None:
        classifier.train_model(test_size=0.2, epochs=50, batch_size=16)


    num_features = classifier.model.input_shape[1]
    with open("data.csv", newline="", encoding="utf-8") as f_in:
        reader = csv.reader(f_in)
        header = next(reader, None)
        rows = list(reader)
    for row in rows:
        row.pop(0)

        example_features = [float(x) for x in row]

        pred_class, probs = classifier.predict(example_features)
        print(f"Predicted class: {pred_class}. Propabilities: {probs}")

    # df = pd.read_csv("learning_data.csv")
    # x = df.drop(columns=["number"]).astype(float)
    # y = df["number"]
    #
    # # Загружаем label encoder и scaler
    # scaler = joblib.load("small_models/SignClassificator_scaler.pkl")
    # label_encoder = joblib.load("small_models/SignClassificator_le.pkl")
    #
    # # Преобразуем данные
    # y_encoded = label_encoder.transform(y)
    # x_scaled = scaler.transform(x)
    #
    # # Делим на train/test (как было при обучении)
    # x_train, x_test, y_train, y_test = train_test_split(
    #     x_scaled, y_encoded, test_size=0.2, random_state=42
    # )
    #
    # # Загружаем модель
    # from tensorflow.keras.models import load_model
    #
    # model = load_model("small_models/SignClassificator.keras")
    #
    # # Считаем точность
    # loss, acc = model.evaluate(x_test, y_test, verbose=0)
    # print(f"Test accuracy: {acc:.2%}")
