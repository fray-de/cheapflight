from dotenv import load_dotenv
import os

load_dotenv()

AMADEUS_CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID", "")
AMADEUS_CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET", "")
AMADEUS_HOSTNAME = os.getenv("AMADEUS_HOSTNAME", "test")
BARK_SERVER = os.getenv("BARK_SERVER", "https://api.day.app")

CHINA_AIRPORTS = {
    "北京": ["PEK", "PKX"],
    "上海": ["PVG", "SHA"],
    "广州": ["CAN"],
    "深圳": ["SZX"],
    "成都": ["CTU", "TFU"],
    "重庆": ["CKG"],
    "杭州": ["HGH"],
    "西安": ["XIY"],
    "武汉": ["WUH"],
    "南京": ["NKG"],
    "昆明": ["KMG"],
    "厦门": ["XMN"],
    "长沙": ["CSX"],
    "郑州": ["CGO"],
    "青岛": ["TAO"],
    "大连": ["DLC"],
    "哈尔滨": ["HRB"],
    "沈阳": ["SHE"],
    "济南": ["TNA"],
    "福州": ["FOC"],
    "南昌": ["KHN"],
    "贵阳": ["KWE"],
    "南宁": ["NNG"],
    "海口": ["HAK"],
    "三亚": ["SYX"],
    "乌鲁木齐": ["URC"],
    "拉萨": ["LXA"],
    "兰州": ["LHW"],
    "银川": ["INC"],
    "呼和浩特": ["HET"],
    "太原": ["TYN"],
    "长春": ["CGQ"],
    "合肥": ["HFE"],
    "温州": ["WNZ"],
    "宁波": ["NGB"],
    "天津": ["TSN"],
    "石家庄": ["SJW"],
}

AIRPORT_TO_CITY = {}
for city, codes in CHINA_AIRPORTS.items():
    for code in codes:
        AIRPORT_TO_CITY[code] = city


def resolve_iata(query: str) -> str:
    """Convert Chinese city name or IATA code to primary IATA code."""
    q = query.strip().upper()
    if len(q) == 3 and q.isalpha():
        return q
    for city, codes in CHINA_AIRPORTS.items():
        if query.strip() == city or query.strip() in codes:
            return codes[0]
    return q
