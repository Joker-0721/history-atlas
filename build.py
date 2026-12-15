#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 历史地球仪 构建脚本：省级边界 → 各朝代疆域；注入数据与吉祥物 → 生成单文件网页
import json, base64, os

SRC = 'index.src.html'
OUT = '历史地球仪.html'

def load(fp):
    with open(fp, encoding='utf-8') as f:
        return json.load(f)

def gt(feats):
    from shapely.geometry import shape
    return [shape(f['geometry']) for f in feats]

def rings_of(g, tol=0.03):
    g = g.buffer(0)
    g = g.simplify(tol, preserve_topology=True)
    if g.is_empty:
        return []
    if g.geom_type == 'Polygon':
        polys = [g]
    elif g.geom_type == 'MultiPolygon':
        polys = list(g.geoms)
    else:
        return []
    res = []
    for p in polys:
        ext = [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords]
        if len(ext) >= 4:
            res.append(ext)
    return res

def chaikin(pts, it=2):
    for _ in range(it):
        n = []
        for i in range(len(pts)):
            a = pts[i]; b = pts[(i + 1) % len(pts)]
            n.append([(3*a[0]+b[0])/4, (3*a[1]+b[1])/4])
            n.append([(a[0]+3*b[0])/4, (a[1]+3*b[1])/4])
        pts = n
    return [[round(x, 2), round(y, 2)] for x, y in pts]

# ---------- 陆地 ----------
land = load('assets/ne_110m_land.geojson')
LAND = []
def extract_rings(g, out):
    t = g.get('type')
    if t == 'Polygon':
        for ring in g['coordinates']:
            out.append(ring)
    elif t == 'MultiPolygon':
        for poly in g['coordinates']:
            for ring in poly:
                out.append(ring)
    elif t == 'GeometryCollection':
        for gg in g.get('geometries', []):
            extract_rings(gg, out)
for f in land['features']:
    rings = []
    extract_rings(f['geometry'], rings)
    for ring in rings:
        pts = [[round(p[0], 2), round(p[1], 2)] for p in ring if len(p) >= 2]
        if len(pts) >= 4:
            LAND.append(pts)

# ---------- 中国省级边界（50m） ----------
from shapely.geometry import shape, box
from shapely.ops import unary_union
adm1 = load('assets/ne_50m_admin_1_states_provinces.geojson')
PROV = {}
for f in adm1['features']:
    p = f['properties']
    if p.get('admin') == 'China':
        PROV[p['name']] = shape(f['geometry'])
ALL = sorted(PROV.keys())

# ---------- 国家边界（110m） ----------
adm0 = load('assets/ne_110m_admin_0_countries.geojson')
C0 = {}
WORLD_NAMES = ['Egypt','Iraq','Syria','Iran','Greece','Italy','Turkey','Saudi Arabia',
               'Mexico','Peru','Pakistan','United Kingdom','Russia','United States of America',
               'Australia','France','Spain','Portugal','Netherlands','Japan','India',
               'Mali','Mauritania','Senegal','Niger','Burkina Faso','Nigeria','Benin',
               'Ecuador','Bolivia','Chile','Sweden','Norway','Denmark','Poland',
               'Ethiopia','Brazil','Argentina',
               'Ukraine','Belarus','Kazakhstan','Uzbekistan','Turkmenistan','Kyrgyzstan','Tajikistan',
               'Georgia','Armenia','Azerbaijan','Moldova','Lithuania','Latvia','Estonia','Finland',
               'Tunisia','Algeria','Morocco','Libya','Bulgaria','Albania','Serbia','Israel','Lebanon',
               'Germany','India','Austria','Romania','Hungary','Croatia','Bosnia and Herz.',
               'Czechia','Switzerland','Slovenia','Iceland',
               'Sudan','Afghanistan','Bangladesh','Sri Lanka','Indonesia','Malaysia',
               'Cambodia','Thailand','Laos']
for f in adm0['features']:
    p = f['properties']
    if p.get('ADMIN') in ('China', 'Taiwan', 'Mongolia') + tuple(WORLD_NAMES):
        C0[p['ADMIN']] = shape(f['geometry'])
MONG = C0['Mongolia']
TW = C0['Taiwan']

# ---------- 疆域分组 ----------
def u(names):
    return unary_union([PROV[n] for n in names if n in PROV])

HAN = ['Shaanxi','Shanxi','Henan','Hubei','Hunan','Shandong','Hebei','Beijing','Tianjin',
       'Jiangsu','Anhui','Zhejiang','Jiangxi','Sichuan','Chongqing','Gansu','Ningxia',
       'Guangdong','Guangxi','Liaoning','Fujian','Yunnan','Guizhou']
QIN = [n for n in HAN if n not in ('Liaoning','Fujian','Yunnan','Guizhou')]
SOUTH = ['Jiangsu','Anhui','Zhejiang','Jiangxi','Hubei','Hunan','Fujian','Guangdong',
         'Guangxi','Sichuan','Chongqing','Yunnan','Guizhou','Hainan','Shanghai']
NORTH = ['Shaanxi','Shanxi','Henan','Hebei','Beijing','Tianjin','Shandong','Gansu',
         'Ningxia','Liaoning','Inner Mongol']
WEI3 = ['Shaanxi','Shanxi','Henan','Hebei','Beijing','Tianjin','Shandong','Gansu','Ningxia','Liaoning']
SHU = ['Sichuan','Chongqing','Yunnan','Guizhou']
WU3 = ['Jiangsu','Anhui','Zhejiang','Jiangxi','Hubei','Hunan','Fujian','Guangdong','Guangxi','Shanghai']
BEISONG = [n for n in ALL if n not in ('Beijing','Tianjin','Liaoning','Jilin','Heilongjiang',
             'Inner Mongol','Xinjiang','Xizang','Qinghai','Yunnan','Guizhou','Hainan')]
TANG = [n for n in ALL if n not in ('Xizang','Inner Mongol','Jilin','Heilongjiang')]
MING = [n for n in ALL if n not in ('Xinjiang','Xizang','Inner Mongol','Jilin','Heilongjiang')]
YUAN = ALL + ['MONGOLIA']
QING = ALL + ['MONGOLIA', 'TAIWAN']
PRC = ALL + ['TAIWAN']
LIAO = ['Inner Mongol','Liaoning','Jilin','Heilongjiang','Beijing','Tianjin','Hebei']
JIN = ['Henan','Shandong','Shanxi','Shaanxi','Hebei','Beijing','Tianjin','Liaoning','Jilin','Inner Mongol']
WUDAI = ['Henan','Shandong','Shanxi','Shaanxi','Hebei','Beijing','Tianjin']

def region_of(spec):
    if isinstance(spec, str) and spec.startswith('hand:'):
        return [chaikin(HAND[spec[5:]])]
    names, clipbox = spec
    gs = []
    for n in names:
        if n == 'MONGOLIA': gs.append(MONG)
        elif n == 'TAIWAN': gs.append(TW)
        elif n in PROV: gs.append(PROV[n])
        elif n in C0: gs.append(C0[n])
    g = unary_union(gs)
    if clipbox:
        g = g.intersection(box(*clipbox))
    return rings_of(g)

HAND = {
 'xia': [[109,36],[111,36.6],[113.2,35.9],[114.6,34.6],[114,33.1],[112.4,32.9],[110.2,33.6],[108.6,34.9],[109,36]],
 'shang': [[108,38.6],[114.2,38.9],[118.2,36.6],[119.6,34.1],[118.6,31.6],[114.2,30.6],[110.2,31.6],[108.2,33.6],[107.6,36.6],[108,38.6]],
 'zhou': [[107,39.6],[113.2,39.6],[117.6,36.9],[118.2,34.1],[114.6,31.9],[109.2,31.6],[107.2,33.6],[106.6,36.6],[107,39.6]],
}

# id, 名称, 颜色, 起, 止, 疆域规格, （无首都字段，首都用静态列表）
ACTOR_DEFS = [
 ('xia','夏','#d8a13a',-2070,-1600,'hand:xia'),
 ('shang','商','#c96f4a',-1600,-1046,'hand:shang'),
 ('zhou','西周','#e0b35c',-1046,-771,'hand:zhou'),
 ('qi','齐','#4f9d69',-770,-222,(['Shandong'],None)),
 ('chu','楚','#8a6bb8',-770,-223,(['Hubei','Hunan'],None)),
 ('qin','秦','#b3544e',-770,-222,(['Shaanxi'],None)),
 ('jin','晋','#5b8def',-770,-403,(['Shanxi'],None)),
 ('yan','燕','#3f9c9c',-770,-222,(['Hebei','Liaoning','Beijing','Tianjin'],(113.5,37.8,122,43))),
 ('wuyue','吴越','#5aa37f',-770,-473,(['Jiangsu','Zhejiang','Shanghai'],None)),
 ('zheng','郑','#c98a4a',-770,-375,(['Henan'],(112.5,33.8,115,35.6))),
 ('han','韩','#7a8fa6',-403,-230,(['Henan'],(110.5,33.6,114.2,35.8))),
 ('zhao','赵','#9a5c8f',-403,-228,(['Shanxi','Hebei'],(110.5,35.8,117.5,41.2))),
 ('wei','魏','#6b7f9e',-403,-225,(['Henan','Shanxi'],(110.5,33.8,117,36.5))),
 ('qin2','秦朝','#b3544e',-221,-206,(QIN,None)),
 ('hand','汉','#b4653f',-206,220,(HAN,None)),
 ('wei3','曹魏','#4f7fb8',220,265,(WEI3,None)),
 ('shu','蜀汉','#5f9e6b',221,263,(SHU,None)),
 ('wu3','东吴','#a06a4f',222,280,(WU3,None)),
 ('xijin','西晋','#b08a5a',265,316,(HAN,None)),
 ('dongjin','东晋','#9a7a52',317,420,(SOUTH,None)),
 ('shiliuguo','十六国','#8a5d52',304,439,(NORTH,None)),
 ('beichao','北朝','#6a7f9e',386,581,(NORTH,None)),
 ('nanchao','南朝','#7d5a4a',420,589,(SOUTH,None)),
 ('sui','隋','#4f9d8a',581,618,(HAN,None)),
 ('tang','唐','#c9883a',618,907,(TANG,None)),
 ('wudai','五代','#9e8a5a',907,960,(WUDAI,None)),
 ('shiguo','十国','#7a9e6b',907,979,(SOUTH,None)),
 ('beisong','北宋','#5f9e9e',960,1127,(BEISONG,None)),
 ('nansong','南宋','#5f8a9e',1127,1279,(SOUTH,None)),
 ('liao','辽','#8a6b4f',916,1125,(LIAO,None)),
 ('jin2','金','#6f7f9e',1115,1234,(JIN,None)),
 ('xixia','西夏','#9e8a6b',1038,1227,(['Ningxia','Gansu'],None)),
 ('yuan','元','#4f9e7a',1271,1368,(YUAN,None)),
 ('ming','明','#b04a3f',1368,1644,(MING,None)),
 ('qing','清','#b09a4f',1636,1912,(QING,None)),
 ('minguo','民国','#4f7f9e',1912,1949,(QING,None)),
 ('prc','共和国','#c8443e',1949,2026,(PRC,None)),
]

# ---------- 世界同期文明（M3 第一步：古文明疆域示意，用现代国家轮廓） ----------
WORLD_ACTOR_DEFS = [
 ('ptolemaic','托勒密埃及','#c9a84a',-305,-30,(['Egypt'],None)),
 ('carthage','迦太基','#8a7a5a',-814,-146,(['Tunisia'],None)),
 ('fatimid','法蒂玛王朝','#4f9d8a',969,1170,(['Egypt'],None)),
 ('ayyubid','阿尤布王朝','#4f9d8a',1171,1249,(['Egypt'],None)),
 ('mamluk','马穆鲁克苏丹国','#4f9d8a',1250,1516,(['Egypt'],None)),
 ('meso','美索不达米亚','#b08a5a',-2100,-539,(['Iraq','Syria'],None)),
 ('indus','印度河文明','#7a9e6b',-2100,-1300,(['Pakistan'],None)),
 ('greece','古希腊','#5b8def',-800,-360,(['Greece'],None)),
 ('macedon','马其顿王国','#7a5bd6',-359,-337,(['Greece'],None)),
 ('alexemp','亚历山大帝国','#6b4fc9',-336,-323,(['Greece','Turkey','Syria','Iraq','Iran','Egypt'],None)),
 ('hellenistic','希腊化诸王国','#5b8def',-322,-146,(['Greece','Turkey','Syria','Iraq','Iran'],None)),
 ('persia','波斯帝国','#9a5c8f',-550,-330,(['Iran'],None)),
 ('sassanid','萨珊波斯','#9a5c8f',224,650,(['Iran'],None)),
 ('safavid','萨法维波斯','#8a4c7f',1501,1736,(['Iran'],None)),
 ('iran','伊朗','#9a5c8f',1925,2026,(['Iran'],None)),
 ('rome_king','罗马王政','#b3544e',-753,-510,(['Italy'],(11.8,41.2,13.2,42.9))),
 ('rome_rep','罗马共和国','#b3544e',-509,-265,(['Italy'],None)),
 ('rome_rep2','罗马共和国','#b3544e',-264,-28,(['Italy','Spain','Portugal','France'],None)),
 ('rome_emp','罗马帝国','#b3544e',-27,394,(['Italy','Spain','Portugal','France','Tunisia','Algeria','Morocco','Libya','Egypt','Greece','Turkey','Syria','Lebanon','Israel'],None)),
 ('wrome','西罗马帝国','#a04a4a',395,476,(['Italy','Spain','Portugal','France','Tunisia','Algeria','Morocco'],None)),
 ('byz','东罗马·拜占庭','#8a6bb8',395,1453,(['Turkey','Greece','Bulgaria','Albania','Serbia'],None)),
 ('arab','阿拉伯帝国','#4f9d8a',632,1258,(['Saudi Arabia','Iraq','Syria'],None)),
 ('mongolemp','蒙古帝国','#4f9e7a',1206,1368,(['Mongolia'],None)),
 ('ottoman_rise','奥斯曼帝国·兴起','#6a7f9e',1299,1520,(['Turkey'],(25,36,45,43))),
 ('ottoman_peak','奥斯曼帝国·极盛','#6a7f9e',1521,1683,(['Turkey','Greece','Bulgaria','Serbia','Albania','Egypt','Syria','Iraq','Saudi Arabia','Israel','Lebanon'],None)),
 ('ottoman_fall','奥斯曼帝国·衰落','#6a7f9e',1684,1922,(['Turkey'],None)),
 ('turkiye','土耳其共和国','#5b8fa9',1923,2026,(['Turkey'],None)),
 ('mughal','莫卧儿帝国','#9a7a4a',1526,1857,(['India','Pakistan'],None)),
 ('britishindia','英属印度','#7a5fae',1858,1946,(['India','Pakistan'],None)),
 ('india_rep','印度共和国','#c9864a',1947,2026,(['India'],None)),
 ('prussia','普鲁士王国','#8a8fae',1701,1870,(['Germany'],(6,47,24,55))),
 ('germany_emp','德意志帝国','#8a8fae',1871,1918,(['Germany'],None)),
 ('germany_wei','魏玛共和国','#8a8fae',1919,1932,(['Germany'],None)),
 ('germany_3r','第三帝国','#6a6f8e',1933,1945,(['Germany','Austria'],None)),
 ('germany_occ','德国·盟军占领','#8a8fae',1946,1948,(['Germany'],None)),
 ('germany_frg','联邦德国','#8a8fae',1949,2026,(['Germany'],None)),
 ('maya','玛雅','#c98a4a',250,900,(['Mexico'],None)),
 ('inca','印加帝国','#8a6bb8',1438,1533,(['Peru','Ecuador','Bolivia','Chile'],(-81,-23,-66,2))),
 ('aztec','阿兹特克帝国','#b07a3e',1428,1521,(['Mexico'],(-104,17,-96,23))),
]

# ---------- 近代国家（M3 第二步：形成期轮廓示意） ----------
MODERN_ACTOR_DEFS = [
 ('portugal_avis','葡萄牙·阿维斯王朝','#7a9e8a',1415,1579,(['Portugal'],None)),
 ('portugal_union','伊比利亚联盟','#b8913a',1580,1639,(['Portugal'],None)),
 ('portugal_brag','葡萄牙·布拉干萨','#7a9e8a',1640,1909,(['Portugal'],None)),
 ('portugal_rep','葡萄牙共和国','#7a9e8a',1910,2026,(['Portugal'],None)),
 ('spain_cat','卡斯蒂利亚-阿拉贡联合王国','#c9a04a',1479,1515,(['Spain'],None)),
 ('spain_habs','西班牙·哈布斯堡','#c9a04a',1516,1699,(['Spain'],None)),
 ('spain_bourbon','波旁西班牙','#b8913a',1700,1930,(['Spain'],None)),
 ('spain_2rep','西班牙第二共和国','#c9a04a',1931,1939,(['Spain'],None)),
 ('spain_franco','西班牙国(佛朗哥)','#c9a04a',1939,1975,(['Spain'],None)),
 ('spain_king','西班牙王国','#c9a04a',1975,2026,(['Spain'],None)),
 ('russia_tsardom','俄罗斯沙皇国','#4f8a5a',1547,1720,(['Russia'],(28,45,60,70))),
 ('russia_emp1','俄罗斯帝国','#4f8a5a',1721,1799,(['Russia','Ukraine','Belarus'],(22,45,65,72))),
 ('russia_exp','俄罗斯帝国·东扩','#4f8a5a',1800,1916,(['Russia','Ukraine','Belarus','Finland','Poland'],(25,45,180,78))),
 ('russia_ussr','苏联','#a04a4a',1917,1990,(['Russia','Ukraine','Belarus','Kazakhstan','Uzbekistan','Turkmenistan','Kyrgyzstan','Tajikistan','Georgia','Armenia','Azerbaijan','Moldova','Lithuania','Latvia','Estonia'],None)),
 ('russia_ru','俄罗斯联邦','#4f8a5a',1991,2026,(['Russia'],None)),
 ('japan_yamato','大和朝廷','#c96f8a',300,794,(['Japan'],None)),
 ('japan_heian','平安时代','#c96f8a',794,1184,(['Japan'],None)),
 ('japan_kama','镰仓幕府','#c96f8a',1185,1332,(['Japan'],None)),
 ('japan_muro','室町幕府','#c96f8a',1333,1572,(['Japan'],None)),
 ('japan_seng','战国·安土桃山','#c96f8a',1573,1602,(['Japan'],None)),
 ('japan_edo','江户幕府','#c96f8a',1603,1867,(['Japan'],None)),
 ('japan_meiji','明治维新以后','#c96f8a',1868,2026,(['Japan'],None)),
 ('france_capet','卡佩王朝','#5b7fce',987,1327,(['France'],None)),
 ('france_valois','瓦卢瓦王朝','#6b8fe0',1328,1588,(['France'],None)),
 ('france_bourbon','波旁王朝','#4a6fc0',1589,1791,(['France'],None)),
 ('france_rev','法兰西第一共和','#3f6fb5',1792,1803,(['France'],None)),
 ('france_emp','法兰西第一帝国','#2f4f8f',1804,1814,(['France','Belgium'],None)),
 ('france_rest','波旁复辟王朝','#5875b8',1815,1847,(['France'],None)),
 ('france_rep','法兰西共和国','#5b7fce',1848,2026,(['France'],None)),
 ('uk','英国','#5a7fae',1707,2026,(['United Kingdom'],None)),
 ('usa_13','美国·十三州','#4a6fb8',1776,1802,(['United States of America'],(-82,30,-66,47))),
 ('usa_lou','美国·路易斯安那购地','#4a6fb8',1803,1818,(['United States of America'],(-104,28,-66,49))),
 ('usa_fl','美国·佛罗里达并入','#4a6fb8',1819,1844,(['United States of America'],(-104,24,-66,49))),
 ('usa_tx','美国·得克萨斯并入','#4a6fb8',1845,1852,(['United States of America'],(-109,24,-66,49))),
 ('usa_w','美国·西进完成','#4a6fb8',1853,1866,(['United States of America'],(-124,24,-66,49))),
 ('usa_full','美国','#4a6fb8',1867,2026,(['United States of America'],None)),
 ('australia','澳大利亚','#b89a4f',1901,2026,(['Australia'],None)),
 ('mali','马里帝国','#d9a03c',1235,1600,(['Mali'],(-15,8,5,26))),
 ('ghana','加纳帝国','#c98a3d',800,1234,(['Mali','Mauritania','Senegal'],(-17,9,0,23))),
 ('songhai','桑海帝国','#a86a2e',1464,1591,(['Niger','Burkina Faso','Nigeria','Benin','Mali'],(-2,6,16,24))),
 ('ethiopia','埃塞俄比亚','#5fae6a',1137,2026,(['Ethiopia'],None)),
 ('brazil','巴西','#3f9e7a',1822,2026,(['Brazil'],(-82,-40,-30,10))),
 ('argentina','阿根廷','#7fb8c9',1816,2026,(['Argentina'],(-78,-60,-50,-20))),
 ('sweden','瑞典帝国','#4f7fc0',1611,1721,(['Sweden','Finland','Estonia','Latvia'],(5,54,32,70))),
 ('dutch_rep','荷兰共和国','#e08a3c',1581,1794,(['Netherlands'],None)),
 ('netherlands_kingdom','荷兰王国','#e08a3c',1815,2026,(['Netherlands'],None)),
 ('plc','波兰立陶宛联邦','#c65a7a',1569,1795,(['Poland','Lithuania','Belarus','Ukraine','Latvia'],(14,48,33,58))),
 ('hre','神圣罗马帝国','#8f86b8',962,1806,(['Germany','Austria','Czechia','Switzerland','Slovenia'],(5.8,45.0,17.5,56.0))),
 ('venice','威尼斯共和国','#4fc0b8',697,1797,(['Italy'],(10.0,44.2,13.6,46.8))),
 ('kalmar','卡尔马联盟','#c08a4f',1397,1523,(['Denmark','Norway','Sweden','Finland','Iceland'],(-30,54,34,72))),
 ('papacy','教皇国','#c9c05a',756,1870,(['Italy'],(10.5,41.2,13.8,43.9))),
 ('maya2','玛雅·后古典(奇琴伊察)','#c98a4a',901,1200,(['Mexico'],(-92,18,-86,22))),
 ('mayapan','玛雅潘同盟','#c98a4a',1201,1441,(['Mexico'],(-92,18,-86,22))),
 ('denmark_norway','丹麦-挪威联合王国','#b8864a',1524,1813,(['Denmark','Norway','Iceland'],None)),
 ('egypt_mid','古埃及·中王国','#d4af37',-2055,-1650,(['Egypt'],None)),
 ('egypt_new','古埃及·新王国','#e5b842',-1550,-1069,(['Egypt','Sudan','Syria','Israel','Lebanon'],None)),
 ('egypt_late','古埃及·后期王朝','#b89638',-664,-343,(['Egypt'],None)),
 ('parthia','安息帝国(帕提亚)','#8b5a8e',-247,224,(['Iran','Turkmenistan','Iraq'],None)),
 ('kushan','贵霜帝国','#c47e47',30,375,(['Afghanistan','Pakistan','Uzbekistan','Tajikistan'],None)),
 ('gokturk','突厥汗国','#5d8aa8',552,744,(['MONGOLIA','Kazakhstan','Kyrgyzstan'],None)),
 ('samanid','萨曼王朝','#7b68a6',819,999,(['Uzbekistan','Tajikistan','Iran'],None)),
 ('khwarazm','花剌子模','#4f8a8b',1077,1231,(['Uzbekistan','Turkmenistan','Iran'],None)),
 ('timurid','帖木儿帝国','#3d7a6e',1370,1507,(['Uzbekistan','Iran','Afghanistan','Turkmenistan'],None)),
 ('maurya','孔雀帝国','#d4883a',-322,-185,(['India','Pakistan','Bangladesh'],None)),
 ('gupta','笈多帝国','#e09f4a',320,550,(['India','Bangladesh'],(68,14,92,30))),
 ('chola','朱罗王朝(注辇)','#c95b4a',848,1279,(['India','Sri Lanka'],(73,5,84,20))),
 ('delhi_sult','德里苏丹国','#6b8e6b',1206,1526,(['India','Pakistan','Bangladesh'],(60,14,97,34))),
 ('srivijaya','室利佛逝','#3b9c8c',650,1377,(['Indonesia','Malaysia'],(94,-8,108,7))),
 ('khmer','吴哥帝国(高棉)','#b87344',802,1431,(['Cambodia','Thailand','Laos'],(97,10,109,16))),
 ('majapahit','满者伯夷','#c96f4a',1293,1527,(['Indonesia'],(105,-10,116,-4))),
 ('ayutthaya','阿瑜陀耶王国(暹罗)','#d9a04a',1351,1767,(['Thailand'],None)),
 ('florence','佛罗伦萨共和国','#c25b56',1115,1569,(['Italy'],(9.5,42.5,12.5,44.5))),
 ('milan','米兰公国','#6a7fa6',1395,1535,(['Italy'],(8.5,44.5,11.5,46.6))),
 ('naples','那不勒斯王国','#5a8f7b',1282,1816,(['Italy'],(12.5,36.5,18.5,42.5))),
 ('italy_king','意大利王国','#4f9d69',1861,1946,(['Italy'],None)),
 ('italy_rep','意大利共和国','#4f9d69',1946,2026,(['Italy'],None)),
]
CN_IDS = {a[0] for a in ACTOR_DEFS}
ACTOR_DEFS += WORLD_ACTOR_DEFS
ACTOR_DEFS += MODERN_ACTOR_DEFS

ACTORS = []
for aid, name, color, frm, to, spec in ACTOR_DEFS:
    r = region_of(spec)
    if not r:
        print('WARN empty region:', aid)
        continue
    ACTORS.append({'id': aid, 'name': name, 'color': color, 'from': frm, 'to': to, 'region': r, 'cn': aid in CN_IDS})

# ---------- 城市 ----------
places = load('assets/ne_110m_populated_places_simple.geojson')
CITIES = []
for f in places['features']:
    p = f['properties']
    if p.get('pop_max', 0) >= 400000:
        CITIES.append([round(p['longitude'], 2), round(p['latitude'], 2), p.get('name'), p['pop_max']])

CAPS = [
 ['西安(长安)', 108.9, 34.3], ['洛阳', 112.45, 34.68], ['安阳(殷墟)', 114.35, 36.1],
 ['开封', 114.3, 34.8], ['南京', 118.8, 32.06], ['杭州(临安)', 120.15, 30.27],
 ['北京', 116.4, 39.9], ['成都', 104.06, 30.67], ['广州', 113.26, 23.13],
 ['武汉', 114.3, 30.6], ['沈阳', 123.4, 41.8], ['上海', 121.47, 31.23],
]

DATA = {
    'LAND': LAND,
    'ACTORS': ACTORS,
    'CITIES': CITIES,
    'CAPS': CAPS,
    'ROUTES': [
     {'id':'silk','name':'丝绸之路','type':'land','color':'#d9b36a','fromY':-138,'toY':1453,
      'pts':[[108.9,34.3],[87.6,43.8],[75,40],[62,36],[51.4,35.7]]},
     {'id':'zhenghe','name':'郑和下西洋','type':'sea','color':'#4fd1c5','fromY':1405,'toY':1433,
      'pts':[[118.8,32.06],[112,16],[102.2,2.2],[72.8,19],[55,12],[39.6,-6.8]]},
     {'id':'viking','name':'维京航线','type':'sea','color':'#9a8be0','fromY':793,'toY':1066,
      'pts':[[8.5,60.4],[0,52],[-5,58],[-22,64],[-45,60]]},
     {'id':'columbus','name':'哥伦布航线','type':'sea','color':'#4fd1c5','fromY':1492,'toY':1504,
      'pts':[[-6.2,36.5],[-20,-28],[-53,12],[-70,19]]},
     {'id':'gama','name':'达伽马航线','type':'sea','color':'#4fd1c5','fromY':1498,'toY':1524,
      'pts':[[-9.1,38.7],[18,-34],[39,-20],[55,-10],[72.8,19]]},
     {'id':'mayflower','name':'五月花航线','type':'sea','color':'#4fd1c5','fromY':1620,'toY':1776,
      'pts':[[-2,50],[-30,42],[-60,43],[-71,42.3]]},
     {'id':'firstfleet','name':'第一舰队航线','type':'sea','color':'#4fd1c5','fromY':1788,'toY':1901,
      'pts':[[0,50],[-18,0],[-25,-25],[30,-35],[100,-38],[151.2,-33.9]]},
     {'id':'panam','name':'泛美航空','type':'air','color':'#f0c060','fromY':1935,'toY':2026,
      'pts':[[-122.4,37.8],[-157.9,21.3],[165,-5],[145,14],[121,14.6]]},
     {'id':'jet','name':'喷气跨大西洋','type':'air','color':'#f0c060','fromY':1958,'toY':2026,
      'pts':[[-73.9,40.7],[-40,52],[-10,51],[-0.1,51.5]]},
    ],
}

html = open(SRC, encoding='utf-8').read()
assert html.count('/*__DATA__*/null') == 1, 'DATA placeholder missing'
html = html.replace('/*__DATA__*/null', json.dumps(DATA, ensure_ascii=False, separators=(',', ':')))
mascot = base64.b64encode(open('assets/mascot.png', 'rb').read()).decode()
assert '__MASCOT_B64__' in html
html = html.replace('__MASCOT_B64__', 'data:image/png;base64,' + mascot)
open(OUT, 'w', encoding='utf-8').write(html)
print('actors:', len(ACTORS), 'cities:', len(CITIES), 'KB:', round(len(html.encode('utf-8'))/1024))
