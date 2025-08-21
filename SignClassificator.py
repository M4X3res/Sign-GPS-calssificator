
import os
import csv
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers


class SignClassificator:

    def __init__(self, row_csv_file, folder, learning_data, target_column):
        self.row_csf_file = row_csv_file
        self.folder = folder
        self.learning_data = learning_data
        self.file_names = self._load_file_names()
        self.target_column = target_column
        self.model = None
        self.scaler = None

    def _load_file_names(self):
        return (os.path.splitext(f)[0] for f in os.listdir(self.folder))

    def load_learning_data(self, col1_index, col2_index):
        with open(self.row_csf_file, newline="", encoding="utf-8") as f_in:
            reader = csv.reader(f_in)
            header = next(reader, None)
            rows = list(reader)
        with open(self.learning_data, "w", newline="", encoding="utf-8") as f_out:
            writer = csv.writer(f_out)
            if header:
                writer.writerow(header)
            for name in self.file_names:
                for row in rows:
                    val1, val2 = str(row[col1_index]).strip(), str(row[col2_index]).strip()
                    target = f"{val1}_{val2}"
                    if target in name:
                        writer.writerow(row)
                        break

    def train_model(self, test_size, epochs, batch_size):
        df = pd.read_csv(self.learning_data)

        if self.target_column not in df.columns:
            raise ValueError('target column not found')

        x = df.drop([self.target_column])
        y = df[self.target_column]


        x_train, y_train, x_test, y_test = train_test_split(
            x,
            y,
            test_size,
            42
        )

        self.scaler = StandardScaler()
        x_train = self.scaler.fit_transform(x_train)
        x_test = self.scaler.transform(x_test)

        num_features = x_train.shape[1]
        num_classes = len(y.unique())

        self.model = keras.Sequintial([
            layers.Dense(64,'relu', (num_features,)),
            layers.Dense(32, 'relu'),
            layers.Dense(num_classes, 'softmax')
        ])

        self.model.compile(
            'adam',
            'sparse_categorical_crossentropy',
            ['accuracy']
        )

        self.model.fit(
            x_train, y_train,
            0.2,
            epochs,
            batch_size,
            1
        )

        los, acc = self.model.evaluate(x_test,y_test)
        print(f"accuracy: {acc:.2%}" )

        self.model.save("SignClassificator.keras")
        print("Model saved as SignClassificator.keras")

    def predict(self, features):
        if self.model is None or self.scaler is None:
            raise RuntimeError("Model not trained. Call train_model()")
        features_scaled = self.scaler.transform([features])
        propabilities = self.model.predict(features_scaled, 0)
        predict_class = propabilities.argmax(1)[0]
        return predict_class, propabilities[0]


if __name__ == "__main__":
    clasifier = SignClassificator(
        "data.csv",
        r'E:\Ur2\crossroads',
        "learning_data.csv",
        "number"
    )
    #clasifier.load_learning_data(col1_index=7,col2_index=8)
    clasifier.train_model( 0.2, 50, 16)

    example_features = []
    pred_class, probs = clasifier.predict(example_features)
    print(f"Predicted class: {pred_class}. Propability: {probs}")
# import os
# import csv
# import pandas as pd
# from sklearn.model_selection import train_test_split
# from sklearn.preprocessing import StandardScaler
# import tensorflow as tf
# from tensorflow import keras
# from tensorflow.keras import layers
#
#
# class SignClassificator:
#
#     def __init__(self, row_csv_file, folder, learning_data, target_column):
#         self.row_csf_file = row_csv_file
#         self.folder = folder
#         self.learning_data = learning_data
#         self.file_names = self._load_file_names()
#         self.target_column = target_column
#         self.model = None
#         self.scaler = None
#
#     def _load_file_names(self):
#         return (os.path.splitext(f)[0] for f in os.listdir(self.folder))
#
#     def load_learning_data(self, col1_index, col2_index):
#         with open(self.row_csf_file, newline="", encoding="utf-8") as f_in:
#             reader = csv.reader(f_in)
#             header = next(reader, None)
#             rows = list(reader)
#         with open(self.learning_data, "w", newline="", encoding="utf-8") as f_out:
#             writer = csv.writer(f_out)
#             if header:
#                 writer.writerow(header)
#             for name in self.file_names:
#                 for row in rows:
#                     val1, val2 = str(row[col1_index]).strip(), str(row[col2_index]).strip()
#                     target = f"{val1}_{val2}"
#                     if target in name:
#                         writer.writerow(row)
#                         break
#
#     def train_model(self, test_size, epochs, batch_size):
#         df = pd.read_csv(self.learning_data)
#
#         if self.target_column not in df.columns:
#             raise ValueError('target column not found')
#
#         x = df.drop([self.target_column])
#         y = df[self.target_column]
#
#
#         x_train, y_train, x_test, y_test = train_test_split(
#             x,
#             y,
#             test_size,
#             42
#         )
#
#         self.scaler = StandardScaler()
#         x_train = self.scaler.fit_transform(x_train)
#         x_test = self.scaler.transform(x_test)
#
#         num_features = x_train.shape[1]
#         num_classes = len(y.unique())
#
#         self.model = keras.Sequintial([
#             layers.Dense(64,'relu', (num_features,)),
#             layers.Dense(32, 'relu'),
#             layers.Dense(num_classes, 'softmax')
#         ])
#
#         self.model.compile(
#             'adam',
#             'sparse_categorical_crossentropy',
#             ['accuracy']
#         )
#
#         self.model.fit(
#             x_train, y_train,
#             0.2,
#             epochs,
#             batch_size,
#             1
#         )
#
#         los, acc = self.model.evaluate(x_test,y_test)
#         print(f"accuracy: {acc:.2%}" )
#
#         self.model.save("SignClassificator.keras")
#         print("Model saved as SignClassificator.keras")
#
#     def predict(self, features):
#         if self.model is None or self.scaler is None:
#             raise RuntimeError("Model not trained. Call train_model()")
#         features_scaled = self.scaler.transform([features])
#         propabilities = self.model.predict(features_scaled, 0)
#         predict_class = propabilities.argmax(1)[0]
#         return predict_class, propabilities[0]
#
#
# if __name__ == "__main__":
#     clasifier = SignClassificator(
#         "data.csv",
#         r'E:\Ur2\crossroads',
#         "learning_data.csv",
#         "number"
#     )
#     #clasifier.load_learning_data(col1_index=7,col2_index=8)
#     clasifier.train_model( 0.2, 50, 16)
#
#     example_features = []
#     pred_class, probs = clasifier.predict(example_features)
#     print(f"Predicted class: {pred_class}. Propability: {probs}")

