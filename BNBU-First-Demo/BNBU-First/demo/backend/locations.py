# -*- coding: utf-8 -*-
"""\u6821\u56ed\u5730\u70b9\u6570\u636e：\u4e0e\u524d\u7aef frontend/js/locations.js \u4fdd\u6301\u4e00\u81f4。

\u5750\u6807\u4e3a\u5730\u56fe\u56fe\u7247\u4e0a\u7684\u6bd4\u4f8b\u4f4d\u7f6e (x/W, y/H)，\u5730\u56fe\u56fe\u7247\u5c3a\u5bf8 5600x4000。
map.js \u4f1a\u6309\u6bd4\u4f8b\u6362\u7b97\u6210\u50cf\u7d20\u5750\u6807。
"""

# \u5730\u70b9\u5750\u6807（\u6bd4\u4f8b 0~1）
LOCATIONS = {
    # ---- \u6559\u5b66\u533a（T1-T8、T29，\u5747\u4e3a 7 \u5c42\u6559\u5b66\u697c） ----
    "T1":  {"name": "\u539a\u5fb7\u697c",   "en": "Business and Management Building", "x": 0.7182, "y": 0.5720, "type": "teaching"},
    "T2":  {"name": "\u4eba\u6587\u697c",   "en": "Humanities Building",              "x": 0.6507, "y": 0.5790, "type": "teaching"},
    "T3":  {"name": "\u683c\u7269\u697c",   "en": "Science Building",                 "x": 0.5943, "y": 0.5660, "type": "teaching"},
    "T4":  {"name": "\u6559\u5b66\u697c4",  "en": "Teaching Building 4",              "x": 0.7386, "y": 0.3650, "type": "teaching"},
    "T5":  {"name": "\u6559\u5b66\u697c5",  "en": "Teaching Building 5",              "x": 0.6996, "y": 0.3790, "type": "teaching"},
    "T6":  {"name": "\u6559\u5b66\u697c6",  "en": "Teaching Building 6",              "x": 0.6471, "y": 0.4130, "type": "teaching"},
    "T7":  {"name": "\u6559\u5b66\u697c7",  "en": "Teaching Building 7",              "x": 0.5936, "y": 0.4270, "type": "teaching"},
    "T8":  {"name": "\u535a\u7b80\u697c",   "en": "CEFC Building",                    "x": 0.5282, "y": 0.4410, "type": "teaching"},
    "T29": {"name": "\u6559\u5b66\u697c29", "en": "Teaching Building 29",             "x": 0.4793, "y": 0.4800, "type": "teaching"},
    # ---- \u516c\u5171\u529f\u80fd\u533a ----
    "LRC":    {"name": "\u5b66\u4e60\u8d44\u6e90\u4e2d\u5fc3", "en": "Learning Resource Centre",      "x": 0.7125, "y": 0.4630, "type": "public"},
    "CCC":    {"name": "\u6587\u5316\u521b\u610f\u7fa4\u843d", "en": "Cultural Creativity Clusters",  "x": 0.8800, "y": 0.4100, "type": "public"},
    "THEATRE":{"name": "\u6f14\u827a\u5385",       "en": "Performance Theatre",           "x": 0.8543, "y": 0.5310, "type": "public"},
    "ADMIN":  {"name": "\u884c\u653f\u697c",       "en": "Administration Building",       "x": 0.8764, "y": 0.5950, "type": "public"},
    "UHALL":  {"name": "\u5927\u5b66\u4f1a\u5802",     "en": "University Hall",               "x": 0.8357, "y": 0.6300, "type": "public"},
    "GYM":    {"name": "\u4f53\u80b2\u9986",       "en": "Sports Complex",                "x": 0.7186, "y": 0.6550, "type": "public"},
    "PARK":   {"name": "\u4f53\u80b2\u516c\u56ed",     "en": "Sports Park",                   "x": 0.3782, "y": 0.2580, "type": "public"},
    "IAS":    {"name": "\u9ad8\u7b49\u7814\u7a76\u9662",   "en": "Institute for Advanced Study",  "x": 0.1564, "y": 0.0940, "type": "public"},
    "HUB":    {"name": "\u5582\u5582\u9e1f\u9986",     "en": "Alumni Hub",                    "x": 0.1596, "y": 0.2280, "type": "public"},
    "ARTS":   {"name": "\u827a\u85ae",         "en": "Arts Hill",                     "x": 0.7607, "y": 0.2180, "type": "public"},
    "VILLAGE":{"name": "\u4f1a\u540c\u6751",       "en": "Huitong Village",               "x": 0.2643, "y": 0.5450, "type": "public"},
    # ---- D \u533a（\u9ad8\u7814\u9662\u9644\u8fd1\u5bbf\u820d/\u7ec4\u56e2） ----
    "D1": {"name": "D1 \u680b", "x": 0.1750, "y": 0.1420, "type": "dorm"},
    "D2": {"name": "D2 \u680b", "x": 0.2204, "y": 0.1960, "type": "dorm"},
    "D3": {"name": "D3 \u680b", "x": 0.2179, "y": 0.2850, "type": "dorm"},
    "D4": {"name": "D4 \u680b", "x": 0.1264, "y": 0.3300, "type": "dorm"},
    "D5": {"name": "D5 \u680b", "x": 0.0800, "y": 0.2620, "type": "dorm"},
    "D6": {"name": "D6 \u680b", "x": 0.1068, "y": 0.1860, "type": "dorm"},
    # ---- \u535a\u96c5\u5c0f\u9547 · \u5927\u540c\u90a8 ----
    "V15": {"name": "\u660e\u5fc3\u697c", "en": "Ming Xin House",      "x": 0.6436, "y": 0.2490, "type": "dorm"},
    "V16": {"name": "\u5c1a\u8d24\u697c", "en": "Shang Xian House",    "x": 0.7114, "y": 0.2610, "type": "dorm"},
    "V17": {"name": "\u4ec1\u7231\u697c", "en": "Ren Ai House",        "x": 0.5614, "y": 0.2790, "type": "dorm"},
    "V18": {"name": "\u62b1\u6734\u697c", "en": "Bao Pu House",        "x": 0.6250, "y": 0.3180, "type": "dorm"},
    "V19": {"name": "\u771f\u77e5\u697c", "en": "Zhen Zhi House",      "x": 0.5036, "y": 0.3260, "type": "dorm"},
    "V20": {"name": "\u7b03\u884c\u697c", "en": "Du Xing House",       "x": 0.5554, "y": 0.3640, "type": "dorm"},
    "V21": {"name": "\u535a\u6587\u697c", "en": "Bo Wen House",        "x": 0.4500, "y": 0.3750, "type": "dorm"},
    "V22": {"name": "\u96c5\u5fd7\u697c", "en": "Ya Zhi House",        "x": 0.5075, "y": 0.3970, "type": "dorm"},
    # ---- \u535a\u96c5\u5c0f\u9547 · \u4f1a\u8d24\u90a8 ----
    "V23": {"name": "\u96ea\u82b9\u697c", "en": "Xue Qin House",       "x": 0.4257, "y": 0.4290, "type": "dorm"},
    "V24": {"name": "\u9633\u660e\u697c", "en": "Yang Ming House",     "x": 0.3861, "y": 0.4970, "type": "dorm"},
    "V25": {"name": "\u4e1c\u5761\u697c", "en": "Dong Po House",       "x": 0.4993, "y": 0.5530, "type": "dorm"},
    "V26": {"name": "\u6b4c\u5fb7\u697c", "en": "Goethe House",        "x": 0.4518, "y": 0.5950, "type": "dorm"},
    "V27": {"name": "\u96e8\u679c\u697c", "en": "Hugo House",          "x": 0.3686, "y": 0.6440, "type": "dorm"},
    "V28": {"name": "\u838e\u7fc1\u697c", "en": "Shakespeare House",   "x": 0.5493, "y": 0.6620, "type": "dorm"},
    "V29": {"name": "\u5bb9\u95f3\u697c", "en": "Yung Wing House",     "x": 0.4525, "y": 0.6440, "type": "dorm"},
}

# \u6559\u5b66\u697c\u53c2\u6570：\u6bcf\u680b 7 \u5c42，\u6bcf\u5c42\u6559\u5ba4 101~106（\u5982 T8-405 \u8868\u793a\u535a\u7b80\u697c 4 \u697c 05 \u6559\u5ba4）
TEACHING_FLOORS = 7
CLASSROOMS_PER_FLOOR = 6
FLOOR_ROOMS = [f"{floor}0{r}" for floor in range(1, TEACHING_FLOORS + 1)
               for r in range(1, CLASSROOMS_PER_FLOOR + 1)]  # 101..106, 201..206, ... 701..706

# \u6559\u5b66\u697c\u7f16\u53f7\u5217\u8868
TEACHING_BUILDINGS = [k for k, v in LOCATIONS.items() if v["type"] == "teaching"]  # T1..T8, T29

# \u7269\u54c1\u7c7b\u522b
CATEGORIES = ["\u7535\u5b50\u4ea7\u54c1", "\u8bc1\u4ef6\u5361\u7c7b", "\u94a5\u5319", "\u4e66\u7c4d\u6587\u5177", "\u8863\u7269", "\u9970\u54c1", "\u6c34\u676f\u9910\u5177", "\u7bb1\u5305", "\u96e8\u4f1e", "\u8fd0\u52a8\u5668\u6750", "\u5176\u4ed6"]

# \u72b6\u6001
STATUS_PENDING = "\u5f85\u9886\u53d6"
STATUS_CLAIMED = "\u5df2\u7533\u8bf7\u9886\u53d6"
STATUS_DONE = "\u5df2\u9886\u53d6"


def location_display(building: str, room: str = "") -> str:
    """\u628a \u697c\u680b+\u623f\u95f4 \u62fc\u6210\u5c55\u793a\u4e32，\u4f8b\u5982 'T8-405 \u535a\u7b80\u697c 4\u697c405\u5ba4'。"""
    info = LOCATIONS.get(building)
    if not info:
        return building
    if room:
        return f"{building}-{room}（{info['name']}）"
    return f"{building}（{info['name']}）"
