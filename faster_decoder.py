import math
    
ZZ= [
    [ 0,  1,  5,  6, 14, 15, 27, 28 ],
    [ 2,  4,  7, 13, 16, 26, 29, 42 ],
    [ 3,  8, 12, 17, 25, 30, 41, 43 ],
    [ 9, 11, 18, 24, 31, 40, 44, 53 ],
    [ 10, 19, 23, 32, 39, 45, 52, 54 ],
    [ 20, 22, 33, 38, 46, 51, 55, 60 ],
    [ 21, 34, 37, 47, 50, 56, 59, 61 ],
    [ 35, 36, 48, 49, 57, 58, 62, 63 ]
]


def precompute_cos_factors():
    cos_factors = [[math.cos((2 * i + 1) * x * math.pi / 16) for x in range(8)] for i in range(8)]
    return cos_factors

def precompute_C_factors():
    c_factors = [[1 / 2 if x == 0 and y == 0 else 1 / (2**0.5) if x == 0 or y == 0 else 1 for y in range(8)] for x in range(8)]
    return c_factors

def decoder(mcus, jpeg):
    max_veritcal_sampling = jpeg.sof_info.max_vertical_sampling
    max_horizontal_sampling = jpeg.sof_info.max_horizontal_sampling
    height = jpeg.sof_info.height
    width = jpeg.sof_info.width
    w = (width - 1) // (8 * max_horizontal_sampling) + 1
    h = (height - 1) // (8 * max_veritcal_sampling) + 1
    mcu_height = 8 * max_veritcal_sampling
    mcu_width = 8 * max_horizontal_sampling
    image_width = w * mcu_width
    image_height = h * mcu_height
    image = [[[0, 0, 0] for _ in range(image_width)] for _ in range(image_height)]

    cos_factors = precompute_cos_factors()
    c_factors = precompute_C_factors()

    for u in range(h):
        for v in range(w):
            mcu = mcus[u * w + v]
            for idx, (hor, ver, table_id) in enumerate(jpeg.sof_info.color_info):
                for hh in range(ver):
                    for ww in range(hor):
                        # Quantization
                        for i in range(8):
                            for j in range(8):
                                mcu[idx][hh][ww][i][j] *= jpeg.dqtables[table_id][i * 8 + j]

                        # Zigzag 
                        tmp = [[mcu[idx][hh][ww][ZZ[i][j] // 8][ZZ[i][j] % 8] for j in range(8)] for i in range(8)]
                        mcu[idx][hh][ww] = tmp

                        # IDCT
                        tmp = [[0.0 for _ in range(8)] for _ in range(8)]
                        for i in range(8):
                            for j in range(8):
                                tmp[i][j] = sum(
                                    c_factors[x][y] * mcu[idx][hh][ww][x][y] * cos_factors[i][x] * cos_factors[j][y]
                                    for x in range(8) for y in range(8)
                                ) / 4
                        mcu[idx][hh][ww] = tmp

            # MCU to Image
            ret = [[None for _ in range(mcu_width)] for _ in range(mcu_height)]
            for i in range(mcu_height):
                for j in range(mcu_width):
                    channels = [0.0, 0.0, 0.0]
                    for idx, (hor, ver, table_id) in enumerate(jpeg.sof_info.color_info):
                        p = i * ver / max_veritcal_sampling
                        q = j * hor / max_horizontal_sampling
                        channels[idx] = mcu[idx][int(p // 8)][int(q // 8)][int(p % 8)][int(q % 8)]
                    R = (channels[0] + 1.402 * channels[2] + 128.0)
                    G = (channels[0] - 0.34414 * channels[1] - 0.71414 * channels[2] + 128.0)
                    B = (channels[0] + 1.772 * channels[1] + 128.0)
                    channels = [max(0, min(255, round(val))) for val in (R, G, B)]
                    ret[i][j] = channels

            for y in range(mcu_height):
                for x in range(mcu_width):
                    image[u * mcu_height + y][v * mcu_width + x] = ret[y][x]

    return image




