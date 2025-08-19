from reader import read_raw
import sys
from decoder import *
from faster_decoder import *

from PIL import Image
import numpy as np
import os


if __name__ == '__main__':
    image_path = sys.argv[1]
    with open(image_path, 'rb') as file:
        jpeg, mcus = read_raw(file)
        # breakpoint()
        # image = decoder(mcus, jpeg)
        # # image = get_color(idct(zigzag(dequantaization(mcus, jpeg), jpeg),jpeg), jpeg)
        # # print(image.shape)
        # image_array = np.array(image, dtype=np.uint8)
        # out_image = Image.fromarray(image_array, mode='RGB')
        # if not os.path.exists("./output_image"):
        #     os.mkdir("./output_image")
        # out_image.save(f"./output_image/{sys.argv[1][8:-4]}.bmp")