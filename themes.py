# -*- coding: utf-8 -*-
"""테마(섹터) 분류 — TradingView 산업 분류 + 대표 종목 지정으로 일본 종목을 한글 테마로 묶는다."""

# key, 한글명, 대표 ETF(Yahoo, 도쿄 상장), 헤드라인 매칭 키워드(일·영 소문자)
THEMES = [
    ('semis',     '반도체·장비',          '2644.T', ['半導体', '製造装置', 'hbm', 'semiconductor', 'chip', 'tsmc', 'ウエハ', 'メモリ', 'advantest', 'tokyo electron']),
    ('elec',      '전자부품·전기기기',    '1625.T', ['電子部品', '電機', '精密', 'mlcc', 'センサー', 'コンデンサ', 'electronics']),
    ('wires',     '전선·데이터센터 인프라', None,   ['電線', '光ファイバ', '光ファイバー', 'データセンター', 'data center', 'fujikura', 'フジクラ']),
    ('autos',     '자동차·부품',          '1622.T', ['自動車', 'トヨタ', 'ホンダ', '日産', '関税', 'automaker', ' ev ', 'toyota', 'honda', 'nissan']),
    ('machinery', '기계·로봇·FA',         '1624.T', ['機械', 'ロボット', '工作機械', '建機', 'fa関連', 'robot', 'machinery']),
    ('heavy',     '방산·중공업·조선',     None,     ['防衛', '防衛費', '重工', '造船', 'ミサイル', '艦艇', 'defense', 'shipbuild', 'mitsubishi heavy']),
    ('trading',   '종합상사',             '1629.T', ['商社', 'バフェット', 'berkshire', 'trading house', '三菱商事', '三井物産', '伊藤忠']),
    ('banks',     '은행',                 '1631.T', ['銀行', 'メガバンク', '利上げ', '日銀', 'boj', 'rate hike', '金利', 'bank of japan']),
    ('finance',   '증권·보험·금융',       '1632.T', ['証券', '保険', '損保', '生保', 'リース', 'insurer', 'brokerage', 'nomura']),
    ('realestate', '부동산·건설',         '1633.T', ['不動産', '建設', 'ゼネコン', '地価', 'マンション', 'real estate', 'construction']),
    ('retail',    '소매·외식·인바운드',   '1630.T', ['小売', '百貨店', 'インバウンド', '訪日', 'ドラッグストア', '免税', '外食', 'tourism', 'inbound', 'retail']),
    ('games',     '게임·엔터·레저',       None,     ['ゲーム', '任天堂', 'アニメ', 'エンタメ', 'switch', 'nintendo', 'sony', 'ソニー', 'gaming', 'anime']),
    ('internet',  '인터넷·IT서비스',      '1626.T', ['ソフトウェア', 'クラウド', '生成ai', 'dx', 'saas', 'システム', 'software', 'softbank group', 'ソフトバンクg']),
    ('telecom',   '통신',                 None,     ['通信', '携帯', 'ntt', 'kddi', '5g', 'telecom']),
    ('services',  '서비스·인재·광고',     None,     ['人材', '広告', '派遣', '採用', 'recruit', 'advertising']),
    ('pharma',    '제약·바이오',          '1621.T', ['製薬', '新薬', '治験', '承認', '創薬', 'バイオ', 'fda', 'pharma', 'drug']),
    ('medtech',   '의료기기·헬스케어',    None,     ['医療機器', '内視鏡', '介護', '病院', 'medtech', 'medical device']),
    ('foods',     '식품·생활소비재',      '1617.T', ['食品', '飲料', 'ビール', '化粧品', '日用品', 'たばこ', 'beverage', 'cosmetics']),
    ('chem',      '화학·소재',            '1620.T', ['化学', '素材', '繊維', '樹脂', 'フォトレジスト', 'chemical']),
    ('steel',     '철강·비철·자원',       '1623.T', ['鉄鋼', '非鉄', '銅', '金価格', '鉱山', 'steel', 'copper', 'nippon steel']),
    ('energy',    '석유·가스',            '1618.T', ['原油', '石油', 'lng', 'opec', 'crude', 'oil']),
    ('power',     '전력·가스·원전',       '1627.T', ['電力', '原発', '再稼働', '原子力', 'ガス', '電気料金', 'nuclear', 'utility']),
    ('transport', '운송·해운·항공',       '1628.T', ['海運', '空運', '鉄道', '物流', 'コンテナ', '運賃', '航空', 'shipping', 'airline']),
    ('other',     '기타',                 None,     []),
]
THEME_NAME = {k: n for k, n, _, _ in THEMES}
THEME_ETF = {k: e for k, _, e, _ in THEMES if e}

# 시장 전반 모니터용 ETF (테마 대표 ETF 외, 모두 도쿄 상장)
EXTRA_ETFS = [('1321.T', '닛케이225 ETF'), ('1306.T', 'TOPIX ETF'), ('2516.T', '그로스250 ETF'),
              ('1615.T', 'TOPIX 은행업 ETF'), ('1343.T', 'J-REIT ETF'), ('1570.T', '닛케이 레버리지'),
              ('1357.T', '닛케이 더블인버스')]

# 지수 카드: (이름, 후보 기호 목록). 'TV:' = TradingView, 'JPX:' = 일본거래소 공시값, 그 외 = Yahoo
INDICES = [
    ('닛케이225', ['^N225', 'TV:TVC:NI225']),
    ('TOPIX', ['998405.T', 'JPX:Topix', 'TV:TSE:TOPIX']),
    ('엔/달러', ['JPY=X', 'TV:FX_IDC:USDJPY']),
    ('원/100엔', ['JPYKRW=X', 'TV:FX_IDC:JPYKRW']),
    ('일본 10년물', ['TV:TVC:JP10Y']),
    ('코스피', ['^KS11']),
    ('나스닥(전일)', ['^IXIC']),
    ('필라 반도체(전일)', ['^SOX']),
    ('미 10년물', ['^TNX']),
    ('WTI', ['CL=F']),
    ('금', ['GC=F']),
    ('비트코인', ['BTC-USD']),
]

# 산업 문자열 키워드 → 테마 (먼저 맞는 것이 우선)
_IND_RULES = [
    ('semis',      ['semiconductor', 'electronic production equipment']),
    ('heavy',      ['aerospace', 'defense', 'military', 'shipbuilding']),
    ('pharma',     ['biotech', 'pharmaceutical', 'biological product', 'medicinal chemicals']),
    ('medtech',    ['medical', 'hospital', 'health', 'ophthalmic', 'dental', 'surgical', 'nursing']),
    ('telecom',    ['wireless telecommunications', 'major telecommunications', 'specialty telecommunications',
                    'telecommunications services']),
    ('internet',   ['packaged software', 'software', 'information technology services', 'internet',
                    'data processing', 'computer services', 'edp services']),
    ('games',      ['recreational products', 'movies', 'entertainment', 'casinos', 'gaming', 'toys']),
    ('services',   ['personnel', 'advertising', 'marketing services', 'commercial services',
                    'miscellaneous commercial', 'professional services', 'business services']),
    ('autos',      ['motor vehicle', 'auto parts', 'automotive', 'tires']),
    ('wires',      ['wires', 'cable', 'fiber optic']),
    ('elec',       ['electronic components', 'electronic equipment', 'electrical products', 'electronics/appliances',
                    'electronics distributors', 'telecommunications equipment', 'computer peripheral',
                    'computer processing', 'computer communications', 'office equipment', 'electronic']),
    ('machinery',  ['industrial machinery', 'trucks/construction/farm', 'machinery', 'tools & hardware',
                    'industrial conglomerates', 'metal fabrication']),
    ('transport',  ['marine shipping', 'railroads', 'airlines', 'air freight', 'trucking', 'other transportation',
                    'transportation']),
    ('energy',     ['oil', 'integrated oil', 'coal', 'gas production']),
    ('power',      ['electric utilities', 'gas distributors', 'water utilities', 'utilities', 'alternative power']),
    ('banks',      ['major banks', 'regional banks', 'banks', 'savings']),
    ('finance',    ['investment banks', 'brokers', 'insurance', 'finance/rental/leasing', 'investment managers',
                    'financial conglomerates', 'investment trusts', 'financial', 'credit']),
    ('trading',    ['wholesale distributors']),
    ('realestate', ['real estate', 'engineering & construction', 'homebuilding', 'building products',
                    'construction materials', 'reit']),
    ('steel',      ['steel', 'aluminum', 'precious metals', 'other metals', 'metals/minerals', 'mining']),
    ('chem',       ['chemicals', 'chemical', 'industrial specialties', 'textiles', 'forest products',
                    'pulp & paper', 'containers/packaging', 'agricultural commodities']),
    ('foods',      ['food', 'beverages', 'household/personal care', 'tobacco', 'personal products']),
    ('retail',     ['department stores', 'specialty stores', 'apparel/footwear retail', 'drugstore', 'food retail',
                    'discount stores', 'internet retail', 'restaurants', 'hotels', 'apparel/footwear',
                    'home furnishings', 'consumer services', 'retail', 'catalog']),
]

_SECTOR_RULES = {
    'electronic technology': 'elec', 'technology services': 'internet', 'health technology': 'pharma',
    'health services': 'medtech', 'finance': 'finance', 'retail trade': 'retail', 'consumer services': 'retail',
    'consumer durables': 'elec', 'consumer non-durables': 'foods', 'producer manufacturing': 'machinery',
    'industrial services': 'realestate', 'commercial services': 'services', 'distribution services': 'trading',
    'energy minerals': 'energy', 'utilities': 'power', 'transportation': 'transport', 'communications': 'telecom',
    'process industries': 'chem', 'non-energy minerals': 'steel',
}

# 대표 종목: 코드 → (테마, 한글명, 일본어 약칭|별칭 — 헤드라인 매칭용)
NAMES = {
    # 반도체·장비
    '8035': ('semis', '도쿄일렉트론', '東京エレクトロン|東エレク'), '6857': ('semis', '어드반테스트', 'アドバンテスト|アドバンテ'),
    '6920': ('semis', '레이저텍', 'レーザーテック'), '6146': ('semis', '디스코', 'ディスコ'),
    '7735': ('semis', '스크린홀딩스', 'SCREEN'), '6525': ('semis', '고쿠사이일렉트릭', 'KOKUSAI'),
    '6323': ('semis', '로체', 'ローツェ'), '7729': ('semis', '도쿄정밀', '東京精密'), '3436': ('semis', '섬코', 'SUMCO'),
    '4063': ('semis', '신에쓰화학', '信越化学'), '6723': ('semis', '르네사스', 'ルネサス'),
    '6526': ('semis', '소시오넥스트', 'ソシオネクスト'), '285A': ('semis', '키옥시아', 'キオクシア'),
    '4062': ('semis', '이비덴', 'イビデン'), '6315': ('semis', '토와', 'TOWA'), '6871': ('semis', '니혼마이크로닉스', '日本マイクロニクス'),
    '4186': ('semis', '도쿄오카공업', '東京応化'), '6963': ('semis', '롬', 'ローム'), '6890': ('semis', '페로텍', 'フェローテック'),
    '6728': ('semis', '알박', 'アルバック'), '6361': ('semis', '에바라제작소', '荏原製作所|荏原'),
    # 전자부품·전기기기
    '6861': ('elec', '키엔스', 'キーエンス'), '6981': ('elec', '무라타제작소', '村田製作所|村田製'), '6762': ('elec', 'TDK', 'TDK'),
    '6971': ('elec', '교세라', '京セラ'), '6594': ('elec', '니덱', 'ニデック'), '6752': ('elec', '파나소닉', 'パナソニック'),
    '6501': ('elec', '히타치제작소', '日立製作所|日立'), '6503': ('elec', '미쓰비시전기', '三菱電機'), '6645': ('elec', '오므론', 'オムロン'),
    '7751': ('elec', '캐논', 'キヤノン'), '7741': ('medtech', '호야', 'HOYA'), '6479': ('elec', '미네베아미쓰미', 'ミネベアミツミ'),
    # 전선·데이터센터
    '5803': ('wires', '후지쿠라', 'フジクラ'), '5801': ('wires', '후루카와전기공업', '古河電気工業|古河電工'),
    '5802': ('wires', '스미토모전기공업', '住友電気工業|住友電工'), '5805': ('wires', 'SWCC', 'SWCC'),
    # 자동차·부품
    '7203': ('autos', '도요타자동차', 'トヨタ'), '7267': ('autos', '혼다', 'ホンダ'), '7201': ('autos', '닛산자동차', '日産'),
    '7269': ('autos', '스즈키', 'スズキ'), '7270': ('autos', '스바루', 'SUBARU|スバル'), '7261': ('autos', '마쓰다', 'マツダ'),
    '7272': ('autos', '야마하발동기', 'ヤマハ発動機'), '5108': ('autos', '브리지스톤', 'ブリヂストン'),
    '6902': ('autos', '덴소', 'デンソー'), '7259': ('autos', '아이신', 'アイシン'),
    # 기계·로봇·FA
    '6954': ('machinery', '화낙', 'ファナック'), '6273': ('machinery', 'SMC', 'SMC'), '6506': ('machinery', '야스카와전기', '安川電機'),
    '6301': ('machinery', '고마쓰', 'コマツ|小松製作所'), '6326': ('machinery', '구보타', 'クボタ'), '6367': ('machinery', '다이킨공업', 'ダイキン'),
    '6383': ('machinery', '다이후쿠', 'ダイフク'),
    # 방산·중공업·조선
    '7011': ('heavy', '미쓰비시중공업', '三菱重工'), '7013': ('heavy', 'IHI', 'IHI'), '7012': ('heavy', '가와사키중공업', '川崎重工|川重'),
    '7003': ('heavy', '미쓰이E&S', '三井E&S'), '7014': ('heavy', '나무라조선소', '名村造船'),
    # 종합상사
    '8058': ('trading', '미쓰비시상사', '三菱商事'), '8031': ('trading', '미쓰이물산', '三井物産'), '8001': ('trading', '이토추상사', '伊藤忠'),
    '8053': ('trading', '스미토모상사', '住友商事'), '8002': ('trading', '마루베니', '丸紅'), '2768': ('trading', '소지쓰', '双日'),
    '8015': ('trading', '도요타통상', '豊田通商'),
    # 은행
    '8306': ('banks', '미쓰비시UFJ', '三菱UFJ|三菱ＵＦＪ'), '8316': ('banks', '미쓰이스미토모FG', '三井住友フィナンシャル|三井住友FG'),
    '8411': ('banks', '미즈호FG', 'みずほ'), '8308': ('banks', '리소나HD', 'りそな'), '8309': ('banks', '미쓰이스미토모트러스트', '三井住友トラスト'),
    '7182': ('banks', '유초은행', 'ゆうちょ銀'), '8331': ('banks', '지바은행', '千葉銀'), '5831': ('banks', '시즈오카FG', 'しずおか'),
    # 증권·보험·금융
    '8604': ('finance', '노무라HD', '野村ホールディングス|野村HD'), '8601': ('finance', '다이와증권그룹', '大和証券'),
    '8766': ('finance', '도쿄해상HD', '東京海上'), '8725': ('finance', 'MS&AD', 'MS&AD'), '8630': ('finance', 'SOMPO HD', 'SOMPO'),
    '8750': ('finance', '다이이치생명HD', '第一生命'), '8591': ('finance', '오릭스', 'オリックス'), '8697': ('finance', '일본거래소그룹', '日本取引所'),
    '8473': ('finance', 'SBI HD', 'SBIホールディングス|SBIHD'), '6178': ('finance', '일본우정', '日本郵政'), '7181': ('finance', '간포생명', 'かんぽ生命'),
    # 부동산·건설
    '8801': ('realestate', '미쓰이부동산', '三井不動産'), '8802': ('realestate', '미쓰비시지쇼', '三菱地所'),
    '8830': ('realestate', '스미토모부동산', '住友不動産'), '1925': ('realestate', '다이와하우스', '大和ハウス'),
    '1928': ('realestate', '세키스이하우스', '積水ハウス'), '1801': ('realestate', '다이세이건설', '大成建設'),
    '1812': ('realestate', '가지마건설', '鹿島'), '1803': ('realestate', '시미즈건설', '清水建設'), '1802': ('realestate', '오바야시구미', '大林組'),
    # 소매·외식·인바운드
    '9983': ('retail', '패스트리테일링(유니클로)', 'ファーストリテイリング|ファストリ|ユニクロ'), '3382': ('retail', '세븐앤아이', 'セブン&アイ|セブン＆アイ'),
    '8267': ('retail', '이온', 'イオン'), '7532': ('retail', '팬퍼시픽(돈키호테)', 'パン・パシフィック|ドン・キホーテ|PPIH'),
    '3099': ('retail', '미쓰코시이세탄', '三越伊勢丹'), '8233': ('retail', '다카시마야', '高島屋|髙島屋'),
    '3086': ('retail', 'J.프론트리테일링', 'J.フロント|Ｊ．フロント'), '3088': ('retail', '마쓰키요코코카라', 'マツキヨココカラ'),
    '2702': ('retail', '일본맥도날드', '日本マクドナルド'), '3563': ('retail', '스시로(F&LC)', 'FOOD & LIFE|スシロー'),
    '7453': ('retail', '료힌케이카쿠(무인양품)', '良品計画|無印良品'), '9843': ('retail', '니토리', 'ニトリ'),
    # 게임·엔터·레저
    '7974': ('games', '닌텐도', '任天堂'), '6758': ('games', '소니그룹', 'ソニーグループ|ソニーG|ソニー'), '9697': ('games', '캡콘', 'カプコン'),
    '9766': ('games', '코나미', 'コナミ'), '7832': ('games', '반다이남코', 'バンダイナムコ'), '9684': ('games', '스퀘어에닉스', 'スクウェア・エニックス|スクエニ'),
    '3659': ('games', '넥슨', 'ネクソン'), '6460': ('games', '세가사미', 'セガサミー'), '4661': ('games', '오리엔탈랜드', 'オリエンタルランド'),
    '9602': ('games', '도호', '東宝'), '4816': ('games', '도에이애니메이션', '東映アニメ'), '9468': ('games', '가도카와', 'KADOKAWA'),
    # 인터넷·IT서비스
    '9984': ('internet', '소프트뱅크그룹', 'ソフトバンクグループ|ソフトバンクG|SBG'), '4689': ('internet', '라인야후', 'LINEヤフー'),
    '4755': ('internet', '라쿠텐그룹', '楽天グループ|楽天G'), '4385': ('internet', '메루카리', 'メルカリ'), '4307': ('internet', '노무라종합연구소', '野村総合研究所|野村総研'),
    '3697': ('internet', '시프트', 'SHIFT'), '4704': ('internet', '트렌드마이크로', 'トレンドマイクロ'), '6702': ('internet', '후지쓰', '富士通'),
    '6701': ('internet', 'NEC', 'NEC'), '4684': ('internet', '오빅', 'オービック'), '2413': ('internet', '엠쓰리', 'エムスリー'),
    '3994': ('internet', '머니포워드', 'マネーフォワード'), '4751': ('internet', '사이버에이전트', 'サイバーエージェント'),
    # 통신
    '9432': ('telecom', 'NTT', '日本電信電話|NTT'), '9433': ('telecom', 'KDDI', 'KDDI'), '9434': ('telecom', '소프트뱅크', ''),
    # 서비스
    '6098': ('services', '리크루트HD', 'リクルート'), '4324': ('services', '덴쓰그룹', '電通'), '9735': ('services', '세콤', 'セコム'),
    # 제약·바이오
    '4502': ('pharma', '다케다약품', '武田薬品|武田'), '4568': ('pharma', '다이이치산쿄', '第一三共'), '4519': ('pharma', '주가이제약', '中外製薬'),
    '4503': ('pharma', '아스텔라스제약', 'アステラス'), '4578': ('pharma', '오쓰카HD', '大塚HD|大塚ホールディングス'), '4523': ('pharma', '에자이', 'エーザイ'),
    '4507': ('pharma', '시오노기제약', '塩野義'), '4151': ('pharma', '교와기린', '協和キリン'), '4528': ('pharma', '오노약품', '小野薬品'),
    # 의료기기
    '7733': ('medtech', '올림푸스', 'オリンパス'), '4543': ('medtech', '테루모', 'テルモ'), '6869': ('medtech', '시스멕스', 'シスメックス'),
    # 식품·생활소비재
    '2914': ('foods', 'JT(일본담배)', '日本たばこ|JT'), '2502': ('foods', '아사히그룹', 'アサヒグループ|アサヒ'), '2503': ('foods', '기린HD', 'キリンHD|キリンホールディングス'),
    '2802': ('foods', '아지노모토', '味の素'), '2801': ('foods', '깃코만', 'キッコーマン'), '4452': ('foods', '가오', '花王'), '4911': ('foods', '시세이도', '資生堂'),
    # 화학·소재
    '4005': ('chem', '스미토모화학', '住友化学'), '4188': ('chem', '미쓰비시케미컬', '三菱ケミカル'), '3407': ('chem', '아사히카세이', '旭化成'),
    '4183': ('chem', '미쓰이화학', '三井化学'), '3402': ('chem', '도레이', '東レ'), '5201': ('chem', 'AGC', 'AGC'),
    # 철강·비철
    '5401': ('steel', '일본제철', '日本製鉄'), '5411': ('steel', 'JFE홀딩스', 'JFE'), '5713': ('steel', '스미토모금속광산', '住友金属鉱山|住友鉱'),
    '5711': ('steel', '미쓰비시머티리얼', '三菱マテリアル'), '5706': ('steel', '미쓰이금속', '三井金属'),
    # 석유·가스
    '1605': ('energy', 'INPEX', 'INPEX'), '5020': ('energy', 'ENEOS', 'ENEOS'), '5019': ('energy', '이데미쓰코산', '出光興産|出光'),
    # 전력·가스
    '9501': ('power', '도쿄전력HD', '東京電力|東電'), '9503': ('power', '간사이전력', '関西電力|関電'), '9502': ('power', '주부전력', '中部電力'),
    '9531': ('power', '도쿄가스', '東京ガス'), '9532': ('power', '오사카가스', '大阪ガス'), '9508': ('power', '규슈전력', '九州電力'),
    '9506': ('power', '도호쿠전력', '東北電力'),
    # 운송·해운·항공
    '9020': ('transport', 'JR동일본', 'JR東日本'), '9022': ('transport', 'JR도카이', 'JR東海'), '9201': ('transport', '일본항공', '日本航空|JAL'),
    '9202': ('transport', 'ANA HD', 'ANAホールディングス|ANAHD'), '9101': ('transport', '일본우선', '日本郵船'), '9104': ('transport', '상선미쓰이', '商船三井'),
    '9107': ('transport', '가와사키기선', '川崎汽船|川汽'), '9143': ('transport', 'SG홀딩스', 'SGホールディングス|SGHD'),
}


def ko_name(code):
    x = NAMES.get(code)
    return x[1] if x else None


def ja_alias(code):
    x = NAMES.get(code)
    return [a for a in x[2].split('|') if a] if x else []


def theme_of(code, sector, industry):
    if code in NAMES:
        return NAMES[code][0]
    ind = (industry or '').lower()
    if ind:
        for key, kws in _IND_RULES:
            if any(k in ind for k in kws):
                return key
    sec = (sector or '').lower()
    if sec in _SECTOR_RULES:
        return _SECTOR_RULES[sec]
    for s, k in _SECTOR_RULES.items():
        if s in sec:
            return k
    return 'other'
