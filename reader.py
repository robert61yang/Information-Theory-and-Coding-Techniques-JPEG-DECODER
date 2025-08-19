from metadata import *
import os

MARKER_PREFIX = b'\xFF'
SOI_MARKER = b'\xD8'     
EOI_MARKER = b'\xD9'      

APP0_MARKER = b'\xE0'      

DQT_MARKER = b'\xDB'       
DHT_MARKER = b'\xC4'       

SOF0_MARKER = b'\xC0'      
SOS_MARKER = b'\xDA'       

def read_appo(reader):
    c = reader.read(2)
    length = c[0] * 256 + c[1]
    print(f"section length{length}")
    length -= 2
    c = reader.read(length)

def read_sofo(reader):
    c = reader.read(2)
    length = c[0] * 256 + c[1]
    print(f"section length{length}")
    length -= 2
    precision = reader.read(1)[0]
    length -= 1
    c = reader.read(2)
    length -= 2
    height = c[0] * 256 + c[1]
    c = reader.read(2)
    length -= 2
    width = c[0] * 256 + c[1]
    color_num = reader.read(1)[0]
    length -= 1
    color_info = []
    for i in range(color_num):
        id = reader.read(1)[0]
        c = reader.read(1)[0]
        hor = c >> 4
        ver = c & 0x0F
        table_id = reader.read(1)[0]
        length -= 3
        color_info.append((id, hor, ver, table_id))
    color_info.sort(key=lambda x: x[0])
    index_map = {id: (hor, ver, table_id) for (id, hor, ver, table_id) in color_info}
    # breakpoint()
    for key in index_map.keys():
        color_info[key - 1] = index_map[key]
    ret = SOFInfo(precision, height, width, color_num, color_info)
    # breakpoint()
    ret.max_sampling()
    if length != 0:
        print("wrong!")
    return ret

def read_dqt(reader):
    c = reader.read(2)
    length = c[0] * 256 + c[1]
    print(f"section length{length}")
    length -= 2
    tables = {}
    while length > 0:
        c = reader.read(1)[0]
        precision = c >> 4
        id = c & 0x0F
        length -= 1
        table = []
        if precision == 0: # 1byte
            for i in range(64):
                table.append(float(reader.read(1)[0]))
            length -= 64
        elif precision == 1:
            for i in range(64):
                c = reader.read(2)
                table.append(float(c[0] * 256 + c[1]))
            length -= 128
        tables[id] = table
    return tables

def read_dht(reader):
    c = reader.read(2)
    length = c[0] * 256 + c[1]
    print(f"section length{length}")
    length -= 2
    full_map = []
    while length > 0:
        c = reader.read(1)[0]
        isac = c >> 4
        id = c & 0x0F
        length -= 1
        nodes_of_height = reader.read(16)
        length -= 16
        code = 0
        tree_map = {}
        for i in range(16):
            for _ in range(nodes_of_height[i]):
                c = reader.read(1)[0]
                length -= 1
                tree_map[(i+1, code)] = c
                code += 1
            code *= 2
        full_map.append((isac, id, tree_map))
    return full_map

def read_sos(reader):
    c = reader.read(2)
    length = c[0] * 256 + c[1]
    print(f"section length{length}")
    color_num = reader.read(1)[0]
    color_map = {}
    for i in range(color_num):
        color_id = reader.read(1)[0]
        hf_id = reader.read(1)[0]
        dc_id = hf_id >> 4
        ac_id = hf_id & 0x0F
        color_map[color_id] = (dc_id, ac_id)
    c = reader.read(3)
    # breakpoint()
    return color_map

class DataStream:
    def __init__(self, reader):
        self.reader = reader
        self.buffer = None # 1 byte data that havent consider yet
        self.count = 0 # already consider x bits
        self.last_dc = [0.0, 0.0, 0.0] #if dc code == 0, use this value
    def get_bit(self):
        if self.count == 0:
            self.buffer = self.reader.read(1)[0]
            if self.buffer == 0xFF:
                c = self.reader.read(1)[0]
                assert c == 0 , "0xFF只能接00"
        ret = 1 if(self.buffer & (1 << (7 - self.count))) > 0 else 0
        self.count = 0 if self.count == 7 else (self.count + 1)
        return ret

    def Huffman(self, tree_map):
        code = 0
        length = 1
        while(1):
            code = code << 1
            code += self.get_bit()
            if (length, code) in tree_map:
                return tree_map[(length, code)]
            length += 1
            if length > 16:
                print("Error:有超過16bits的huffman code!")
                
    def read_value(self, data_len):
        # 1's complement
        ret = 1
        sign_bit = self.get_bit()
        for _ in range(1, data_len):
            bit = self.get_bit()
            ret = ret << 1
            ret += 1 if sign_bit == bit else 0
        ret = ret if sign_bit == 1 else (-1 * ret)
        return float(ret)
        
    def read_dc(self, tree_map, id):
        #dc是差值，若data_len == 0 代表跟上一個block同值
        data_len = self.Huffman(tree_map)
        if data_len == 0:
            return self.last_dc[id]
        self.last_dc[id] += self.read_value(data_len)
        return self.last_dc[id]
        
    def read_ac(self, tree_map):
        data_len = self.Huffman(tree_map)
        return data_len

def read_mcu(stream, jpeg):
    color_map = jpeg.color_map
    mcu = []
    for idx ,(hor, ver, table_id) in enumerate(jpeg.sof_info.color_info): #iter 3 color
        # breakpoint()
        dc_table = jpeg.dc_tables[color_map[idx+1][0]]
        ac_table = jpeg.ac_tables[color_map[idx+1][1]]
        blocks = [[[[0.0 for _ in range(8)] for _ in range(8)] for _ in range(hor)] for _ in range(ver)]
        # breakpoint()
        for i in range(ver):
            for j in range(hor):
                blocks[i][j][0][0] = stream.read_dc(dc_table, idx)
                count = 1
                while count < 64:
                    ac_value = stream.read_ac(ac_table)
                    if ac_value == 0xF0:
                        for k in range(16):
                            blocks[i][j][count // 8][count % 8] = 0.0
                            count += 1
                    elif ac_value == 0x00:
                        while count < 64:
                            blocks[i][j][count // 8][count % 8] = 0.0
                            count += 1   
                    else:
                        zeros = ac_value >> 4
                        val = stream.read_value(ac_value & 0x0F)
                        for _ in range(zeros):
                            blocks[i][j][count // 8][count % 8] = 0.0
                            count += 1
                        blocks[i][j][count // 8][count % 8] = val
                        count += 1
        mcu.append(blocks)
    return mcu              

def read_data(reader, jpeg):
    stream = DataStream(reader)
    max_veritval_sampling = jpeg.sof_info.max_vertical_sampling
    max_horizontal_sampling = jpeg.sof_info.max_horizontal_sampling
    height = jpeg.sof_info.height
    width = jpeg.sof_info.width
    w = (width - 1) // (8 * max_horizontal_sampling) + 1
    h = (height - 1) // (8 * max_veritval_sampling) + 1
    # print(f"w: {w} MCU, h: {h} MCU")
    mcus = []
    for i in range(h):
        for j in range(w):
            mcus.append(read_mcu(stream, jpeg))
    breakpoint()
    return mcus

def read_raw(reader):
    #distinguish which part is it
    jpeg_metadata = JPEGMetaData()
    while(1):
        c = reader.read(1)
        # breakpoint()
        if c != MARKER_PREFIX:
            continue
        c = reader.read(1)
        
        if c == SOI_MARKER:
            print("========== SOI: IMAGE START ==========")
        elif c == EOI_MARKER:
            print("=========== EOI: IMAGE END ===========")
            break
        elif c == APP0_MARKER:
            print("================ APP0 ================")
            read_appo(reader)
        elif c == DQT_MARKER:
            print("================ DQT ================")
            jpeg_metadata.dqtables.update(read_dqt(reader))
        elif c == DHT_MARKER:
            print("================ DHT ================")
            jpeg_metadata.dhtables.append(read_dht(reader))
        elif c == SOF0_MARKER:
            print("================ SOF ================")
            jpeg_metadata.sof_info = read_sofo(reader)
        elif c == SOS_MARKER:
            print("================ SOS ================")
            jpeg_metadata.color_map = read_sos(reader)
            
            jpeg_metadata.sort_dhtables()
            mcus = read_data(reader, jpeg_metadata)
    return jpeg_metadata, mcus 