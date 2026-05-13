import tensorflow as tf
import keras
from keras.layers import InputLayer

# Патчим from_config у InputLayer
original_from_config = InputLayer.from_config.__func__

@classmethod
def patched_from_config(cls, config):
    if 'batch_shape' in config:
        config['batch_input_shape'] = config.pop('batch_shape')
    return original_from_config(cls, config)

InputLayer.from_config = patched_from_config

# Пробуем загрузить
from keras.models import load_model
m = load_model('small_models/SignClassificator.keras', compile=False)
print("OK, output shape:", m.output_shape)

# Пересохраняем в новом формате
m.save('small_models/SignClassificator_v2.keras')
print("Пересохранено как SignClassificator_v2.keras")