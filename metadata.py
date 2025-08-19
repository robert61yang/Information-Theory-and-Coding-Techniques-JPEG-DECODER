class JPEGMetaData:
    def __init__(self):
        self.sof_info = None
        self.dhtables = []
        self.dqtables = {}
        self.color_map = None
    def sort_dhtables(self):
        ac_tables = {}
        dc_tables = {}
        for full_map in self.dhtables:
            for (isac, id, tree_map) in full_map:
                if isac:
                    ac_tables[id] = tree_map
                else:
                    dc_tables[id] = tree_map
        self.ac_tables = ac_tables
        self.dc_tables = dc_tables  
    
class SOFInfo:
    def __init__(self, precision, height, width, color_num, color_info):
        self.precision = precision
        self.height = height
        self.width = width
        self.color_num = color_num
        self.color_info = color_info
    def max_sampling(self):
        max_ver = 0
        max_hor = 0
        for (hor, ver, table_id) in self.color_info:
            max_ver = ver if ver > max_ver else max_ver
            max_hor = hor if hor > max_hor else max_hor
        self.max_vertical_sampling = max_ver
        self.max_horizontal_sampling = max_hor