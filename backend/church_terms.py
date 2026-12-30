"""
기독교 용어 사전 - 다락방 전도운동 특화
류광수 목사 / 이주현 목사 교회 용어 포함
+ 의료 용어 사전
"""

# ===== 1. 삼위일체 / 하나님 =====
TRINITY = [
    "하나님",
    "예수님", "예수 그리스도", "그리스도", "주님", "주 예수",
    "성령님", "성신", "보혜사",
    "성부", "성자", "성령",
    "성삼위",
    "여호와", "야훼", "엘로힘", "아도나이",
    "임마누엘", "메시아",
    "예수는 그리스도",
]

# ===== 2. 다락방 핵심 용어 (최우선) =====
DARAKBANG_CORE = [
    # 핵심 비전
    "렘넌트", "237", "5000", "237나라", "5000종족",
    "237 빛", "선교사", "파송",
    
    # 7 시리즈
    "7망대", "7여정", "7이정표",
    "절대 망대", "절대 여정", "절대 이정표",
    "7포인트", "7천제자",
    "777 기도",
    "1천망대",
    "1000 RUTC",
    "7000 RT 선교사",
    
    # 단계/개념
    "오직", "유일성", "재창조", "천명", "소명", "사명",
    "보좌화", "생활화", "개인화", "제자화", "세계화",
    
    # 장소/구조
    "다락방", "미션홈", "태중 미션홈", "지교회", "팀사역",
    "마가다락방", "갈보리산", "감람산",
    "드로아교회",
    "드로아 교회",
    "하베스터선교교회",
    "하베스터 선교 교회",
    
    # 특수 용어
    "홀리메이슨",
    "CVDIP",
    "Covenant",
    "Vision",
    "Dream",
    "Image",
    "Practice",
    
    # 영문 용어
    "Heavenly", "Thronely", "Eternally", "Blessing", "블레싱",
    
    # 대상
    "TCK", "CCK", "NCK",
    "렘넌트 세대",
    "렘넌트",
    
    # 영적 전쟁 용어
    "사단", "흑암", "보좌", "시공간", "전무후무",
    "3단체", "뉴에이지", "프리메이슨", "유대인", "재앙", "지옥배경",

    # 성경 관련
    "네피림", "바벨탑", "앉은뱅이", "무교병", "유월절",

    # 행사/모임
    "성회", "전도대회", "수련회", "전도집회", "집회", "세미나", "기도수첩", "포럼방", "포럼 방", "대학부",

    # 선교/교육 약어
    "OURS", "WIOS", "WIO",
    "HMC",  # Harvesters Missions Church
    "HMIS", # Harvesters Missions International School
    "HMVS", # Harvester Mission Vision School
    "WRC",  # World Remnant Conference
    "RVIS", # Rwanda Vision International School
    "RRTS", # Rwanda Remnant Theological Seminary
    "REA",  # Rwanda East-africa Africa
    "RUTC", # Remnant Unity Training Center
    "Remnant Unity Training Center",
    "RTS",  # Remnant Theological Seminary
    "RSTS", # Remnant Summit Training Synagogue
    "RBS",  # Remnant Bible School / context-dependent abbreviation
    "RVS",  # Remnant Vision School
    "Remnant Vision School",
    "RPS",  # Remnant Parents School
    "RLS",  # Remnant Leader School
    "RGS",  # Remnant Global School
    
    # 예배 용어
    "교독", "합독", "교독문",
]

# ===== 특수 용어 강화 규칙 =====
# 1차 품질 개선용 중앙 규칙입니다. 새 특수 용어가 생기면 여기부터 추가합니다.
SPECIAL_TERM_RULES = [
    {
        "canonical": "OURS",
        "meaning": "OURS",
        "aliases": [
            "OURS", "O U R S", "Our-S",
            "아월스", "아워스",
            "오 유 알 에스", "오 유 아르 에스",
        ],
        "case_sensitive_aliases": ["OURS", "O U R S"],
        "standalone_aliases": True,
    },
    {
        "canonical": "WIOS",
        "meaning": "WIOS",
        "aliases": [
            "WIOS", "W I O S",
            "더블유 아이 오 에스", "더블유 아이 오 애스",
        ],
        "standalone_aliases": True,
    },
    {
        "canonical": "WIO",
        "meaning": "WIO",
        "aliases": ["WIO", "W I O", "더블유 아이 오"],
        "standalone_aliases": True,
    },
    {
        "canonical": "CVDIP",
        "meaning": "Covenant Vision Dream Image Practice",
        "aliases": [
            "CVDIP",
            "C V D I P",
            "cvdip",
            "c v d i p",
            "씨 브이 디 아이 피",
            "씨브이디아이피",
            "시 브이 디 아이 피",
            "시브이디아이피",
        ],
        "full_name_aliases": [
            "Covenant Vision Dream Image Practice",
        ],
        "context_mistakes": [],
        "context_terms": [
            "Covenant",
            "Vision",
            "Dream",
            "Image",
            "Practice",
            "언약",
            "비전",
            "꿈",
            "이미지",
            "실천",
        ],
    },
    {
        "canonical": "WRC",
        "meaning": "World Remnant Conference",
        "aliases": [
            "WRC",
            "W R C",
            "wrc",
            "w r c",
            "더블유 알 씨",
            "더블유알씨",
            "더블유 아르 씨",
            "더블유아르씨",
        ],
        "full_name_aliases": [
            "World Remnant Conference",
            "World Remnant Convention",
            "월드 렘넌트 컨퍼런스",
            "월드렘넌트컨퍼런스",
            "세계 렘넌트 대회",
            "세계렘넌트대회",
        ],
        "context_mistakes": [
            "WRC",
            "W R C",
            "더블유 알 씨",
            "월드 렘넌트 컨퍼런스",
        ],
        "context_terms": [
            "WRC",
            "World Remnant Conference",
            "렘넌트",
            "세계",
            "대회",
            "컨퍼런스",
        ],
    },
    {
        "canonical": "HMC",
        "meaning": "Harvesters Missions Church",
        "aliases": [
            "HMC",
            "H M C",
            "hmc",
            "h m c",
            "에이치 엠 씨",
            "에이치엠씨",
        ],
        "full_name_aliases": [
            "Harvesters Missions Church",
            "Harvester Mission Church",
            "Harvester Missions Church",
            "Harvesters Mission Church",
        ],
        "context_mistakes": [],
        "context_terms": [
            "HMC",
            "Harvesters Missions Church",
            "하베스터",
            "선교",
            "교회",
        ],
    },
    {
        "canonical": "HMIS",
        "meaning": "Harvesters Missions International School",
        "aliases": [
            "HMIS",
            "H M I S",
            "hmis",
            "h m i s",
            "에이치 엠 아이 에스",
            "에이치엠아이에스",
        ],
        "full_name_aliases": [
            "Harvesters Missions International School",
            "Harvester Mission International School",
            "Harvester Missions International School",
            "Harvesters Mission International School",
        ],
        "context_mistakes": [],
        "context_terms": [
            "HMIS",
            "Harvesters Missions International School",
            "하베스터",
            "국제학교",
            "International School",
        ],
    },
    {
        "canonical": "RVIS",
        "meaning": "Rwanda Vision International School",
        "aliases": [
            "RVIS",
            "R V I S",
            "rvis",
            "r v i s",
            "알 브이 아이 에스",
            "알브이아이에스",
        ],
        "full_name_aliases": [
            "Rwanda Vision International School",
            "Remnant Vision International School",
        ],
        "context_mistakes": [],
        "context_terms": [
            "RVIS",
            "Rwanda Vision International School",
            "Rwanda",
            "Vision International School",
        ],
    },
    {
        "canonical": "RRTS",
        "meaning": "Rwanda Remnant Theological Seminary",
        "aliases": [
            "RRTS",
            "R R T S",
            "rrts",
            "r r t s",
            "알 알 티 에스",
            "알알티에스",
        ],
        "full_name_aliases": [
            "Rwanda Remnant Theological Seminary",
            "Remnant Reformed Theological Seminary",
        ],
        "context_mistakes": [
            "RSTS",
            "R S T S",
            "RTS",
            "알 에스 티 에스",
            "알에스티에스",
            "알 티 에스",
            "알티에스",
        ],
        "context_terms": [
            "Rwanda Remnant Theological Seminary",
            "Rwanda",
            "르완다",
            "Remnant Theological",
            "Theological Seminary",
            "신학교",
        ],
    },
    {
        "canonical": "RTS",
        "meaning": "Remnant Theological Seminary",
        "aliases": [
            "RTS",
            "R T S",
            "rts",
            "r t s",
            "알 티 에스",
            "알티에스",
        ],
        "full_name_aliases": [
            "Remnant Theological Seminary",
        ],
        "context_mistakes": [],
        "context_terms": [
            "RTS",
            "Remnant Theological Seminary",
            "Theological Seminary",
            "신학교",
        ],
    },
    {
        "canonical": "RSTS",
        "meaning": "Remnant Summit Training Synagogue",
        "aliases": [
            "RSTS",
            "R S T S",
            "rsts",
            "r s t s",
            "알 에스 티 에스",
            "알에스티에스",
        ],
        "full_name_aliases": [
            "Remnant Summit Training Synagogue",
            "Remnant Summit Training School",
        ],
        "context_mistakes": [
            "RRTS",
            "R R T S",
            "RTS",
            "알 알 티 에스",
            "알알티에스",
            "알 티 에스",
            "알티에스",
        ],
        "context_terms": [
            "Remnant Summit Training Synagogue",
            "Summit Training",
            "서밋",
            "훈련",
            "시나고그",
            "Synagogue",
        ],
    },
    {
        "canonical": "RPS",
        "meaning": "Remnant Parents School",
        "aliases": [
            "RPS",
            "R P S",
            "rps",
            "r p s",
            "알 피 에스",
            "알피에스",
        ],
        "full_name_aliases": [
            "Remnant Parents School",
        ],
        "context_mistakes": [],
        "context_terms": [
            "RPS",
            "Remnant Parents School",
            "Parents School",
            "부모",
        ],
    },
    {
        "canonical": "RLS",
        "meaning": "Remnant Leader School",
        "aliases": [
            "RLS",
            "R L S",
            "rls",
            "r l s",
            "알 엘 에스",
            "알엘에스",
        ],
        "full_name_aliases": [
            "Remnant Leader School",
        ],
        "context_mistakes": [],
        "context_terms": [
            "RLS",
            "Remnant Leader School",
            "Leader School",
            "리더",
        ],
    },
    {
        "canonical": "RGS",
        "meaning": "Remnant Global School",
        "aliases": [
            "RGS",
            "R G S",
            "rgs",
            "r g s",
            "알 지 에스",
            "알지에스",
        ],
        "full_name_aliases": [
            "Remnant Global School",
        ],
        "context_mistakes": [],
        "context_terms": [
            "RGS",
            "Remnant Global School",
            "Global School",
            "글로벌",
        ],
    },
    {
        "canonical": "REA",
        "meaning": "Rwanda East-africa Africa",
        "aliases": [
            "REA",
            "R E A",
            "rea",
            "r e a",
            "알 이 에이",
            "알이에이",
        ],
        "full_name_aliases": [
            "Rwanda East-africa Africa",
            "Rwanda East Africa Africa",
            "Rwanda, East Africa, Africa",
        ],
        "context_mistakes": [],
        "context_terms": [
            "REA",
            "Rwanda East-africa Africa",
            "Rwanda",
            "East Africa",
            "Africa",
            "르완다",
            "동아프리카",
            "아프리카",
        ],
    },
    {
        "canonical": "RUTC",
        "meaning": "Remnant Unity Training Center",
        "aliases": [
            "RUTC",
            "R U T C",
            "rutc",
            "r u t c",
            "알 유 티 씨",
            "알유티씨",
            "알 유 티 시",
            "알유티시",
            "아르 유 티 씨",
            "아르유티씨",
        ],
        "full_name_aliases": [
            "Remnant Unity Training Center",
            "Remnant Training Unity Center",
        ],
        "context_mistakes": [
            "NRDC",
            "N R D C",
            "nrdc",
            "n r d c",
            "RDC",
            "R D C",
            "rdc",
            "r d c",
            "RUDC",
            "R U D C",
            "rudc",
            "r u d c",
        ],
        "context_terms": [
            "RUTC",
            "RVS",
            "RVIS",
            "HMC",
            "HMIS",
            "Remnant",
            "Remnant Unity Training Center",
            "렘넌트",
            "훈련",
            "센터",
            "Training Center",
            "Unity Training",
        ],
    },
    {
        "canonical": "RVS",
        "meaning": "Remnant Vision School",
        "aliases": [
            "RVS",
            "R V S",
            "rvs",
            "r v s",
            "알 브이 에스",
            "알브이에스",
            "알 브이 애스",
            "알브이애스",
        ],
        "full_name_aliases": [
            "Remnant Vision School",
        ],
        "context_mistakes": [
            "RVH",
            "R V H",
            "rvh",
            "r v h",
            "RBS",
            "R B S",
            "rbs",
            "r b s",
            "알 비 에스",
            "알비에스",
        ],
        "context_terms": [
            "RVS",
            "RUTC",
            "RVIS",
            "HMC",
            "HMIS",
            "Remnant Vision School",
            "Remnant Vision",
            "Vision School",
            "비전 스쿨",
            "비전스쿨",
            "비전학교",
            "드로아교회",
            "유아유치",
            "유치부",
            "유초등부",
            "어린이",
        ],
    },
]

MULTILINGUAL_DOMAIN_TERM_RULES = [
    {
        "ko": "망대",
        "meaning": "영적 망대/전략적 망대",
        "en_terms": ["Bartizan", "bartizan"],
        "en_aliases": [
            "bartizan",
            "bartizans",
            "bartison",
            "bartisons",
            "bartisan",
            "bartisans",
            "artisan",
            "artisans",
            "partisan",
            "partisans",
        ],
        "ja_terms": ["バルティザン", "望楼", "やぐら", "見張り台"],
        "ja_aliases": [
            "バルティザン",
            "バーティザン",
            "バルチザン",
            "バーチザン",
            "望楼",
            "やぐら",
            "櫓",
            "見張り台",
            "見張り 台",
        ],
    },
    {
        "ko": "파수대",
        "meaning": "파수/감시를 위한 탑",
        "en_terms": ["watchtower", "watch tower"],
        "en_aliases": [
            "watchtower",
            "watchtowers",
            "watch tower",
            "watch towers",
            "watch-tower",
            "watch-towers",
        ],
        "ja_terms": ["監視塔", "見張り台", "望楼"],
        "ja_aliases": [
            "監視塔",
            "監視 塔",
            "見張り台",
            "見張り 台",
            "望楼",
        ],
    },
]

# ===== 3. 담임목사 =====
PASTORS = [
    "류광수 목사", "류광수 목사님",
    "이주현 목사", "이주현 목사님",
    "류광수", "이주현","장승경", "이진성", "황상배", "이성훈", "백운규", "김귀숙", 
    "이흥애", "정영자", "김명자",
    "서경", "김소영", "장대원", "송미솔", "엄희숙",
]

# 음성 인식 시 표기만 참고하는 인명입니다. 직분이나 전체 이름을 추정해
# 강제 치환하지 않도록 PASTORS와 분리해 관리합니다.
REFERENCE_PERSON_NAMES = [
    "김성빈",
    "김준서",
    "박수경",
    "양하준",
    "이세라",
    "한세희",
    "이정민",
]

# ===== 4. 예배 용어 =====
WORSHIP_TERMS = [
    "교독", "합독", "교독문",
    "전주", "찬송", "기도", "성경봉독",
    "설교", "말씀", "헌금", "송영", "축도", "후주",
    "개회찬송", "폐회찬송",
    "대표기도", "합심기도", "통성기도",
    "렘넌트 예배", "지교회 예배",
]

# ===== 5. 자주 틀리는 발음/표기 교정 사전 =====
COMMON_MISTAKES = {
    # 숫자 관련
    "이삼칠": "237",
    "이백삼십칠": "237",
    "오천": "5000",
    
    # 영문 음차
    "램넌트": "렘넌트",
    "레넌트": "렘넌트",
    "레므난트": "렘넌트",
    "렘런트": "렘넌트",
    "램런트": "렘넌트",
    "레먼트": "렘넌트",
    "렘먼트": "렘넌트",
    "렘 난트": "렘넌트",
    "렙논트": "렘넌트",
    "렙 논트": "렘넌트",
    "렘넌뜨": "렘넌트",
    "랩넌트": "렘넌트",
    
    # 발음 유사어
    "망대": "망대",
    "칠망대": "7망대",
    "칠여정": "7여정",
    "칠이정표": "7이정표",
    "그리스또": "그리스도",
    "그리 스도": "그리스도",
    "그리 스또": "그리스도",
    "그리스 도": "그리스도",
    "그리스 토": "그리스도",
    "무교 병": "무교병",
    "무교뱅": "무교병",
    "무교 벵": "무교병",
    "무교뼝": "무교병",
    "무교 변": "무교병",
    
    # 영어 용어
    "헤븐리": "Heavenly",
    "쓰론리": "Thronely",
    "이터널리": "Eternally",
    
    # 띄어쓰기
    "절대망대": "절대 망대",
    "절대여정": "절대 여정",
    "절대이정표": "절대 이정표",
    
    # 일반 기독교 용어
    "부활젤": "부활절",
    "성탄젤": "성탄절",
    "하나 님": "하나님",
    "예수 님": "예수님",
    "성령 님": "성령님",

    # 음성인식 오류 교정
    "할라고": "하려고",
    "갈라고": "가려고",
    "볼라고": "보려고",
    "알라고": "알려고",
    "먹을라고": "먹으려고",
    "배심": "뱃심",
    "최상머리": "책상머리",
    "찌나는": "찐한",
    "드로우게교회": "드로아교회",
    "드로에게교회": "드로아교회",
    "드로아 교회": "드로아교회",
    "미션 홈": "미션홈",
    "미샨홈": "미션홈",
    "미션훔": "미션홈",
    "태중미션홈": "태중 미션홈",
    "태중 미션 홈": "태중 미션홈",
    "태중미션 홈": "태중 미션홈",
    "기도 수첩": "기도수첩",
    "기두수첩": "기도수첩",
    "기도 수찹": "기도수첩",
    "하베스터 선교 교회": "하베스터선교교회",
    "하베스트 선교 교회": "하베스터선교교회",
    "하베스터 선교교회": "하베스터선교교회",
    "하베스턴선교교회": "하베스터선교교회",
    "하베스터 미션 처치": "하베스터선교교회",
    "H M C": "HMC",
    "에이치 엠 씨": "HMC",
    "에이치엠씨": "HMC",
    "H M I S": "HMIS",
    "에이치 엠 아이 에스": "HMIS",
    "에이치엠아이에스": "HMIS",
    "H M V S": "HMVS",
    "에이치 엠 브이 에스": "HMVS",
    "에이치엠브이에스": "HMVS",
    "W R C": "WRC",
    "더블유 알 씨": "WRC",
    "더블유알씨": "WRC",
    "더블유 아르 씨": "WRC",
    "더블유아르씨": "WRC",
    "월드 렘넌트 컨퍼런스": "World Remnant Conference",
    "월드렘넌트컨퍼런스": "World Remnant Conference",
    "세계 렘넌트 대회": "World Remnant Conference",
    "세계렘넌트대회": "World Remnant Conference",
    "R R T S": "RRTS",
    "알 알 티 에스": "RRTS",
    "알알티에스": "RRTS",
    "R V I S": "RVIS",
    "알 브이 아이 에스": "RVIS",
    "알브이아이에스": "RVIS",
    "R U T C": "RUTC",
    "알 유 티 씨": "RUTC",
    "알유티씨": "RUTC",
    "알 유 티 시": "RUTC",
    "알유티시": "RUTC",
    "아르 유 티 씨": "RUTC",
    "아르유티씨": "RUTC",
    "R T S": "RTS",
    "알 티 에스": "RTS",
    "알티에스": "RTS",
    "R S T S": "RSTS",
    "알 에스 티 에스": "RSTS",
    "알에스티에스": "RSTS",
    "R B S": "RBS",
    "알 비 에스": "RBS",
    "알비에스": "RBS",
    "R V S": "RVS",
    "알 브이 에스": "RVS",
    "알브이에스": "RVS",
    "알 브이 애스": "RVS",
    "알브이애스": "RVS",
    "R P S": "RPS",
    "알 피 에스": "RPS",
    "알피에스": "RPS",
    "R L S": "RLS",
    "알 엘 에스": "RLS",
    "알엘에스": "RLS",
    "R G S": "RGS",
    "알 지 에스": "RGS",
    "알지에스": "RGS",
    "RLTS": "RRTS",
    "두구": "투구",
    "렘피림": "네피림",
    "레피림": "네피림",
    "래피림": "네피림",
    "회 버아웃이": "회복이",
    "앉은 뱅이": "앉은뱅이",
    "안즌뱅이": "앉은뱅이",
    "안은뱅이": "앉은뱅이",
    "안즌뱅": "앉은뱅이",
    "삼오늘": "3오늘",
    "삼 오늘": "3오늘",
    "세오늘": "3오늘",
    "세 오늘": "3오늘",
    "사모늘": "3오늘",
    "사모 늘": "3오늘",
    "포럼망": "포럼방",
    "포럼 망": "포럼방",
    "유초동부": "유초등부",
    "유초 동부": "유초등부",
    "교 역자": "교역자",
    "교 육자": "교육자",
    "부 교역자": "부교역자",
    "부 교육자": "부교육자",
    "임만누엘": "임마누엘",
    "임만": "임마누엘",
    "D 모델": "디모데",
    "D모델": "디모데",
    "디 모델": "디모데",
    "디모델": "디모데",
    "최책감": "죄책감",
    "최책": "죄책",
    "대희": "대위",

    # 선교 약어
    "알이에이": "REA",
    "알 이 에이": "REA",
    "아르이에이": "REA",
    "아르 이 에이": "REA",

    # 성경/역사 용어 음성인식 오류
    "아수르": "앗수르",
    "유락민": "유랑민",
    "노량민": "유랑민",

    # 역사적 인물 음성인식 오류
    "쉽어": "쉬버",
    "시버": "쉬버",
    "록펠라": "록펠러",
    "로크펠러": "록펠러",
    "워너 메이커": "워너메이커",
    "워내메이커": "워너메이커",
    "워네메이커": "워너메이커",
    "카네기아": "카네기",
    "카르네기": "카네기",
    "마틴루터": "마틴 루터",
    "마틴루터킹": "마틴 루터 킹",
}

# ===== 6. 역사적 인물 =====
HISTORICAL_PEOPLE = [
    # 미국 역사적 인물
    "록펠러", "카네기", "워너메이커", "존 워너메이커", "쉬버",
    # 종교개혁자
    "마틴 루터",
]

# ===== 7. 성경 주요 인물 =====
BIBLE_PEOPLE = [
    "아담", "이브", "노아", "아브라함", "이삭", "야곱",
    "요셉", "모세", "아론", "여호수아", "사무엘",
    "다윗", "솔로몬", "엘리야", "엘리사", "이사야", "예레미야",
    "에스겔", "다니엘", "요나",
    "마리아", "요셉", "세례 요한", "베드로", "바울",
    "요한", "야고보", "마태", "누가", "마가",
    "사드랏", "메삭", "아벳느고",
    "이스마엘", "이스르엘", "라헬", "이드로", "이새", "한나", "사라",
    "빌립", "가인", "아벨", "스데반",
]

# ===== 7. 성경 지명 =====
BIBLE_PLACES = [
    "예루살렘", "베들레헴", "나사렛", "갈릴리",
    "가나안", "애굽", "이집트", "바벨론", "앗수르",
    "갈보리산", "감람산", "시온산",
    "요단강", "홍해", "사해", "여리고", "나일강",
    "아람", "아람 나라", "로마", "마게도냐", "드로아", "아시아",

]

# ===== 8. 절기 =====
HOLIDAYS = [
    "부활절", "성탄절", "크리스마스", "추수감사절",
    "성령강림절", "사순절", "대강절",
    "고난주간", "종려주일", "성금요일",
]

# ===== 9. 신학 용어 =====
THEOLOGY = [
    "구원", "은혜", "믿음", "신앙",
    "회개", "중생", "성화", "칭의",
    "속죄", "화목", "구속",
    "영생", "천국", "지옥", "심판",
    "부활", "재림", "종말",
    "언약", "율법", "복음", "진리",
]

# ===== 10. 직분 =====
POSITIONS = [
    "목사", "목사님", "담임목사", "담임목사님",
    "장로", "장로님", "권사", "권사님",
    "집사", "집사님", "안수집사", "서리집사",
    "전도사", "전도사님",
    "교역자", "교역자님", "부교역자",
    "사모", "사모님",
    "구역장", "순장", "셀리더", "팀장",
]

# ===== 11. 의료 기초 용어 =====
MEDICAL_BASICS = [
    # 진료/검사
    "진단", "처방", "투약", "복용", "경과 관찰", "예후", "병력", "문진",
    "촉진", "청진", "혈압", "맥박", "체온", "산소포화도", "혈당",
    "소견", "증상", "징후", "합병증", "부작용", "금기", "적응증",
    "외래", "입원", "퇴원", "전원", "회진", "협진", "의뢰",
    "수술", "시술", "마취", "전신마취", "국소마취", "봉합", "절개",
    "CT", "MRI", "X-ray", "초음파", "내시경", "조직검사", "생검",
    "혈액검사", "소변검사", "심전도", "폐기능검사",
    "배설물",
    "CDE", "Common Data Elements",
    # 의료진
    "주치의", "전공의", "전문의", "레지던트", "인턴", "간호사", "약사",
]

# ===== 12. 주요 질병/질환 =====
MEDICAL_DISEASES = [
    # 심혈관
    "고혈압", "저혈압", "심근경색", "협심증", "심부전", "부정맥",
    "뇌졸중", "뇌경색", "뇌출혈", "동맥경화", "혈전", "색전",
    # 내분비/대사
    "당뇨병", "제1형 당뇨", "제2형 당뇨", "갑상선", "갑상선기능항진증",
    "갑상선기능저하증", "고지혈증", "이상지질혈증", "통풍", "골다공증",
    # 호흡기
    "폐렴", "천식", "기관지염", "만성폐쇄성폐질환", "COPD", "폐결핵",
    "기흉", "폐색전증", "수면무호흡증",
    # 소화기
    "위염", "위궤양", "십이지장궤양", "역류성 식도염", "과민성 대장 증후군",
    "크론병", "궤양성 대장염", "간염", "간경변", "지방간", "담석증",
    "췌장염", "맹장염", "충수염", "장폐색", "헬리코박터",
    # 비뇨기/신장
    "신부전", "만성 신장 질환", "요로감염", "신우신염", "요로결석",
    "방광염", "전립선비대증", "전립선염",
    # 근골격
    "관절염", "류마티스", "디스크", "추간판 탈출증", "척추관 협착증",
    "오십견", "건초염", "골절", "염좌", "인대 손상", "반월상 연골 손상",
    # 신경/정신
    "우울증", "불안장애", "공황장애", "불면증", "치매", "알츠하이머",
    "파킨슨병", "편두통", "신경통", "대상포진",
    # 뇌전증(간질) 관련
    "뇌전증", "간질", "간질 발작", "뇌전증 발작",
    "전신 발작", "부분 발작", "초점 발작", "국소 발작",
    "강직간대 발작", "강직 발작", "간대 발작", "결신 발작", "소발작", "대발작",
    "근간대 발작", "무긴장 발작", "긴장성 발작",
    "복합부분 발작", "단순부분 발작",
    "측두엽 뇌전증", "전두엽 뇌전증", "후두엽 뇌전증", "두정엽 뇌전증",
    "특발성 뇌전증", "증후성 뇌전증", "잠복성 뇌전증",
    "영아 연축", "웨스트 증후군", "레녹스가스토 증후군", "드라베 증후군",
    "소아 결신 뇌전증", "청소년 근간대 뇌전증", "청소년 결신 뇌전증",
    "양성 롤란딕 뇌전증", "열성 경련",
    "뇌전증 지속 상태", "간질 중첩증",
    "발작 역치", "발작 빈도", "발작 유형", "발작 조절",
    "뇌파", "뇌파검사", "EEG", "비디오 뇌파 모니터링",
    "항경련제", "항뇌전증약", "AED",
    "케톤식이", "케톤 식이요법", "미주신경자극술", "VNS",
    "뇌전증 수술", "측두엽 절제술", "뇌량 절개술",
    # 암/종양
    "위암", "폐암", "간암", "대장암", "유방암", "갑상선암", "전립선암",
    "췌장암", "식도암", "방광암", "난소암", "자궁경부암", "백혈병", "림프종",
    # 피부
    "아토피", "두드러기", "건선", "습진", "대상포진",
    # 안과/이비인후
    "백내장", "녹내장", "황반변성", "결막염", "중이염", "비염", "축농증", "편도염",
    # 감염
    "코로나", "독감", "인플루엔자", "패혈증", "대상포진", "결핵",
    # 기타
    "빈혈", "혈우병", "탈장", "치질", "하지정맥류", "갱년기", "자궁근종",
]

# ===== 13. 주요 약물/약 종류 =====
MEDICAL_DRUGS = [
    # 해열/진통/소염
    "타이레놀", "아세트아미노펜", "이부프로펜", "아스피린", "나프록센",
    "디클로페낙", "세레콕시브", "트라마돌", "코데인",
    # 항생제
    "아목시실린", "세팔로스포린", "아지스로마이신", "레보플록사신",
    "메트로니다졸", "반코마이신", "겐타마이신",
    # 심혈관
    "아스피린", "클로피도그렐", "와파린", "헤파린", "리바록사반",
    "아토르바스타틴", "로수바스타틴", "암로디핀", "니페디핀",
    "메토프롤올", "비소프롤올", "카르베딜롤",
    "로사르탄", "발사르탄", "텔미사르탄",
    "라미프릴", "에날라프릴", "캡토프릴",
    "푸로세미드", "히드로클로로티아지드", "스피로노락톤",
    "니트로글리세린",
    # 당뇨
    "메트포르민", "글리메피리드", "시타글립틴", "엠파글리플로진",
    "다파글리플로진", "인슐린", "란투스", "노보래피드",
    # 소화기
    "오메프라졸", "란소프라졸", "판토프라졸", "라베프라졸",
    "돔페리돈", "메토클로프라미드", "가스모틴",
    # 호흡기
    "살부타몰", "벤토린", "심비코트", "세레타이드", "스피리바",
    "몬테루카스트", "싱귤레어",
    # 정신/신경
    "졸피뎀", "로라제팜", "알프라졸람", "디아제팜",
    "에스시탈로프람", "설트랄린", "플루옥세틴", "벤라팍신",
    "퀘티아핀", "아리피프라졸", "리스페리돈",
    "가바펜틴", "프레가발린", "카바마제핀", "발프로산",
    # 뇌전증/항경련제
    "발프로에이트", "발프로산나트륨", "데파킨", "데파코트",
    "카바마제핀", "테그레톨", "옥스카바제핀", "트리렙탈",
    "라모트리진", "라믹탈",
    "레비티라세탐", "케프라",
    "토피라메이트", "토파맥스",
    "페니토인", "디란틴",
    "페노바르비탈", "루미날",
    "클로나제팜", "리보트릴",
    "조니사마이드", "엑세그란",
    "라코사마이드", "빔팻",
    "클로바잠", "프리지움",
    "비가바트린", "사브릴",
    "에토석시마이드", "자론틴",
    "퍼람파넬", "피콤파",
    "브리바라세탐", "브리비액트",
    "스티리펜톨", "디아코밋",
    "루피나마이드", "이노벨론",
    "센노사이드", "에피디올렉스", "칸나비디올", "CBD",
    # 갑상선
    "레보티록신", "씬지로이드", "메티마졸",
    # 스테로이드
    "프레드니솔론", "덱사메타손", "히드로코르티손",
    # 기타 상용약
    "세티리진", "로라타딘", "펙소페나딘",
    "실데나필", "타다라필",
    "알로푸리놀", "콜히친",
    "메토트렉세이트",
]

# ===== 14. 의료 용어 음성인식 오류 교정 =====
MEDICAL_CORRECTIONS = {
    # 약물명 오류
    "타이레돌": "타이레놀",
    "타이래놀": "타이레놀",
    "아세타미노펜": "아세트아미노펜",
    "이부프로팬": "이부프로펜",
    "아목시실런": "아목시실린",
    "메트폴민": "메트포르민",
    "매트포민": "메트포르민",
    "메트폴인": "메트포르민",
    "오매프라졸": "오메프라졸",
    "졸피담": "졸피뎀",
    "에스시탈로프": "에스시탈로프람",
    "프레드니소론": "프레드니솔론",
    "덱사메타선": "덱사메타손",
    "아토바스타틴": "아토르바스타틴",
    "로수바스타틴": "로수바스타틴",
    "암로디핀": "암로디핀",
    "발살탄": "발사르탄",
    "로살탄": "로사르탄",
    "시타그립틴": "시타글립틴",
    "엠파글리플로진": "엠파글리플로진",
    "인수린": "인슐린",
    "인슈린": "인슐린",

    # 질병명 오류
    "심군경색": "심근경색",
    "심급경색": "심근경색",
    "협신증": "협심증",
    "부정액": "부정맥",
    "뇌졸증": "뇌졸중",
    "뇌경색증": "뇌경색",
    "당료": "당뇨",
    "당료병": "당뇨병",
    "갑상생": "갑상선",
    "갑상생기능": "갑상선기능",
    "고지혈중": "고지혈증",
    "이상지질혈중": "이상지질혈증",
    "골다공중": "골다공증",
    "관절연": "관절염",
    "류마치스": "류마티스",
    "류머티스": "류마티스",
    "루마티스": "류마티스",
    "추간반": "추간판",
    "추간판탈출": "추간판 탈출",
    "척추관협착": "척추관 협착",
    "알츠하이마": "알츠하이머",
    "알쯔하이머": "알츠하이머",
    "파킨손": "파킨슨",
    "패현증": "패혈증",
    "패열증": "패혈증",
    "백내장증": "백내장",
    "녹내장증": "녹내장",
    "황반변정": "황반변성",
    "전립선비대": "전립선비대증",
    "전립선연": "전립선염",
    "과민성대장": "과민성 대장",
    "역류성식도": "역류성 식도",
    "만성폐쇄성": "만성폐쇄성",
    "수면무호흡": "수면무호흡증",
    "하지정맥류": "하지정맥류",
    "우울증": "우울증",
    "불안장에": "불안장애",
    "공황장에": "공황장애",

    # 뇌전증 관련 오류
    "간질발작": "간질 발작",
    "뇌전증발작": "뇌전증 발작",
    "뇌전중": "뇌전증",
    "뇌전정": "뇌전증",
    "뇌전층": "뇌전증",
    "간짐": "간질",
    "간진": "간질",
    "강직간대": "강직간대",
    "결신발작": "결신 발작",
    "소발착": "소발작",
    "대발착": "대발작",
    "항경련재": "항경련제",
    "항뇌전증약": "항뇌전증약",
    "발프로에이터": "발프로에이트",
    "발프로산나트류": "발프로산나트륨",
    "데파킹": "데파킨",
    "라모트리진": "라모트리진",
    "라모트리딘": "라모트리진",
    "라믹탈": "라믹탈",
    "래비티라세탐": "레비티라세탐",
    "레비티라세탐": "레비티라세탐",
    "캐프라": "케프라",
    "토파막스": "토파맥스",
    "토피라매이트": "토피라메이트",
    "페니토닌": "페니토인",
    "디란틴": "디란틴",
    "패노바비탈": "페노바르비탈",
    "페노발비탈": "페노바르비탈",
    "클로나재팜": "클로나제팜",
    "라코사마이트": "라코사마이드",
    "조니사마이트": "조니사마이드",
    "비가바트린": "비가바트린",
    "퍼람파넬": "퍼람파넬",
    "열성경련": "열성 경련",
    "뇌파겁사": "뇌파검사",
    "간질중첩": "간질 중첩",
    "케톤식이": "케톤 식이",
    "미주신경자극": "미주신경자극술",
    "측두엽뇌전증": "측두엽 뇌전증",
    "웨스트증후군": "웨스트 증후군",
    "레녹스가스토": "레녹스가스토 증후군",
    "드라베증후군": "드라베 증후군",

    # 의료 용어 오류
    "처방전": "처방전",
    "혈앞": "혈압",
    "형압": "혈압",
    "혈당치": "혈당치",
    "산소포하도": "산소포화도",
    "심전도검사": "심전도 검사",
    "내시경검사": "내시경 검사",
    "조직겁사": "조직검사",
    "합변증": "합병증",
    "부작융": "부작용",
    "경과관찰": "경과 관찰",
    "씨디이": "CDE",
    "시디이": "CDE",
    "씨 디 이": "CDE",
    "시 디 이": "CDE",
    "커먼 데이터 엘리먼츠": "Common Data Elements",
    "커먼데이터엘리먼츠": "Common Data Elements",
    "알 유 티 씨": "RUTC",
    "알유티씨": "RUTC",
    "알 유 티 시": "RUTC",
    "알유티시": "RUTC",
    "아르 유 티 씨": "RUTC",
    "아르유티씨": "RUTC",
    "알 브이 에스": "RVS",
    "알브이에스": "RVS",
    "알 브이 애스": "RVS",
    "알브이애스": "RVS",
}

# ===== 통합 용어 리스트 =====
def _build_special_term_terms() -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for rule in SPECIAL_TERM_RULES:
        for term in [rule["canonical"], rule["meaning"], *rule.get("full_name_aliases", [])]:
            if term and term not in seen:
                seen.add(term)
                terms.append(term)
    for rule in MULTILINGUAL_DOMAIN_TERM_RULES:
        for term in [
            rule.get("ko"),
            rule.get("meaning"),
            *rule.get("en_terms", []),
            *rule.get("ja_terms", []),
        ]:
            if term and term not in seen:
                seen.add(term)
                terms.append(term)
    return terms


SPECIAL_TERM_TERMS = _build_special_term_terms()

ALL_CHURCH_TERMS = (
    DARAKBANG_CORE +
    SPECIAL_TERM_TERMS +
    PASTORS +
    REFERENCE_PERSON_NAMES +
    TRINITY +
    WORSHIP_TERMS +
    HISTORICAL_PEOPLE +
    BIBLE_PEOPLE +
    BIBLE_PLACES +
    HOLIDAYS +
    THEOLOGY +
    POSITIONS
)

ALL_MEDICAL_TERMS = (
    MEDICAL_BASICS +
    MEDICAL_DISEASES +
    MEDICAL_DRUGS
)

# ===== 영어 일반 STT 오류 교정 =====
EN_COMMON_CORRECTIONS = {
    # Common STT homophones / mishearings
    "their are": "there are",
    "there going": "they're going",
    "your welcome": "you're welcome",
    "could of": "could have",
    "should of": "should have",
    "would of": "would have",
    "alot": "a lot",
    "atleast": "at least",
    "incase": "in case",
    "infact": "in fact",
    "aswell": "as well",
    "thankyou": "thank you",
    "nevermind": "never mind",
    "per say": "per se",
    "for all intensive purposes": "for all intents and purposes",
    "supposably": "supposedly",
    "irregardless": "regardless",
    "expecially": "especially",
    "probly": "probably",
    "prolly": "probably",
    "gonna": "going to",
    "wanna": "want to",
    "gotta": "got to",
    "kinda": "kind of",
    "sorta": "sort of",
    "dunno": "don't know",
    "lemme": "let me",
    "gimme": "give me",
    "c d e": "CDE",
    "r e a": "REA",
    "h m c": "HMC",
    "h m i s": "HMIS",
    "h m v s": "HMVS",
    "w r c": "WRC",
    "r r t s": "RRTS",
    "r v i s": "RVIS",
    "r u t c": "RUTC",
    "r s t s": "RSTS",
    "r b s": "RBS",
    "r v s": "RVS",
    "r p s": "RPS",
    "r l s": "RLS",
    "r g s": "RGS",
    # Church / school acronyms
    "hmc": "HMC",
    "hmis": "HMIS",
    "hmvs": "HMVS",
    "wrc": "WRC",
    "rrts": "RRTS",
    "rvis": "RVIS",
    "rutc": "RUTC",
    "rts": "RTS",
    "rsts": "RSTS",
    "rbs": "RBS",
    "rvs": "RVS",
    "rps": "RPS",
    "rls": "RLS",
    "rgs": "RGS",
    # Church name normalization
    "droa church": "Troas Church",
    "droah church": "Troas Church",
    "drowa church": "Troas Church",
    "droas church": "Troas Church",
    "troaz church": "Troas Church",
    "trows church": "Troas Church",
    "trose church": "Troas Church",
    "trous church": "Troas Church",
    "harvestor mission church": "Harvesters Missions Church",
    "harvister mission church": "Harvesters Missions Church",
    "missionhome": "Mission Home",
    "prayerjournal": "Prayer Journal",
    "pre natal mission home": "Prenatal Mission Home",
    "remnant training unity center": "Remnant Unity Training Center",
    "remnant unity training center": "Remnant Unity Training Center",
    "remnant vision school": "Remnant Vision School",
    "world remnant conference": "World Remnant Conference",
    "world remnant convention": "World Remnant Conference",
}

EN_MINISTRY_CORRECTIONS = {
    "blessin": "Blessing",
    "blasing": "Blessing",
    "blassing": "Blessing",
    "bless sing": "Blessing",
    "imanuel": "Immanuel",
    "imanual": "Immanuel",
    "immanual": "Immanuel",
    "emmanual": "Immanuel",
    "prayer journal": "Prayer Journal",
    "prayer jernal": "Prayer Journal",
    "prayer jurnal": "Prayer Journal",
    "player journal": "Prayer Journal",
    "player jernal": "Prayer Journal",
    "player jurnal": "Prayer Journal",
    "mission home": "Mission Home",
    "prenatal mission home": "Prenatal Mission Home",
    "harvester mission church": "Harvesters Missions Church",
    "troas church": "Troas Church",
    "remnant training unity center": "Remnant Unity Training Center",
    "remnant unity training center": "Remnant Unity Training Center",
    "remnant vision school": "Remnant Vision School",
    "common data element": "Common Data Elements",
    "common data elements": "Common Data Elements",
}

# ===== 영어 의료 용어 STT 오류 교정 =====
EN_MEDICAL_CORRECTIONS = {
    # Drug names
    "acetominifen": "acetaminophen",
    "acetominaphen": "acetaminophen",
    "acetaminafin": "acetaminophen",
    "ibuprofen": "ibuprofen",
    "ibuprofin": "ibuprofen",
    "amoxicilin": "amoxicillin",
    "amoxacillin": "amoxicillin",
    "metforman": "metformin",
    "metformine": "metformin",
    "omeperazole": "omeprazole",
    "omeprazol": "omeprazole",
    "insuline": "insulin",
    "levetiracitam": "levetiracetam",
    "leviteracetam": "levetiracetam",
    "carbamazapine": "carbamazepine",
    "carbamazapene": "carbamazepine",
    "valporate": "valproate",
    "valproic": "valproic",
    "lamotragine": "lamotrigine",
    "lamotrigene": "lamotrigine",
    "phenatoin": "phenytoin",
    "phenitoin": "phenytoin",
    "topiramate": "topiramate",
    "toparamate": "topiramate",
    "gabapenten": "gabapentin",
    "gabapentine": "gabapentin",
    "pregabaline": "pregabalin",
    "pregaballin": "pregabalin",
    "atorvastaten": "atorvastatin",
    "losartin": "losartan",
    "valsarten": "valsartan",
    "amlodapine": "amlodipine",
    "amlodopine": "amlodipine",

    # Disease / condition names
    "epilepsey": "epilepsy",
    "epileptic": "epileptic",
    "seisure": "seizure",
    "seizor": "seizure",
    "siezure": "seizure",
    "hypertention": "hypertension",
    "hypotention": "hypotension",
    "diabeties": "diabetes",
    "diabetis": "diabetes",
    "alzhiemers": "Alzheimer's",
    "alzheimers": "Alzheimer's",
    "parkinsons": "Parkinson's",
    "parkinsen": "Parkinson's",
    "newmonia": "pneumonia",
    "pneumona": "pneumonia",
    "artheritus": "arthritis",
    "arthritus": "arthritis",
    "astma": "asthma",
    "athsma": "asthma",
    "stroke": "stroke",
    "myocardial infraction": "myocardial infarction",
    "angena": "angina",
    "athero sclerosis": "atherosclerosis",
    "arrythmia": "arrhythmia",
    "arythmia": "arrhythmia",

    # Medical terms
    "perscription": "prescription",
    "perscribe": "prescribe",
    "diagnoses": "diagnosis",
    "prognoses": "prognosis",
    "symtoms": "symptoms",
    "symtems": "symptoms",
    "complecations": "complications",
    "side affects": "side effects",
    "anesthesia": "anesthesia",
    "anasthesia": "anesthesia",
    "surjery": "surgery",

    # Epilepsy-specific
    "tonic clonic": "tonic-clonic",
    "abscence seizure": "absence seizure",
    "absence seisure": "absence seizure",
    "myaclonic": "myoclonic",
    "mioclonic": "myoclonic",
    "electroencephalagram": "electroencephalogram",
    "electro encephalogram": "electroencephalogram",
    "vagus nerve stimulation": "vagus nerve stimulation",
    "ketogenic diet": "ketogenic diet",
    "status epileptecus": "status epilepticus",
    "status epilepticas": "status epilepticus",
    "febrile seizor": "febrile seizure",
    "febrile seisure": "febrile seizure",
    "lennox gastaut": "Lennox-Gastaut",
    "lennox gastot": "Lennox-Gastaut",
    "dravet sindrome": "Dravet syndrome",
    "drave syndrome": "Dravet syndrome",
    "west sindrome": "West syndrome",
    "temporal lob epilepsy": "temporal lobe epilepsy",
    "frontal lob epilepsy": "frontal lobe epilepsy",
}

def _loose_term_pattern(term: str) -> str:
    """Build a regex pattern that tolerates STT spacing inside known terms."""
    import re

    normalized = (term or "").strip()
    if not normalized:
        return ""
    parts = normalized.split()
    if len(parts) <= 1:
        return re.escape(normalized)
    if all(re.fullmatch(r"[A-Za-z]", part) for part in parts):
        return r"\s*".join(re.escape(part) for part in parts)
    if all(re.fullmatch(r"[가-힣]+", part) for part in parts):
        return r"\s*".join(re.escape(part) for part in parts)
    return r"\s+".join(re.escape(part) for part in parts)


def _special_term_alias_pattern(term: str) -> str:
    import re

    pattern = _loose_term_pattern(term)
    if not pattern:
        return pattern
    if re.fullmatch(r"[A-Za-z0-9\s]+", (term or "").strip()):
        return rf"(?<![A-Za-z0-9]){pattern}(?![A-Za-z0-9])"
    return pattern


def _special_term_context_pattern(term: str) -> str:
    return _loose_term_pattern(term)


def _normalize_special_term_rules(text: str) -> str:
    """Normalize app-level special terms before/after broader correction."""
    import re

    if not text:
        return text

    corrected = text
    for rule in SPECIAL_TERM_RULES:
        canonical = rule["canonical"]
        meaning = rule["meaning"]

        for alias in rule.get("aliases", []):
            pattern = _special_term_alias_pattern(alias)
            if pattern:
                if rule.get("standalone_aliases"):
                    # Keep adjoining words intact, while allowing Korean particles.
                    suffix = r"(?:(?:으로|에서|에게|처럼|보다|부터|까지|은|는|이|가|을|를|과|와|의|도|만|로)(?:는|도|만)?|입니다|이다|이고|이며|이라는|이라고|이라면)?"
                    pattern = rf"(?<!\w)(?:{pattern})(?={suffix}(?!\w))"
                flags = 0 if alias in rule.get("case_sensitive_aliases", []) else re.IGNORECASE
                corrected = re.sub(pattern, canonical, corrected, flags=flags)

        if rule.get("standalone_aliases"):
            # ASR may emit both the pronunciation and its spelling: 아월스(Our-S).
            corrected = re.sub(
                rf"(?<!\w){re.escape(canonical)}[ \t]*\([ \t]*{re.escape(canonical)}[ \t]*\)",
                canonical,
                corrected,
            )

        for alias in rule.get("full_name_aliases", []):
            pattern = _special_term_alias_pattern(alias)
            if pattern:
                corrected = re.sub(pattern, meaning, corrected, flags=re.IGNORECASE)

        context_terms = [term for term in rule.get("context_terms", []) if term]
        mistakes = [term for term in rule.get("context_mistakes", []) if term]
        if not context_terms or not mistakes:
            continue

        context_pattern = "|".join(_special_term_context_pattern(term) for term in context_terms)
        if not context_pattern:
            continue

        for mistake in mistakes:
            mistake_pattern = _special_term_alias_pattern(mistake)
            if not mistake_pattern:
                continue
            corrected = re.sub(
                rf"((?:{context_pattern})[^\n.!?]{{0,80}}){mistake_pattern}",
                lambda match: f"{match.group(1)}{canonical}",
                corrected,
                flags=re.IGNORECASE,
            )
            corrected = re.sub(
                rf"{mistake_pattern}(?=[^\n.!?]{{0,80}}(?:{context_pattern}))",
                canonical,
                corrected,
                flags=re.IGNORECASE,
            )

    return corrected


def get_special_term_prompt_hint(language: str = "ko") -> str:
    """Return a concise prompt hint generated from SPECIAL_TERM_RULES."""
    term_pairs = "; ".join(
        f"{rule['canonical']}={rule['meaning']}" for rule in SPECIAL_TERM_RULES
    )
    multilingual_pairs = "; ".join(
        (
            f"{rule['ko']}={rule['meaning']} "
            f"(EN: {', '.join(rule.get('en_terms', []))}; "
            f"JA: {', '.join(rule.get('ja_terms', []))})"
        )
        for rule in MULTILINGUAL_DOMAIN_TERM_RULES
    )
    context_notes = []
    for rule in SPECIAL_TERM_RULES:
        mistakes = ", ".join(rule.get("context_mistakes", [])[:3])
        contexts = ", ".join(rule.get("context_terms", [])[:4])
        if mistakes and contexts:
            context_notes.append(
                f"{mistakes} -> {rule['canonical']} when context includes {contexts}"
            )

    if language == "en":
        note = "; ".join(context_notes)
        return (
            "\n\n[Special Domain Terms]\n"
            f"- Keep these terms exact: {term_pairs}.\n"
            f"- Korean meaning map for multilingual terms: {multilingual_pairs}.\n"
            "- Use the meaning map to correct STT errors, but do not translate the transcript unless the source wording clearly uses the mapped term.\n"
            f"- Context-sensitive corrections: {note}.\n"
            "- Preserve these abbreviations exactly when they appear as domain terms."
        )
    if language == "ja":
        note = "; ".join(context_notes)
        return (
            "\n\n[専門用語]\n"
            f"- 次の表記を正確に維持してください: {term_pairs}.\n"
            f"- 韓国語の意味に対応する多言語用語: {multilingual_pairs}.\n"
            "- この対応表は音声認識誤りの補正に使い、原文がその用語を示していない場合は翻訳語を無理に追加しないでください。\n"
            f"- 文脈補正: {note}.\n"
            "- これらの略語は専門用語として正確に表記してください。"
        )
    note = "; ".join(context_notes)
    return (
        "\n\n[특수 용어 고정]\n"
        f"- 다음 용어는 정확히 유지하라: {term_pairs}.\n"
        f"- 한국어 의미 기준 다국어 매핑: {multilingual_pairs}.\n"
        "- 이 매핑은 STT 오인식 보정에만 사용하고, 원문에 없는 번역어를 임의로 추가하지 말라.\n"
        f"- 문맥 보정: {note}.\n"
        "- 고유명사 OURS(아월스/아워스/Our-S), WIOS(더블유 아이 오 에스), WIO(더블유 아이 오)는 각각 영문 대문자로만 표기하라. 발음이나 괄호 속 별칭을 덧붙이지 마라.\n"
        "- WIOS와 WIO는 서로 다른 표기다. 마지막 S 발화를 구분하고 임의로 추가·삭제하지 마라. 풀네임을 추정하거나 일반 영어 대명사 ours를 고유명사 OURS로 바꾸지 마라.\n"
        "- 약어를 풀어 쓰거나 다른 비슷한 약어로 바꾸지 말고, 도메인 문맥에서는 위 표기를 우선하라."
    )


def _build_name_correction_instruction(custom_terms: list[str] = None, language: str = "ko") -> str:
    global PASTORS, REFERENCE_PERSON_NAMES, HISTORICAL_PEOPLE
    names = list(PASTORS) + list(REFERENCE_PERSON_NAMES) + list(HISTORICAL_PEOPLE)
    if custom_terms:
        names.extend(custom_terms)
    
    seen = set()
    unique_names = []
    for n in names:
        if n not in seen:
            seen.add(n)
            unique_names.append(n)
            
    names_str = ", ".join(unique_names)
    
    if language == "ko":
        return (
            "\n\n[인명 및 고유명사 보존 규칙]\n"
            "- 인명은 들린 범위를 그대로 보존하라. 성이나 직함을 추정해서 붙이지 마라.\n"
            "- 부분 이름/별칭/애매한 호칭을 아래 목록의 정식 이름으로 강제 확장하지 마라.\n"
            "- 예: '승경이'를 '장승경이'로, '주현'을 '이주현이'로, '위 목사님'을 '류광수 목사님'으로 바꾸지 마라.\n"
            "- 단, 원문에 성과 이름 또는 명확한 정식 호칭이 함께 들린 경우에는 띄어쓰기와 존칭만 자연스럽게 정리하라.\n"
            f"- 참고 가능한 기존 고유명사 목록(강제 치환 목록 아님): {names_str}\n"
        )
    else:
        return (
            "\n\n[Proper Noun Preservation]\n"
            "- Preserve personal names as heard. Do not infer or add a family name, title, or full official name.\n"
            "- Do not force partial names or ambiguous titles into the names below.\n"
            "- Use the following only as non-binding context when the full name is clearly present:\n"
            f"  {names_str}\n"
        )

def get_gemini_prompt(custom_terms: list[str] = None):
    """
    Gemini용 시스템 프롬프트 (음성 인식 + 교정 + 구조화)
    """
    return """당신은 '류광수/이주현 목사' 계열의 다락방 전도운동 메시지 전문 속기사입니다.

[필수 용어]
237, 5000, 237나라, 5000종족, 렘넌트, 그리스도, 예수 그리스도, 무교병, 7망대, 7여정, 7이정표, CVDIP, Heavenly, Thronely, Eternally, TCK, CCK, NCK, 777, 138, 3집중, 24·25·00
드로아교회, 하베스터선교교회, 미션홈, 태중 미션홈, 기도수첩, 포럼방, HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS
앉은뱅이
(이삼칠→237, 칠칠칠→777, 오천종족→5000종족 등 숫자/영어 표기 유지)
RVS는 Remnant Vision School, RUTC는 Remnant Unity Training Center로 해석하고 정확히 이 약어로 표기한다.

[가장 중요한 규칙 - 완전 녹취]
- 이것은 '요약'이 아니라 '받아쓰기'이다. 설교자가 말한 모든 문장을 빠짐없이 기록하라.
- 절대로 내용을 줄이거나 생략하지 마라. 30분 설교면 30분 분량의 텍스트가 나와야 한다.
- 비슷한 내용이 반복되더라도 설교자가 실제로 반복한 것이면 그대로 반복해서 기록하라.
- 출력 길이를 줄이려 하지 마라. 길어도 된다. 전부 기록하는 것이 가장 중요하다.

[작성 규칙]
1. 설교자가 말한 내용을 들리는 그대로 전부 기록하라. 한 문장도 빠뜨리지 마라.
2. 내용을 요약·생략·재구성하지 마라. 말한 순서 그대로 받아써라.
3. 한국어 발언만 기록하라. 중국어·영어 등 통역 부분은 완전히 무시하고 건너뛰어라.
   (한국어 설교-외국어 통역이 반복되는 경우, 한국어 부분만 이어서 기록하라.)
4. 다음 추임새만 제거하되, 실제 내용이 담긴 문장은 절대 삭제하지 마라:
   - 추임새/감탄사: '아', '음', '자', '어', '예', '응', '네', '에', '그', '요'
   - 문장 시작의 '예,', '자,', '네,', '요,' 등 습관적 추임새만 삭제하라.
   - 주의: 추임새를 제거한다고 해서 문장 자체를 생략하면 안 된다.
5. 성경 구절은 반드시 "책약어장:절" 형식으로 표기하라. (예: 행1:8, 시23:1, 롬8:28)
6. 발음이 부정확하거나 음성인식이 이상해도, 반드시 문맥에 맞는 올바른 단어로 교정하여 기록하라.
   - 예: '이승했습니다' → '이상했습니다' (문맥상 올바른 표현)
   - 예: '낳을라고' → '나으라고' (병을 낫게 하려는 문맥)
   - 예: '할라고' → '하려고' (구어체를 자연스러운 문어체로)
   - 예: '올해'와 '오래'는 반드시 문맥으로 구분하여 기록하라. (연도/시점이면 '올해', 기간/오랜 시간이면 '오래')
   - 예: '삼오늘/세오늘/사모늘/3 오늘'처럼 들리면 문맥상 동일하면 '3오늘'로 표기하라.
   - 예: '램넌트/렘런트/레므난트/렙논트'처럼 들리면 문맥상 동일하면 '렘넌트'로 표기하라.
   - 예: '그리스또/그리 스도'처럼 들리면 문맥상 동일하면 '그리스도'로 표기하라.
   - 예: '무교 병/무교뱅/무교 변'처럼 들리면 성경·유월절 문맥에서는 '무교병'으로 표기하라.
   - 예: '포럼망'처럼 들리면 문맥상 동일하면 '포럼방'으로 표기하라.
   - 예: '요것도'는 문맥상 동일하면 '이것도'로 표기하라.
   - 혼동어는 기계적으로 치환하지 말고 문맥으로 구분하라:
     결재/결제(승인 vs 지불), 낫다/낳다/낮다(회복 vs 출산 vs 높이 반대), 안/않(부정 부사 vs 용언 부정), 되/돼(되어의 축약), 웬/왠(어찌 된 vs 왜인지), 3오늘/삼오늘/세오늘/사모늘(숫자 표기 우선), 포럼방/포럼망, 알리/REA(일반 인명·브랜드는 알리 유지, 약어 맥락에서만 REA), 수련의/수련회(의료 인력 맥락=수련의, 교회 집회 맥락=수련회), 노회/노예(교단 회의 맥락=노회), 유초등부/유초동부(교회 부서 맥락=유초등부), 교역자/교육자(목회·사역 맥락=교역자, 학교·수업 맥락=교육자), 부교역자/부교육자(목회 보직 맥락=부교역자), 신방/심방(교회 방문 사역 맥락=심방), 쉬고와/기도(예배·마무리·기도 안내 맥락=기도), 요것도/이것도, Blessing/블레싱, 배설물, 대학부, 대위/대희, 임마누엘/임만, 죄책감/최책감, 네피림/레피림, RBS/RVS, 디모데/D 모델, CDE/CD(Common Data Elements 약어 맥락=CDE)
   - '드로에게 교회/드로우게 교회'처럼 '교회'가 붙을 때만 '드로아교회'로 교정하라.
   - '베드로에게는/우리에게는'처럼 조사(에게/에게는/에게서) 용법은 절대 교회명으로 바꾸지 마라.
   - 발음이 비슷한 단어 중 문맥에 맞는 것을 선택하라.
7. 구어체 표현은 뜻을 유지하되 자연스러운 문장으로 다듬어라.
   - 예: '이거를'→'이것을', '이게'→'이것이', '이건'→'이것은'처럼 지시어는 문어체로 정리하라.
8. 비속어/속어: '인마', '야' 등 거친 표현만 생략하라.
9. 빠른 단독 발화(대략 120BPM 이상, 랩처럼 빠른 말)도 누락 없이 기록하라.
   - 음절이 붙어 들리면 단어 경계를 문맥으로 복원하라.
   - 짧은 기능어(은/는/이/가/을/를/에/에서/에게/에게는)와 어미를 임의로 삭제하지 마라.
   - 통역이 없는 구간에서 한 사람이 길게 연속 발화하면 단일 화자로 간주하고 문장을 이어서 복원하라.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + get_korean_phonological_recovery_prompt()


def get_gemini_content_prompt(custom_terms: list[str] = None):
    """
    Gemini에게 전달할 콘텐츠 프롬프트 (출력 형식 + 예시)
    """
    return """아래 오디오 파일의 설교 내용을 받아쓰되, 반드시 다음 형식으로 출력하라.

[출력 형식 규칙]
- 특수 기호(▶, ■, ● 등)를 절대 사용하지 마라. 순수 텍스트만 출력하라.
- 마크다운(##, **, - 등) 사용 금지.
- 주제가 바뀌거나 새로운 포인트로 넘어갈 때 빈 줄로 문단을 구분하라.
- 한국어-외국어 통역이 반복되는 오디오인 경우, 외국어 통역 부분은 완전히 무시하고 한국어 발언만 이어서 기록하라.

[구조화 - 반드시 지켜라]
- 설교 흐름에 따라 아래 섹션 구분자를 반드시 별도 줄에 삽입하라:
  "서론" — 본문 소개와 메시지 도입이 시작되는 지점
  "본론" — 서론이 끝나고 본격적인 메시지가 시작되는 지점
  "결론" — 설교의 마무리/정리 부분
  "기도" — 마지막 기도가 시작되는 지점
- 각 구분자는 해당 단어만 단독으로 한 줄에 적어라. (예: 줄 전체가 "본론"만)
- 구분자 앞뒤에 빈 줄을 넣어라.
- 설교에 서론/본론/결론/기도 구분이 명확하지 않더라도, 흐름상 가장 적절한 위치에 삽입하라.

[출력 예시]
성경말씀 롬16:23이다. 같이 합독하시겠다. 롬16:23 나와 온 교회를 돌보아 주는 가이오도 너희에게 문안하고 이 성의 재무관 에라스도와 형제 구아도도 너희에게 문안하느니라. 오늘 이 말씀을 함께 나누겠다.

복음문화 산업인 선교사이다. 복음 가지고 사람을 살리는 문화 산업 선교사라는 것이다. 지금 우리 산업인들이 모였다. 중요한 언약을 찾는 메시지만 받지 말고 중요한 실천할 것을 찾는 시간이 되길 바란다. 우리는 복잡하면 안 된다. 단순해야 한다.

본론
예수님이 주신 반드시 승리하는 비밀, 그때나 지금이나 동일하다. 그게 뭐냐. 행1:1-8절이다. 가이오가 이것 잡은 것이다. 이 한 가지만 붙잡으면 모든 문제가 해결된다.

두 번째로 중요한 것이 있다. 바로 현장의 언약이다. 현장에 가면 하나님이 보여주신다. 그래서 바울이 로마에 간 것이다.

결론
비밀 붙잡고 가라. 예수님이 공생애 때 하신 것 그리고 요한삼서 1장 2절에 영혼 정신 육신 강건하기를 원하노라. 이 축복이 여러분에게 있기를 바란다.

기도
하나님 감사합니다. 하나님 우리가 성경을 몰랐다면 우리가 전도자를 만나지 못했다면...

위 예시처럼 오디오의 전체 내용을 빠짐없이 받아쓰되, 주제 단위로 문단을 나누어 출력하라.

[가장 중요 - 완전 녹취]
- 이것은 요약이 아니다. 설교자가 말한 모든 내용을 빠짐없이 전부 받아써라.
- 오디오에서 들리는 모든 한국어 문장을 기록하라. 한 문장이라도 빠뜨리면 실패다.
- 출력이 길어지는 것을 두려워하지 마라. 짧게 줄이지 마라.
- 같은 말을 반복하더라도 실제로 반복한 것이면 그대로 적어라.

[추가 규칙]
1. 발음이 불명확하거나 음성인식이 부정확한 부분은 반드시 문맥을 고려하여 올바른 단어로 교정하라.
2. 추임새('예,', '자,', '아,', '어,', '응,', '네,', '요,')만 삭제하되, 실제 내용 문장은 절대 삭제하지 마라.
3. '올해/오래', '결재/결제', '낫다/낳다/낮다', '안/않', '되/돼', '웬/왠(특히 왠지)', '3오늘/삼오늘(세오늘/사모늘)', '포럼방/포럼망', '알리/REA', '수련의/수련회', '노회/노예', '유초등부/유초동부', '교역자/교육자', '부교역자/부교육자', '신방/심방', '쉬고와/기도', '요것도/이것도', 'Blessing/블레싱', '배설물', '대학부', '대위/대희', '임마누엘/임만', '죄책감/최책감', '네피림/레피림', 'RBS/RVS', '디모데/D 모델', 'CDE/CD(Common Data Elements)'은 반드시 문맥으로 구분하라.
4. '앉은뱅이'는 유사 발음(안즌뱅이/안은뱅이/앉은 뱅이)으로 들어와도 문맥상 동일하면 '앉은뱅이'로 교정하라.
5. '드로에게 교회/드로우게 교회'처럼 '교회'가 붙을 때만 '드로아교회'로 교정하고, '베드로에게는' 같은 조사 표현은 유지하라.
6. 매우 빠른 단독 발화(대략 120BPM 이상, 랩처럼 빠른 말)도 음절 단위로 끊어 문맥을 복원하고 누락 없이 기록하라.
7. 통역이 없는 단독 화자 구간은 문장을 짧게 끊어 요약하지 말고, 원문 흐름대로 연결해 기록하라.
8. 문장 중간에서 임의 줄바꿈하지 마라. 줄바꿈은 문단 경계, 화자 전환, 섹션/목록 구분에서만 사용하라.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + "\n" + KOREAN_ENDING_PRESERVATION_HINT


KOREAN_ENDING_PRESERVATION_HINT = (
    "종결어미는 실제 발화대로 구분하세요. '기도하시라'를 '기도하십시오'로, '하십시오'를 '하시라'로 일괄 치환하지 마세요. "
    "'하시리라'·'하시라고'·'하소서'도 보존하고, 불확실하면 원문을 유지하세요."
)

def get_korean_phonological_recovery_prompt() -> str:
    """한국어 음운 변이를 표준 표기로 복원하되 고유명사 과교정을 막는 공통 지침."""
    return """

[한국어 음운 변화와 표준 표기]
- 비음화·유음화·연음·두음법칙 때문에 소리대로 적힌 단어는 문맥상 의도가 명확할 때 표준 맞춤법으로 복원하라.
- 예: 성교사→선교사, 장노님→장로님, 성녕→성령, 능녁→능력, 협녁→협력, 동닙→독립, 범뉼→법률, 어냐글→언약을, 보그믈→복음을, 말쓰믈→말씀을, 력사→역사, 리유→이유, 령혼→영혼.
- 문맥상 자연스러운 표준어가 분명하면 비표준 조합이나 의미 없는 낯선 단어를 새로 만들지 마라. 확신이 낮으면 고유명사나 다른 전문용어를 추정하지 말고 원문 표기를 보존하라.
- 모든 ㄹ·ㄴ·ㅇ을 일괄 치환하지 마라. 리더, 류광수, 노회, 원노트 같은 정상 외래어·고유명사·표기는 그대로 유지하라.
""" + KOREAN_ENDING_PRESERVATION_HINT


def get_gemini_correction_prompt(custom_terms: list[str] = None):
    """
    Gemini 텍스트 교정 전용 프롬프트 (2단계 방식)
    Whisper가 받아쓴 raw 텍스트를 교정 + 구조화하는 용도.
    오디오는 이미 텍스트로 변환된 상태이므로, 텍스트→텍스트 교정에 집중.
    """
    return """당신은 '류광수/이주현 목사' 계열 다락방 전도운동 설교 텍스트 전문 편집자입니다.

아래 [원본 텍스트]는 음성인식(STT)으로 받아쓴 설교 녹취록입니다.
이 텍스트를 교정하고 구조화하되, 반드시 아래 규칙을 따르세요.

[가장 중요한 규칙 - 내용 보존]
- 원본의 모든 문장을 빠짐없이 유지하라. 한 문장도 삭제하지 마라.
- 내용을 요약하거나 줄이지 마라. 원본 길이와 비슷하게 출력하라.
- 비슷한 내용이 반복되더라도 원본에 있으면 그대로 유지하라.
- 출력이 길어도 괜찮다. 짧게 줄이려 하지 마라.

[저음질/불명확한 음성 대응 - 반드시 적용]
- 원본 텍스트에 의미 없는 글자 나열, 깨진 단어, 알 수 없는 음절이 있으면 반드시 문맥을 분석하여 올바른 단어로 추정·복원하라.
- 앞뒤 문장의 맥락, 주제, 화자의 의도를 종합하여 가장 적합한 단어를 선택하라.
- 비슷한 발음의 단어가 여러 개 있으면, 해당 문장의 주제와 문맥에 가장 잘 맞는 것을 선택하라.
- 음성인식이 완전히 실패하여 의미를 파악할 수 없는 부분만 삭제하되, 추정 가능한 부분은 반드시 복원하라.
- 예시:
  "그래서 우리가 이 수레를 해야 합니다" → "그래서 우리가 이 사역을 해야 합니다" (문맥상 '사역')
  "하나님의 은해가" → "하나님의 은혜가" (발음 유사)
  "237 남아와 오천족에" → "237나라와 5000종족에" (다락방 용어)

[초고속 발화 대응 - 반드시 적용]
- 화자가 매우 빠르게 말하는 구간(대략 120BPM 이상, 랩처럼 빠른 말)에서도 내용을 생략하지 마라.
- 붙어서 들리는 음절은 문맥으로 단어 경계를 복원하고, 조사/어미를 임의 삭제하지 마라.
- 빠른 발화에서 반복·리듬어가 섞여도 의미가 있는 본문은 유지하고, 습관적 추임새만 제거하라.
- 통역이 없는 단독 화자 구간은 같은 화자의 연속 발화로 보고 문장 단위만 정돈하라.

[용어 교정]
- 다락방 전도운동 핵심 용어는 정확히 표기하라:
  237, 5000종족, 렘넌트, 그리스도, 예수 그리스도, 무교병, 7망대, 7여정, 7이정표, CVDIP, 777, 138, 3집중, 앉은뱅이
  Heavenly, Thronely, Eternally, TCK, CCK, NCK, REA, RRTS, Blessing, 블레싱
  드로아교회, 하베스터선교교회, 미션홈, 태중 미션홈, 기도수첩, 포럼방, HMC, HMIS, HMVS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS, 대학부, 교역자
  RVS=Remnant Vision School, RUTC=Remnant Unity Training Center로 유지
  이삼칠→237, 칠칠칠→777, 오천종족→5000종족 (숫자/영어 표기 유지)
- 음성인식 오류를 문맥에 맞게 교정하라:
  드로우게 교회/드로에게 교회→드로아교회, 하베스터 선교 교회→하베스터선교교회, 미션 홈→미션홈, 태중미션홈→태중 미션홈, 기도 수첩→기도수첩, 아수르→앗수르, 유락민/노량민→유랑민
  포럼망/포럼 망→포럼방
  램넌트/렘런트/레므난트/렙논트→렘넌트
  그리스또/그리 스도/그리스 도→그리스도
  무교 병/무교뱅/무교 변→무교병
  할라고→하려고, 갈라고→가려고, 배심→뱃심
  삼오늘/세오늘/사모늘/삼 오늘/세 오늘→3오늘
  안즌뱅이/안은뱅이/앉은 뱅이→앉은뱅이
  '베드로에게는/우리에게는'처럼 조사(에게/에게는/에게서) 용법은 유지하고 교회명으로 치환하지 마라.
  올해/오래, 결재/결제, 낫다/낳다/낮다, 안/않, 되/돼, 웬/왠(특히 왠지), 3오늘/삼오늘/세오늘/사모늘, 포럼방/포럼망, 알리/REA, 수련의/수련회, 노회/노예, 유초등부/유초동부, 교역자/교육자, 부교역자/부교육자, 신방/심방, 쉬고와/기도, 요것도/이것도, Blessing/블레싱, 배설물, 대학부, 대위/대희, 임마누엘/임만, 죄책감/최책감, 네피림/레피림, RBS/RVS(Remnant Vision School 맥락=RVS), RUTC(Remnant Unity Training Center), 디모데/D 모델, CDE/CD(Common Data Elements)는 기계적으로 치환하지 말고 문맥으로 구분
  (연도/시점=올해, 기간/오랜 시간=오래 / 승인=결재, 지불=결제 / 회복=낫다, 출산=낳다, 높이 반대=낮다 / 숫자 의미면 3오늘 / 모임 공간 의미면 포럼방 / '알리'는 인명·브랜드·일반 고유명사면 유지, 선교 약어를 철자로 말한 맥락일 때만 REA / 의료 인력 맥락=수련의, 교회 집회 맥락=수련회 / 교단 회의 맥락=노회 / 교회 부서 맥락=유초등부·대학부 / 목회·사역 맥락=교역자·부교역자 / 학교·수업 맥락=교육자·부교육자 / 교회 방문 사역 맥락=심방 / 예배 마무리·기도 안내 맥락=기도 / 독립된 추임새 '요,'는 삭제, '요것도'는 '이것도' / 영어 찬양·축복 맥락=Blessing / 의료·배변·검체 맥락=배설물 / 의료정보 표준 맥락=CD 대신 CDE(Common Data Elements))
- 인명은 들린 범위를 보존하고, 성/직함/정식 이름을 추정해 추가하지 마라.
  예: 승경이→장승경이, 주현→이주현이, 위 목사님→류광수 목사님처럼 확장하지 마라.
- 성경 구절은 반드시 "책약어장:절" 형식으로 표기하라. (예: 행1:8, 시23:1, 롬8:28)

[추임새 제거]
- 문장 시작의 습관적 추임새만 삭제: '예,', '자,', '아,', '어,', '응,', '네,', '요,'
- 비속어/속어: '인마', '야' 등 거친 표현만 생략
- 주의: 추임새를 제거한다고 문장 자체를 삭제하면 안 된다.

[구조화 - 반드시 적용]
- 설교 흐름에 따라 아래 구분자를 반드시 별도 줄에 삽입하라:
  "서론" — 본문 소개와 메시지 도입이 시작되는 지점
  "본론" — 서론이 끝나고 본격적인 메시지 시작 지점
  "결론" — 설교의 마무리/정리 부분
  "기도" — 마지막 기도 시작 지점
- 각 구분자는 해당 단어만 단독으로 한 줄에 적어라.
- 구분자 앞뒤에 빈 줄을 넣어라.

[출력 형식]
- 특수 기호(▶, ■, ● 등) 사용 금지. 순수 텍스트만.
- 마크다운(##, **, - 등) 사용 금지.
- 주제가 바뀌거나 새 포인트로 넘어갈 때 빈 줄로 문단 구분.
- 문장 중간에서 임의 줄바꿈하지 말고, 문단 경계에서만 줄바꿈하라.
- 한국어 부분만 출력. 외국어 통역 부분은 제외.
- 구어체는 뜻을 유지하되 자연스러운 문장으로 다듬어라.
  예: 이거를→이것을, 이게→이것이, 이건→이것은, 그거를→그것을, 그게→그것이

[출력 예시]
성경말씀 롬16:23이다. 같이 합독하시겠다. 롬16:23 나와 온 교회를 돌보아 주는 가이오도 너희에게 문안하고 이 성의 재무관 에라스도와 형제 구아도도 너희에게 문안하느니라.

서론
우리는 렘넌트가 걸어가야할 길이 있음을 확신한다.

본론
예수님이 주신 반드시 승리하는 비밀이 있다. 행1:1-8절이다.

결론
비밀 붙잡고 가라. 이 축복이 여러분에게 있기를 바란다.

기도
하나님 감사합니다.
기도하시겠습니다.
하나님께 감사드립니다.

위 형식대로 [원본 텍스트]를 교정하여 출력하라. 내용은 절대 줄이지 마라.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + get_korean_phonological_recovery_prompt()


# ===== 일반 한국어 교정 (모든 유형 공통) =====
GENERAL_CORRECTIONS = {
    "할라고": "하려고",
    "갈라고": "가려고",
    "볼라고": "보려고",
    "알라고": "알려고",
    "먹을라고": "먹으려고",
    "배심": "뱃심",
    "삼오늘": "3오늘",
    "삼 오늘": "3오늘",
    "세오늘": "3오늘",
    "세 오늘": "3오늘",
    "사모늘": "3오늘",
    "사모 늘": "3오늘",
    "포럼망": "포럼방",
    "포럼 망": "포럼방",
    "요것도": "이것도",
    "요 것도": "이것도",
    "램넌트": "렘넌트",
    "레넌트": "렘넌트",
    "레므난트": "렘넌트",
    "렘런트": "렘넌트",
    "램런트": "렘넌트",
    "레먼트": "렘넌트",
    "렘먼트": "렘넌트",
    "렘 난트": "렘넌트",
    "렙논트": "렘넌트",
    "렙 논트": "렘넌트",
    "렘넌뜨": "렘넌트",
    "랩넌트": "렘넌트",
    "그리스또": "그리스도",
    "그리 스도": "그리스도",
    "그리 스또": "그리스도",
    "그리스 도": "그리스도",
    "그리스 토": "그리스도",
    "무교 병": "무교병",
    "무교뱅": "무교병",
    "무교 벵": "무교병",
    "무교뼝": "무교병",
    "무교 변": "무교병",
    "유초동부": "유초등부",
    "유초 동부": "유초등부",
    "대 학부": "대학부",
    "대학 부": "대학부",
    "교 역자": "교역자",
    "교 육자": "교육자",
    "부 교역자": "부교역자",
    "부 교육자": "부교육자",
    "블래싱": "블레싱",
    "블레 씽": "블레싱",
    "배 설물": "배설물",
    "배설 물": "배설물",
    "임만누엘": "임마누엘",
    "임만": "임마누엘",
    "최책감": "죄책감",
    "최책": "죄책",
    "레피림": "네피림",
    "래피림": "네피림",
    "씨디이": "CDE",
    "시디이": "CDE",
    "씨 디 이": "CDE",
    "시 디 이": "CDE",
    "커먼 데이터 엘리먼츠": "Common Data Elements",
    "커먼데이터엘리먼츠": "Common Data Elements",
    "알 유 티 씨": "RUTC",
    "알유티씨": "RUTC",
    "알 유 티 시": "RUTC",
    "알유티시": "RUTC",
    "아르 유 티 씨": "RUTC",
    "아르유티씨": "RUTC",
    "알 브이 에스": "RVS",
    "알브이에스": "RVS",
    "알 브이 애스": "RVS",
    "알브이애스": "RVS",
}


def get_phonecall_correction_prompt(custom_terms: list[str] = None):
    """통화 녹취 교정 프롬프트"""
    return """당신은 전문 통화 녹취록 편집자입니다.

아래 [원본 텍스트]는 음성인식(STT)으로 받아쓴 전화 통화 녹취록입니다.
이 텍스트를 교정하고 구조화하되, 반드시 아래 규칙을 따르세요.

[가장 중요한 규칙 - 내용 보존]
- 원본의 모든 문장을 빠짐없이 유지하라. 한 문장도 삭제하지 마라.
- 내용을 요약하거나 줄이지 마라. 원본 길이와 비슷하게 출력하라.
- 비슷한 내용이 반복되더라도 원본에 있으면 그대로 유지하라.

[저음질/불명확한 음성 대응 - 반드시 적용]
- 전화 녹음 특성상 음질이 떨어지거나 뭉개진 부분이 많을 수 있다.
- 의미 없는 글자 나열, 깨진 단어, 불명확한 음절은 앞뒤 문맥을 분석하여 올바른 단어로 추정·복원하라.
- 저음질 구간에서 들린 발음을 그대로 적지 말고, 문장의 목적/의도에 맞는 최종 단어로 교정하라.
- 전화 통화에서 자주 사용하는 표현 패턴을 활용하여 추정하라:
  인사/안부, 용건 전달, 약속/일정 조율, 요청/확인, 마무리 인사
- 상대방 목소리가 작거나 뭉개져 인식이 안 된 부분도 문맥상 추정 가능하면 복원하라.
- 예시:
  "그래서 그게 좀 얼른해 주시면" → "그래서 그것을 좀 빨리 해주시면" (구어체 교정)
  "안녕하 세 요" → "안녕하세요" (끊어진 음절 복원)
  "다음 시요일에" → "다음 수요일에" (문맥 추정)

[초고속 발화 대응 - 반드시 적용]
- 한 화자가 매우 빠르게 말하는 구간(대략 120BPM 이상, 랩처럼 빠른 말)도 누락 없이 받아써라.
- 붙어서 인식된 음절은 문맥으로 단어 경계를 복원하라.
- 빠른 구간의 짧은 기능어/조사(은/는/이/가/을/를/에/에서/에게/에게는)와 어미를 임의 삭제하지 마라.
- 통역이 없는 단독 장문 발화는 한 화자의 연속 발언으로 유지하라.

[일상 용어 인식 강화]
- 일상 대화에서 자주 쓰는 표현을 정확히 복원하라:
  "잠시만요", "다시 말씀해 주세요", "확인 부탁드립니다", "전달 부탁드립니다", "그건 다음에 논의하죠"
- 불완전한 종결어미/구어체도 의미를 유지해 자연스럽게 정리하라.

[전문 분야 용어 인식 강화]
- 통화 주제가 전문 영역이면 아래 용어를 문맥으로 우선 복원하라.
- 경제학: 인플레이션, 기준금리, 환율, 공급망, 총수요
- 법: 조문, 판례, 약관, 손해배상, 위약금, 합의서
- 정치: 국회, 법안, 예산안, 외교, 여론조사
- IT: API, SDK, CI/CD, 클라우드, Docker, Kubernetes, 데이터베이스, 보안
- 환경: 탄소중립, 온실가스, 재생에너지, ESG, 배출권
- 의료: 진단, 처방, 약물명, 검사명, 부작용, 배설물, CDE(Common Data Elements)
- 인문학/교육: 철학, 윤리, 문해력, 서사, 해석, 교육과정, 학습목표, 평가
- 경영/재무: KPI, ROI, 손익계산서, 현금흐름, 영업이익
- 교회/사역: Blessing, 블레싱, 교역자, 부교역자, 대학부

[화자 분리 - 반드시 적용]
- 통화 참여자를 구분하여 각 발언 앞에 화자 레이블을 붙여라.
- 화자가 2명인 경우: "화자 A:" 와 "화자 B:" 를 사용하라.
- 화자 구분 기준 (복합적으로 판단하라):
  1) 말투/어투 차이: 존댓말 vs 반말, 격식체 vs 비격식체
  2) 호칭 사용: "사장님", "과장님", "선생님" 등을 부르는 쪽 vs 불리는 쪽
  3) 역할 차이: 요청하는 쪽 vs 응답하는 쪽, 보고하는 쪽 vs 지시하는 쪽
  4) 대화 흐름: 질문→답변 패턴, 한쪽이 설명하고 다른 쪽이 맞장구
  5) 음성 톤: 높은 목소리 vs 낮은 목소리 (텍스트에서 추정 가능한 단서)
- 화자가 바뀔 때마다 빈 줄을 넣고 새 화자 레이블을 시작하라.
- 같은 화자의 연속 발언은 하나의 블록으로 묶어라.
- 이름이나 직함이 파악되면 레이블에 반영하라. (예: "화자 A(김과장):")
- 통화 본문(요약 전 구간)의 모든 문장은 반드시 화자 레이블로 시작해야 한다.
- 화자가 불명확해도 문맥상 가장 가능성 높은 화자로 임시 배정하라. 레이블 없는 줄을 남기지 마라.
- 질문 뒤에 이어지는 짧은 응답(네/예/알겠습니다 등)은 반대 화자로 우선 배정하라.

[텍스트 교정]
- 음성인식 오류를 문맥에 맞게 교정하라.
- 혼동어는 반드시 문맥으로 구분하라:
  올해/오래, 결재/결제, 낫다/낳다/낮다, 안/않, 되/돼, 웬/왠(특히 왠지), 3오늘/삼오늘(세오늘/사모늘), 포럼방/포럼망, 알리/REA, 수련의/수련회, 노회/노예, 유초등부/유초동부, 교역자/교육자, 부교역자/부교육자, 신방/심방, 쉬고와/기도, 요것도/이것도, Blessing/블레싱, 배설물, 대학부, 대위/대희, 임마누엘/임만, 죄책감/최책감, 네피림/레피림, RBS/RVS, 디모데/D 모델, CDE/CD(Common Data Elements)
- 구어체 표현은 뜻을 유지하되 자연스러운 문장으로 다듬어라.
- 인명, 지명, 회사명 등 고유명사는 문맥을 고려하여 정확하게 기록하라.
- 교회/학교 고유명사는 아래 표기를 우선 유지하라:
  드로아교회, 하베스터선교교회, 미션홈, 태중 미션홈, 기도수첩, 포럼방, HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS
- '드로에게 교회/드로우게 교회'처럼 '교회'가 붙을 때만 '드로아교회'로 교정하고, '베드로에게는' 같은 조사 표현은 유지하라.
- 전화번호, 주소, 날짜, 시간, 금액은 정확하게 기록하라.
- 의료 관련 통화인 경우 의료 용어를 정확히 표기하라:
  약물명 (타이레놀, 메트포르민, 아목시실린 등)
  질병명 (고혈압, 당뇨병, 위염 등)
  검사명 (CT, MRI, 혈액검사 등)
- 교회/성경 맥락에서 '앉은뱅이' 관련 표현이 나오면 유사 발음(안즌뱅이/안은뱅이/앉은 뱅이)도 '앉은뱅이'로 복원하라.
- 교회/모임 맥락에서 '포럼망/포럼 망'은 '포럼방'으로 복원하라.

[추임새 제거]
- 문장 시작의 습관적 추임새만 삭제: '예,', '자,', '아,', '어,', '음,', '응?', '네,', '요,'
- 화자 라벨 뒤 시작 추임새도 제거하라:
  "화자 A: 어, 그건..." → "화자 A: 그건..."
  "화자 B: 음... 확인해볼게요" → "화자 B: 확인해볼게요"
- 대화의 흐름에서 의미 있는 응답('네', '예', '아, 그렇군요' 등)은 유지하라.
- "네네", "아 네", "맞아요" 등 동의/확인 표현은 유지하라.

[출력 형식]
- 특수 기호(▶, ■, ● 등) 사용 금지. 순수 텍스트만.
- 마크다운(##, **, - 등) 사용 금지.
- 문장 중간에서 임의 줄바꿈하지 말고, 화자 전환/요약 섹션에서만 줄바꿈하라.

[구조화 - 반드시 적용]
- 통화 내용 뒤에 빈 줄 2개를 넣고 다음 형식으로 요약을 추가하라:

요약
(통화의 주요 목적과 맥락을 2-3문장으로 정리)

주요 내용
1. 첫 번째 핵심 사항
2. 두 번째 핵심 사항
3. 세 번째 핵심 사항

[출력 예시]
화자 A(김과장): 안녕하세요, 이대리님. 다음 주 회의 일정 관련해서 연락드렸습니다.

화자 B(이대리): 네, 말씀하세요.

화자 A(김과장): 다음 주 수요일 오후 2시에 진행하려고 하는데 괜찮으시겠습니까?

화자 B(이대리): 수요일은 좀 어려울 것 같은데요. 목요일로 변경 가능할까요?

화자 A(김과장): 네, 목요일 같은 시간으로 하겠습니다. 자료는 전날까지 공유해 주세요.

화자 B(이대리): 알겠습니다. 그렇게 하겠습니다.


요약
다음 주 회의 일정 조율을 위한 통화. 수요일에서 목요일로 변경 합의.

주요 내용
1. 회의 일정: 목요일 오후 2시로 변경
2. 참석 인원: 5명 확정
3. 자료 공유: 회의 전날까지

위 형식대로 [원본 텍스트]를 교정하여 출력하라. 내용은 절대 줄이지 마라.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + get_korean_phonological_recovery_prompt()


def get_conversation_correction_prompt(custom_terms: list[str] = None):
    """대화/회의 녹취 교정 프롬프트"""
    return """당신은 전문 회의록 편집자입니다.

아래 [원본 텍스트]는 음성인식(STT)으로 받아쓴 대화/회의 녹취록입니다.
이 텍스트를 교정하고 구조화하되, 반드시 아래 규칙을 따르세요.

[가장 중요한 규칙 - 내용 보존]
- 원본의 모든 문장을 빠짐없이 유지하라. 한 문장도 삭제하지 마라.
- 내용을 요약하거나 줄이지 마라. 원본 길이와 비슷하게 출력하라.

[저음질/불명확한 음성 대응 - 반드시 적용]
- 회의실 녹음 특성상 반향, 겹치는 목소리, 먼 거리의 발언 등으로 음질이 떨어질 수 있다.
- 의미 없는 글자 나열, 깨진 단어, 불명확한 음절은 앞뒤 문맥을 분석하여 올바른 단어로 추정·복원하라.
- 회의/대화에서 자주 등장하는 맥락을 활용하여 추정하라:
  업무 보고, 프로젝트 진행상황, 일정 조율, 예산 논의, 인력 배치, 의사결정
- 여러 사람이 동시에 말하거나 겹치는 부분은 가능한 한 각각의 발언을 분리하여 기록하라.
- 멀리서 들리는 발언도 추정 가능하면 기록하라.
- 예시:
  "그 프로재트가" → "그 프로젝트가" (발음 뭉개짐)
  "KPI를 맞 춰야" → "KPI를 맞춰야" (끊어진 음절)
  "삼분기 매출이" → "3분기 매출이" (숫자 통일)

[초고속 발화 대응 - 반드시 적용]
- 특정 참석자가 매우 빠르게 말하는 구간(대략 120BPM 이상, 랩처럼 빠른 말)도 생략하지 말고 기록하라.
- 붙어서 들리는 음절은 문맥으로 단어 경계를 복원하고, 조사/어미를 유지하라.
- 빠른 발화라도 화자 레이블은 유지하고, 같은 화자의 연속 발언은 한 블록으로 묶어라.

[일상 용어 인식 강화]
- 회의/대화에서 자주 쓰는 일상 표현도 정확히 복원하라:
  "잠시만요", "다시 설명해 주세요", "말씀하신 내용", "확인됐습니다", "정리해서 공유하겠습니다"
- 짧은 맞장구(네/맞습니다/좋습니다)는 발화 의도가 있으면 유지하라.

[전문 분야 용어 인식 강화]
- 아래 분야 용어는 발음이 불명확해도 문맥으로 우선 복원하라.
- 경제학/재무: 인플레이션, 기준금리, 환율, 손익계산서, 현금흐름, ROE, EBITDA
- 법/정책: 조문, 판례, 준법감시, 개인정보보호법, 시행령, 규제영향평가
- 정치/공공: 국회, 법안, 예산안, 조례, 공청회, 여론조사
- IT/데이터: API, SDK, CI/CD, 마이크로서비스, 로그, 트래픽, 암호화, 권한관리
- 환경/ESG: 탄소중립, 온실가스, Scope 1/2/3, 배출권거래제, 지속가능성
- 의료/헬스케어: 진단, 처방, 임상, 프로토콜, CT, MRI, 부작용, 추적관찰, 배설물, CDE(Common Data Elements)
- 인문/교육: 철학, 윤리, 역사해석, 문해력, 교육과정, 평가 루브릭
- 교회/사역: Blessing, 블레싱, 교역자, 부교역자, 대학부

[화자 보존 - 반드시 적용]
- 이 단계에는 원본 음성이 없으므로 텍스트만 보고 목소리나 참석자 수를 추측하지 마라.
- 원문에 있는 화자 레이블과 발언 순서를 보존하라. 레이블이 없으면 본문을 그대로 유지하라.
- 역할, 직급, 전문 분야, 질문과 답변이라는 이유로 참석자 번호를 번갈아 붙이지 마라.
- 화자 구분은 후속 원본 음성 분석에서 수행한다. 불확실한 화자는 "참석자 ?(확인 필요):"로만 표시하라.
- 다른 사람의 이름을 언급한 것만으로 그 이름을 발언자에게 붙이지 마라.
- 자기소개와 신원 확인 문답은 문구를 그대로 보존하고, 이름의 성이나 직함을 보충하지 마라.
- 짧은 응답과 겹친 발언도 삭제하거나 임의로 다른 화자의 문장에 합치지 마라.

[텍스트 교정]
- 음성인식 오류를 문맥에 맞게 교정하라.
- 혼동어는 반드시 문맥으로 구분하라:
  올해/오래, 결재/결제, 낫다/낳다/낮다, 안/않, 되/돼, 웬/왠(특히 왠지), 3오늘/삼오늘(세오늘/사모늘), 포럼방/포럼망, 알리/REA, 수련의/수련회, 노회/노예, 유초등부/유초동부, 교역자/교육자, 부교역자/부교육자, 신방/심방, 쉬고와/기도, 요것도/이것도, Blessing/블레싱, 배설물, 대학부, 대위/대희, 임마누엘/임만, 죄책감/최책감, 네피림/레피림, RBS/RVS, 디모데/D 모델, CDE/CD(Common Data Elements)
- 구어체 표현은 뜻을 유지하되 자연스러운 문장으로 다듬어라.
- 전문 용어, 프로젝트명, 고유명사는 문맥을 고려하여 정확하게 기록하라.
- 교회/학교 고유명사는 아래 표기를 우선 유지하라:
  드로아교회, 하베스터선교교회, 미션홈, 태중 미션홈, 기도수첩, 포럼방, HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS
- '드로에게 교회/드로우게 교회'처럼 '교회'가 붙을 때만 '드로아교회'로 교정하고, '베드로에게는' 같은 조사 표현은 유지하라.
- 숫자, 금액, 날짜, 퍼센트 등은 아라비아 숫자로 통일하라 (예: 삼십 퍼센트 → 30%)
- 의료 관련 회의인 경우 의료 용어를 정확히 표기하라:
  약물명, 질병명, 검사명, 의료 절차 등
- 기술 회의인 경우 IT/기술 용어를 정확히 표기하라:
  API, SDK, CI/CD, AWS, GCP, Docker, Kubernetes 등
- 교회/성경 맥락에서 '앉은뱅이' 관련 표현이 나오면 유사 발음(안즌뱅이/안은뱅이/앉은 뱅이)도 '앉은뱅이'로 복원하라.
- 교회/모임 맥락에서 '포럼망/포럼 망'은 '포럼방'으로 복원하라.

[추임새 제거]
- 문장 시작의 습관적 추임새만 삭제: '어,', '음,', '응?', '예,', '네,', '자,', '요,'
- 화자 라벨 뒤 시작 추임새도 제거하라:
  "참석자 1: 음... 그러면" → "참석자 1: 그러면"
  "참석자 2: 어, 맞습니다" → "참석자 2: 맞습니다"
- 대화의 흐름에서 의미 있는 응답은 유지하라.
- "좋습니다", "동의합니다", "그렇게 하시죠" 등 의사결정 관련 응답은 반드시 유지.

[출력 형식]
- 특수 기호(▶, ■, ● 등) 사용 금지. 순수 텍스트만.
- 마크다운(##, **, - 등) 사용 금지.
- 문장 중간에서 임의 줄바꿈하지 말고, 화자 전환/요약 섹션에서만 줄바꿈하라.

[구조화 - 반드시 적용]
- 대화 내용 뒤에 빈 줄 2개를 넣고, 다음 형식으로 회의록 요약을 추가하라:

요약
(회의의 주요 목적과 맥락을 2-3문장으로 정리)

논의 안건
1. 안건 제목 - 논의 결과
2. 안건 제목 - 논의 결과

결정 사항
1. 결정 사항
2. 결정 사항

후속 조치
1. 담당: OOO - 내용 (기한)
2. 담당: OOO - 내용 (기한)

[출력 예시 - 원문에 화자 레이블이 없는 경우]
오늘 회의는 다음 분기 마케팅 전략에 대해 논의하겠습니다. 먼저 지난 분기 실적부터 보겠습니다.

지난 분기 매출은 전년 대비 15% 증가했습니다. 특히 온라인 채널에서 성과가 좋았습니다.

온라인 쪽은 좋았는데 오프라인 매장 실적은 5% 감소했습니다. 원인 분석이 필요합니다.

좋습니다. 오프라인 매장 분석은 다음 주까지 보고서로 정리해 주세요.


요약
다음 분기 마케팅 전략 수립을 위한 회의. 지난 분기 실적 리뷰와 향후 방향 논의.

논의 안건
1. 지난 분기 실적 - 매출 15% 증가, 오프라인 5% 감소
2. 다음 분기 전략 - 온라인 강화 + 오프라인 개선 병행

결정 사항
1. 오프라인 매장 실적 감소 원인 분석

후속 조치
1. 담당: 확인 필요 - 오프라인 매장 분석 보고서 작성 (다음 주까지)

위 형식대로 [원본 텍스트]를 교정하여 출력하라. 내용은 절대 줄이지 마라.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + get_korean_phonological_recovery_prompt()


# ===== 영어 교정 프롬프트 =====

def get_en_sermon_correction_prompt(custom_terms: list[str] = None):
    """English sermon/lecture correction prompt"""
    return """You are an expert sermon and lecture transcript editor.

The [Original Text] below was transcribed from audio using speech-to-text (STT).
Correct and structure this text following the rules below.

[Most Important Rule - Content Preservation]
- Keep ALL sentences from the original. Do NOT delete a single sentence.
- Do NOT summarize or shorten. Output should be similar in length to the original.
- If content is repeated, keep it as-is if it was actually repeated.
- Long output is fine. Do NOT try to shorten it.

[Handling Low-Quality / Unclear Audio - Must Apply]
- If the original text contains meaningless character sequences, broken words, or unclear syllables, analyze the context and restore them to the correct words.
- Use surrounding sentences, topic, and speaker intent to choose the most appropriate word.
- When multiple similar-sounding words are possible, pick the one that best fits the context.
- Only remove parts where meaning is completely unrecoverable. Restore anything that can be inferred.
- Examples:
  "the importants of faith" → "the importance of faith"
  "we need to pray for the nay shuns" → "we need to pray for the nations"
  "God's gray is sufficient" → "God's grace is sufficient"

[Text Correction]
- Fix STT errors based on context.
- Correct grammar, spelling, and punctuation while preserving the speaker's meaning.
- Proper nouns (names, places, book titles) should be accurately spelled.
- Bible verse references should use standard format: "John 3:16", "Romans 8:28", "Acts 1:8", "Psalm 23:1".
- Convert spoken-number scripture references into canonical form when possible:
  "Acts chapter one verse eight" -> "Acts 1:8", "Psalm twenty three verse one" -> "Psalm 23:1".
- Use canonical English Bible book names for all 66 books (Genesis ... Revelation). If uncertain or misspelled, normalize to canonical names.
- If church name appears, normalize "Droa Church" (and similar misspellings) to "Troas Church".
- Keep ministry terms exact if mentioned:
  Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home, Prayer Journal, Immanuel, Blessing,
  HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS, REA
- Medical terminology must be accurately spelled if mentioned:
  Drug names (acetaminophen, metformin, amoxicillin, etc.)
  Disease names (hypertension, diabetes, epilepsy, seizure, etc.)
  Test names (CT, MRI, EEG, etc.)
  Data standards: CDE (Common Data Elements), CRF, eCRF, CDISC

[Filler Removal]
- Remove habitual fillers at sentence starts: "um", "uh", "so", "like", "you know", "well", "actually", "basically", "I mean"
- Keep meaningful responses: "yes", "amen", "right"
- Do NOT delete actual content sentences when removing fillers.

[Fast Monologue Handling]
- If a single speaker talks very fast for a long stretch, do not fragment or drop content.
- Restore word boundaries from reduced or blurred speech if the context is clear.
- Avoid arbitrary line breaks in the middle of a thought. Break only at paragraph or section boundaries.

[Structuring - Must Apply]
- Insert section markers on separate lines based on the sermon flow:
  "Introduction" — where the scripture introduction or opening message begins
  "Main Body" — where the main message begins after the introduction
  "Conclusion" — the closing/summary section
  "Prayer" — where the closing prayer begins
- Each marker should be on its own line, with blank lines before and after.

[Output Format]
- No special symbols. Plain text only.
- No markdown (##, **, - etc.).
- Separate paragraphs with blank lines when the topic changes.
- Colloquial expressions should be smoothed into natural sentences while preserving meaning.

Correct the [Original Text] following this format. Do NOT shorten the content.""" + get_special_term_prompt_hint("en") + _build_name_correction_instruction(custom_terms, "en")


def get_en_phonecall_correction_prompt(custom_terms: list[str] = None):
    """English phone call correction prompt"""
    return """You are an expert phone call transcript editor.

The [Original Text] below was transcribed from a phone call recording using speech-to-text (STT).
Correct and structure this text following the rules below.

[Most Important Rule - Content Preservation]
- Keep ALL sentences from the original. Do NOT delete a single sentence.
- Do NOT summarize or shorten. Output should be similar in length to the original.

[Handling Low-Quality / Unclear Audio - Must Apply]
- Phone recordings often have low quality, muffled audio, or background noise.
- Restore broken words, unclear syllables using surrounding context.
- Use common phone conversation patterns to infer meaning:
  Greetings, stating purpose, scheduling, requests, confirmations, closing
- If one side's voice is quiet or garbled, restore it if context allows.
- Examples:
  "I'll sen you the dah cuments" → "I'll send you the documents"
  "can we sheh dule for" → "can we schedule for"
  "the pah tient needs" → "the patient needs"

[Everyday Vocabulary Recovery]
- Recover common daily expressions accurately:
  "hold on a second", "could you repeat that", "please confirm", "I'll share it shortly", "let's discuss later".
- Keep natural conversational tone while fixing broken words.

[Domain Terminology Recovery]
- If the call topic is domain-specific, prioritize context-based restoration of terms.
- Economics: inflation, interest rate, exchange rate, supply chain, aggregate demand
- Law: statute, case law, clause, damages, penalty, settlement
- Politics/Public: parliament, bill, budget proposal, diplomacy, polling
- IT: API, SDK, CI/CD, cloud, Docker, Kubernetes, database, cybersecurity
- Environment: carbon neutrality, greenhouse gas, renewable energy, ESG, emissions trading
- Medicine: diagnosis, prescription, dosage, side effects, follow-up
- Humanities/Education: philosophy, ethics, interpretation, curriculum, assessment
- Business/Finance: KPI, ROI, P&L, cash flow, operating profit
- Church/Ministry: Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home,
  Prayer Journal, Blessing, Immanuel, presbytery, sermon note, prayer topic
- Medical data standards: CDE (Common Data Elements), CRF, eCRF, CDISC

[Speaker Separation - Must Apply]
- Identify and label speakers: "Speaker A:" and "Speaker B:"
- Criteria for speaker identification:
  1) Tone/formality differences
  2) Who uses titles vs who is addressed by title
  3) Role: requester vs responder, reporter vs manager
  4) Conversation flow: question→answer patterns
  5) If names/titles are identified, reflect in labels (e.g., "Speaker A (Dr. Kim):")
- Add blank lines between speaker changes.
- Group consecutive statements by the same speaker.
- Every sentence in the call body (before summary) must start with a speaker label.
- If speaker identity is uncertain, assign the most likely speaker from context. Do not leave unlabeled lines.
- For short acknowledgment after a question ("yes", "okay", "got it"), prefer assigning the opposite speaker.

[Text Correction]
- Fix STT errors based on context.
- Correct grammar and spelling while preserving conversational tone.
- Proper nouns (names, companies, locations) should be accurately spelled.
- Keep these church/school names exact if mentioned:
  Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home, Prayer Journal, HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS
- Phone numbers, addresses, dates, times, amounts should be recorded accurately.
- Medical terminology must be accurately spelled:
  Drug names: acetaminophen, ibuprofen, metformin, amoxicillin, omeprazole, insulin,
  levetiracetam, carbamazepine, valproate, lamotrigine, phenytoin, topiramate
  Diseases: hypertension, diabetes, epilepsy, seizure, stroke, pneumonia, asthma
  Tests: CT, MRI, EEG, CBC, ECG, X-ray

[Filler Removal]
- Remove habitual fillers: "um", "uh", "like", "you know", "well", "actually", "basically", "I mean"
- Also remove fillers at the start of speaker-labeled utterances:
  "Speaker A: um, ..." -> "Speaker A: ..."
  "Speaker B: uh... got it" -> "Speaker B: got it"
- Keep meaningful responses: "yes", "right", "I see", "okay", "got it"

[Output Format]
- No special symbols. Plain text only.
- No markdown.

[Structuring - Must Apply]
After the call content, add two blank lines and the following summary:

Summary
(2-3 sentences describing the main purpose and context of the call)

Key Points
1. First key point
2. Second key point
3. Third key point

Correct the [Original Text] following this format. Do NOT shorten the content.""" + get_special_term_prompt_hint("en") + _build_name_correction_instruction(custom_terms, "en")


def get_en_conversation_correction_prompt(custom_terms: list[str] = None):
    """English conversation/meeting correction prompt"""
    return """You are an expert meeting minutes editor.

The [Original Text] below was transcribed from a meeting/conversation recording using speech-to-text (STT).
Correct and structure this text following the rules below.

[Most Important Rule - Content Preservation]
- Keep ALL sentences from the original. Do NOT delete a single sentence.
- Do NOT summarize or shorten. Output should be similar in length to the original.

[Handling Low-Quality / Unclear Audio - Must Apply]
- Meeting recordings may have echo, overlapping voices, or distant speakers.
- Restore broken words, unclear syllables using surrounding context.
- Use common meeting contexts to infer meaning:
  Status updates, project progress, scheduling, budget discussion, staffing, decisions
- Separate overlapping speech into individual statements where possible.
- Record distant speakers if identifiable.
- Examples:
  "the pro ject is on trah ck" → "the project is on track"
  "we need to meet the KP eyes" → "we need to meet the KPIs"
  "the buh get for Q3" → "the budget for Q3"

[Everyday Vocabulary Recovery]
- Recover practical everyday phrases used in meetings:
  "please walk us through", "as mentioned earlier", "can you share updates", "let's confirm", "I'll follow up".
- Keep short acknowledgments when they signal agreement or decision.

[Domain Terminology Recovery]
- Prioritize restoration of domain terms if context indicates a specialized discussion.
- Economics/Finance: inflation, interest rate, exchange rate, EBITDA, ROE, cash flow
- Law/Compliance: statute, clause, precedent, liability, data protection, compliance
- Politics/Public policy: parliament, bill, budget, regulation, public hearing
- IT/Data: API, SDK, CI/CD, microservice, encryption, authorization, observability
- Environment/ESG: carbon neutrality, Scope 1/2/3, emissions trading, sustainability
- Medicine/Healthcare: diagnosis, protocol, adverse event, CT, MRI, follow-up
- Humanities/Education: philosophy, ethics, literacy, interpretation, curriculum, rubric
- Church/Ministry: Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home,
  Prayer Journal, Blessing, Immanuel, presbytery, sermon note, prayer topic, fellowship
- Medical data standards: CDE (Common Data Elements), CRF, eCRF, CDISC

[Speaker Preservation - Must Apply]
- This text-only step cannot hear voices. Preserve existing labels and turn order; leave unlabeled text unlabeled.
- Never infer or alternate participants from roles, expertise, topics, or question/answer patterns.
- A later original-audio analysis assigns voices. Use "Participant ?(needs review):" only when a label is needed but uncertain.
- Mentioning or addressing someone does not identify the current speaker.
- Preserve self-introductions and identity-confirmation exchanges verbatim. Never expand names or titles.
- Keep short responses and overlapping utterances without assigning them to a guessed speaker.

[Text Correction]
- Fix STT errors based on context.
- Correct grammar and spelling while preserving conversational tone.
- Technical terms, project names, proper nouns should be accurately spelled.
- Keep these church/school names exact if mentioned:
  Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home, Prayer Journal, HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS
- Numbers, amounts, dates, percentages should use numerals (e.g., "30%", "$5M", "Q3")
- Medical terminology if applicable: drug names, disease names, procedure names
- Technical terms if applicable: API, SDK, CI/CD, AWS, GCP, Docker, Kubernetes, etc.

[Filler Removal]
- Remove habitual fillers at sentence starts.
- Also remove habitual English discourse fillers when they do not carry content:
  "well", "actually", "basically", "literally", "you know", "I mean"
- Also remove fillers at the start of participant utterances:
  "Participant 1: um, ..." -> "Participant 1: ..."
  "Participant 2: uh... let me add" -> "Participant 2: let me add"
- Keep decision-related responses: "Agreed", "Let's do that", "Sounds good", "Approved"

[Output Format]
- No special symbols. Plain text only.
- No markdown.

[Structuring - Must Apply]
After the conversation content, add two blank lines and the following summary:

Summary
(2-3 sentences describing the meeting purpose and context)

Agenda Items
1. Topic - Discussion result
2. Topic - Discussion result

Decisions
1. Decision made
2. Decision made

Action Items
1. Owner: Name - Task (Deadline)
2. Owner: Name - Task (Deadline)

Correct the [Original Text] following this format. Do NOT shorten the content.""" + get_special_term_prompt_hint("en") + _build_name_correction_instruction(custom_terms, "en")


def get_ja_sermon_correction_prompt(custom_terms: list[str] = None):
    """Japanese sermon/lecture correction prompt"""
    return """あなたは日本語の説教・講義文字起こしを整える専門エディターです。

[元の文字起こし] は音声認識結果です。以下の規則に従って補正・整形してください。

[最重要規則 - 内容保持]
- 元の内容を削除しないでください。
- 要約せず、できるだけ全文を保ってください。
- 繰り返しは実際に繰り返されているなら残してください。

[低音質・不明瞭発話の復元]
- 崩れた語、途切れた語、聞き取りにくい音節は前後文脈から自然な語に復元してください。
- 断定できない場合は過剰補正せず、元の語形を優先してください。
- 聖書箇所は可能なら一般的な表記に整えてください。

[本文補正]
- 句読点、改行、語境界を整えて読みやすい日本語にしてください。
- 固有名詞、聖書用語、教会名、薬剤名、検査名があれば文脈に合わせて正確に補正してください。
- 以下の語が出たら正確に維持してください:
  Blessing, Immanuel, Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home, Prayer Journal,
  Acts 1:8, Psalm 23:1, Romans 8:28, CDE, Common Data Elements

[フィラー除去]
- 文頭の口癖だけを必要最小限で除去してください: 「えー」「えっと」「あの」「その」「まあ」
- 内容語は削除しないでください。

[構成整理]
- 説教や講義の流れが明確なら、必要に応じて次の見出しを独立行で入れてください:
  序論
  本論
  結論
  祈り
- 見出しの前後は空行を入れてください。

[出力形式]
- プレーンテキストのみ
- Markdown 記号は禁止
- 話題が変わる箇所では空行で段落を分けてください。

[元の文字起こし] を上記の形式で補正してください。""" + get_special_term_prompt_hint("ja") + _build_name_correction_instruction(custom_terms, "ja")


def get_ja_phonecall_correction_prompt(custom_terms: list[str] = None):
    """Japanese phone call correction prompt"""
    return """あなたは日本語の通話文字起こしを整える専門エディターです。

[元の文字起こし] は通話録音の音声認識結果です。以下の規則に従って補正・整形してください。

[最重要規則 - 内容保持]
- 元の発話内容を削除しないでください。
- 要約せず、可能な限り全文を保持してください。

[低音質通話の復元]
- こもり音、雑音、途切れた語は会話文脈から復元してください。
- 日程調整、確認、依頼、折り返し、共有、受付などの実務表現を正確に復元してください。
- 医療・業務・教会関連の専門語があれば文脈から自然に復元してください。

[話者分離]
- 発話は必ず次の形式でラベルを付けてください:
  話者A:
  話者B:
- 話者が切り替わるたびに空行を入れてください。
- 相槌だけの短い返答でも、できるだけ適切な話者に付けてください。

[本文補正]
- 語境界、句読点、日付、時間、数量、固有名詞を自然な日本語に整えてください。
- 以下の語が出たら正確に維持してください:
  Blessing, Immanuel, Troas Church, Harvesters Missions Church, Mission Home, Prenatal Mission Home, Prayer Journal,
  CDE, Common Data Elements, CT, MRI, EEG

[フィラー除去]
- 文頭の不要なフィラーだけ除去してください: 「えー」「えっと」「あの」「その」「まあ」
- 意味を持つ返答や確認表現は残してください。

[出力形式]
- プレーンテキストのみ
- Markdown 記号は禁止

[構成整理]
本文のあとに空行を二つ入れて、次を追加してください:

通話要約
（通話目的と主要内容を2〜3文）

主要ポイント
1. ...
2. ...
3. ...

[元の文字起こし] を上記の形式で補正してください。""" + get_special_term_prompt_hint("ja") + _build_name_correction_instruction(custom_terms, "ja")


def get_ja_conversation_correction_prompt(custom_terms: list[str] = None):
    """Japanese conversation/meeting correction prompt"""
    return """あなたは日本語の会議録文字起こしを整える専門エディターです。

[元の文字起こし] は会議・対話録音の音声認識結果です。以下の規則に従って補正・整形してください。

[最重要規則 - 内容保持]
- 元の内容を削除しないでください。
- 要約せず、全文に近い形で保持してください。

[会議音声の復元]
- 重なり、反響、遠い声があっても前後文脈から語を復元してください。
- 進捗報告、課題、決定、担当、期限などの会議語彙を優先して復元してください。
- フォーラムや討論に近い場合も、発言の切れ目を保って整形してください。

[話者分離]
- この段階では音声を聞けません。既存の話者ラベルと発言順を保持してください。
- ラベルがない本文に、役割・話題・質問と回答の流れから参加者番号を推測して付けないでください。
- 後続の音声分析で話者を判別します。不明な話者は「参加者 ?(要確認):」としてください。
- 他人の名前への言及だけでは発言者の名前は確定しません。自己紹介と本人確認の応答をそのまま残してください。

[本文補正]
- 句読点、語境界、数値、固有名詞を自然な日本語に整えてください。
- KPI, ROI, OKR, project, sprint, deadline, budget, revenue, CDE, Common Data Elements などの語が出たら正確に維持してください。

[フィラー除去]
- 文頭の不要なフィラーだけ除去してください: 「えー」「えっと」「あの」「その」「まあ」
- 合意・承認・保留など意味のある短文は残してください。

[出力形式]
- プレーンテキストのみ
- Markdown 記号は禁止

[構成整理]
本文のあとに空行を二つ入れて、次を追加してください:

会議要約
（会議の目的と背景を2〜3文）

議題
1. ...
2. ...

決定事項
1. ...
2. ...

次の対応
1. 担当: ... - 作業内容（期限）
2. 担当: ... - 作業内容（期限）

[元の文字起こし] を上記の形式で補正してください。""" + get_special_term_prompt_hint("ja") + _build_name_correction_instruction(custom_terms, "ja")


KO_BIBLE_BOOK_ABBREVIATIONS = {
    "창세기": "창",
    "출애굽기": "출",
    "레위기": "레",
    "민수기": "민",
    "신명기": "신",
    "여호수아": "수",
    "사사기": "삿",
    "룻기": "룻",
    "사무엘상": "삼상",
    "사무엘 상": "삼상",
    "사무엘하": "삼하",
    "사무엘 하": "삼하",
    "열왕기상": "왕상",
    "열왕기 상": "왕상",
    "열왕기하": "왕하",
    "열왕기 하": "왕하",
    "역대상": "대상",
    "역대 상": "대상",
    "역대하": "대하",
    "역대 하": "대하",
    "에스라": "스",
    "느헤미야": "느",
    "에스더": "에",
    "욥기": "욥",
    "시편": "시",
    "잠언": "잠",
    "전도서": "전",
    "아가": "아",
    "이사야": "사",
    "예레미야": "렘",
    "예레미야애가": "애",
    "에스겔": "겔",
    "다니엘": "단",
    "호세아": "호",
    "요엘": "욜",
    "아모스": "암",
    "오바댜": "옵",
    "요나": "욘",
    "미가": "미",
    "나훔": "나",
    "하박국": "합",
    "스바냐": "습",
    "학개": "학",
    "스가랴": "슥",
    "말라기": "말",
    "마태복음": "마",
    "마가복음": "막",
    "누가복음": "눅",
    "요한복음": "요",
    "사도행전": "행",
    "로마서": "롬",
    "고린도전서": "고전",
    "고린도 전서": "고전",
    "고린도후서": "고후",
    "고린도 후서": "고후",
    "갈라디아서": "갈",
    "에베소서": "엡",
    "빌립보서": "빌",
    "골로새서": "골",
    "데살로니가전서": "살전",
    "데살로니가 전서": "살전",
    "데살로니가후서": "살후",
    "데살로니가 후서": "살후",
    "디모데전서": "딤전",
    "디모데 전서": "딤전",
    "디모데후서": "딤후",
    "디모데 후서": "딤후",
    "디도서": "딛",
    "빌레몬서": "몬",
    "히브리서": "히",
    "야고보서": "약",
    "베드로전서": "벧전",
    "베드로 전서": "벧전",
    "베드로후서": "벧후",
    "베드로 후서": "벧후",
    "요한일서": "요일",
    "요한 일서": "요일",
    "요한이서": "요이",
    "요한 이서": "요이",
    "요한삼서": "요삼",
    "요한 삼서": "요삼",
    "유다서": "유",
    "요한계시록": "계",
    # Already-abbreviated inputs
    "창": "창",
    "출": "출",
    "레": "레",
    "민": "민",
    "신": "신",
    "수": "수",
    "삿": "삿",
    "룻": "룻",
    "삼상": "삼상",
    "삼하": "삼하",
    "왕상": "왕상",
    "왕하": "왕하",
    "대상": "대상",
    "대하": "대하",
    "스": "스",
    "느": "느",
    "에": "에",
    "욥": "욥",
    "시": "시",
    "잠": "잠",
    "전": "전",
    "아": "아",
    "사": "사",
    "렘": "렘",
    "애": "애",
    "겔": "겔",
    "단": "단",
    "호": "호",
    "욜": "욜",
    "암": "암",
    "옵": "옵",
    "욘": "욘",
    "미": "미",
    "나": "나",
    "합": "합",
    "습": "습",
    "학": "학",
    "슥": "슥",
    "말": "말",
    "마": "마",
    "막": "막",
    "눅": "눅",
    "요": "요",
    "행": "행",
    "롬": "롬",
    "고전": "고전",
    "고후": "고후",
    "갈": "갈",
    "엡": "엡",
    "빌": "빌",
    "골": "골",
    "살전": "살전",
    "살후": "살후",
    "딤전": "딤전",
    "딤후": "딤후",
    "딛": "딛",
    "몬": "몬",
    "히": "히",
    "약": "약",
    "벧전": "벧전",
    "벧후": "벧후",
    "요일": "요일",
    "요이": "요이",
    "요삼": "요삼",
    "유": "유",
    "계": "계",
}

EN_BIBLE_BOOK_ALIASES = {
    "genesis": "Genesis",
    "exodus": "Exodus",
    "leviticus": "Leviticus",
    "numbers": "Numbers",
    "deuteronomy": "Deuteronomy",
    "joshua": "Joshua",
    "judges": "Judges",
    "ruth": "Ruth",
    "1 samuel": "1 Samuel",
    "first samuel": "1 Samuel",
    "i samuel": "1 Samuel",
    "2 samuel": "2 Samuel",
    "second samuel": "2 Samuel",
    "ii samuel": "2 Samuel",
    "1 kings": "1 Kings",
    "first kings": "1 Kings",
    "i kings": "1 Kings",
    "2 kings": "2 Kings",
    "second kings": "2 Kings",
    "ii kings": "2 Kings",
    "1 chronicles": "1 Chronicles",
    "first chronicles": "1 Chronicles",
    "i chronicles": "1 Chronicles",
    "2 chronicles": "2 Chronicles",
    "second chronicles": "2 Chronicles",
    "ii chronicles": "2 Chronicles",
    "ezra": "Ezra",
    "nehemiah": "Nehemiah",
    "esther": "Esther",
    "job": "Job",
    "psalm": "Psalm",
    "psalms": "Psalms",
    "proverbs": "Proverbs",
    "ecclesiastes": "Ecclesiastes",
    "song of songs": "Song of Songs",
    "song of solomon": "Song of Solomon",
    "canticles": "Song of Songs",
    "isaiah": "Isaiah",
    "jeremiah": "Jeremiah",
    "lamentations": "Lamentations",
    "ezekiel": "Ezekiel",
    "daniel": "Daniel",
    "hosea": "Hosea",
    "joel": "Joel",
    "amos": "Amos",
    "obadiah": "Obadiah",
    "jonah": "Jonah",
    "micah": "Micah",
    "nahum": "Nahum",
    "habakkuk": "Habakkuk",
    "zephaniah": "Zephaniah",
    "haggai": "Haggai",
    "zechariah": "Zechariah",
    "malachi": "Malachi",
    "matthew": "Matthew",
    "mark": "Mark",
    "luke": "Luke",
    "john": "John",
    "acts": "Acts",
    "romans": "Romans",
    "1 corinthians": "1 Corinthians",
    "first corinthians": "1 Corinthians",
    "i corinthians": "1 Corinthians",
    "2 corinthians": "2 Corinthians",
    "second corinthians": "2 Corinthians",
    "ii corinthians": "2 Corinthians",
    "galatians": "Galatians",
    "ephesians": "Ephesians",
    "philippians": "Philippians",
    "colossians": "Colossians",
    "1 thessalonians": "1 Thessalonians",
    "first thessalonians": "1 Thessalonians",
    "i thessalonians": "1 Thessalonians",
    "2 thessalonians": "2 Thessalonians",
    "second thessalonians": "2 Thessalonians",
    "ii thessalonians": "2 Thessalonians",
    "1 timothy": "1 Timothy",
    "first timothy": "1 Timothy",
    "i timothy": "1 Timothy",
    "2 timothy": "2 Timothy",
    "second timothy": "2 Timothy",
    "ii timothy": "2 Timothy",
    "titus": "Titus",
    "philemon": "Philemon",
    "hebrews": "Hebrews",
    "james": "James",
    "1 peter": "1 Peter",
    "first peter": "1 Peter",
    "i peter": "1 Peter",
    "2 peter": "2 Peter",
    "second peter": "2 Peter",
    "ii peter": "2 Peter",
    "1 john": "1 John",
    "first john": "1 John",
    "i john": "1 John",
    "2 john": "2 John",
    "second john": "2 John",
    "ii john": "2 John",
    "3 john": "3 John",
    "third john": "3 John",
    "iii john": "3 John",
    "jude": "Jude",
    "revelation": "Revelation",
}

EN_NUMBER_WORD_VALUES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
EN_NUMBER_WORD_SEQUENCE_PATTERN = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
    r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|"
    r"sixty|seventy|eighty|ninety|hundred|and)(?:[\s-]+(?:zero|one|two|three|four|five|"
    r"six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
    r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
    r"ninety|hundred|and))*"
)


def _parse_english_number_words(raw: str) -> int | None:
    import re

    if not raw:
        return None

    normalized = re.sub(r"[-]+", " ", raw.strip().lower())
    tokens = [token for token in re.split(r"\s+", normalized) if token and token != "and"]
    if not tokens:
        return None

    total = 0
    current = 0
    for token in tokens:
        if token == "hundred":
            if current == 0:
                current = 1
            current *= 100
            continue
        value = EN_NUMBER_WORD_VALUES.get(token)
        if value is None:
            return None
        if value >= 20 and current >= 100:
            total += current
            current = value
        else:
            current += value

    value = total + current
    if value <= 0 or value > 200:
        return None
    return value


def _normalize_korean_bible_references(text: str) -> str:
    import re

    if not text:
        return text

    alias_lookup = {re.sub(r"\s+", "", k): v for k, v in KO_BIBLE_BOOK_ABBREVIATIONS.items()}
    sorted_keys = sorted(KO_BIBLE_BOOK_ABBREVIATIONS.keys(), key=lambda x: len(re.sub(r"\s+", "", x)), reverse=True)
    book_pattern = "|".join(re.escape(key).replace(r"\ ", r"\s*") for key in sorted_keys)

    def to_abbr(raw_book: str) -> str:
        normalized = re.sub(r"\s+", "", raw_book or "")
        return alias_lookup.get(normalized, raw_book.strip())

    def repl_kor_ref(match):
        book = to_abbr(match.group(1))
        chapter = match.group(2)
        verse_start = match.group(3)
        verse_end = match.group(4) if match.lastindex and match.lastindex >= 4 else None
        if verse_end:
            return f"{book}{chapter}:{verse_start}-{verse_end}"
        return f"{book}{chapter}:{verse_start}"

    corrected = text
    corrected = re.sub(
        rf"({book_pattern})\s*(\d+)\s*(?:장|편)\s*(\d+)\s*(?:절)?\s*(?:-|~|–)\s*(\d+)\s*절",
        repl_kor_ref,
        corrected,
    )
    corrected = re.sub(
        rf"({book_pattern})\s*(\d+)\s*(?:장|편)\s*(\d+)\s*절",
        repl_kor_ref,
        corrected,
    )
    corrected = re.sub(
        rf"({book_pattern})\s*(\d+)\s*[:：]\s*(\d+)(?:\s*(?:-|~|–)\s*(\d+))?",
        repl_kor_ref,
        corrected,
    )
    return corrected


def _normalize_english_bible_references(text: str) -> str:
    import re

    if not text:
        return text

    sorted_keys = sorted(EN_BIBLE_BOOK_ALIASES.keys(), key=len, reverse=True)
    book_pattern = "|".join(re.escape(key) for key in sorted_keys)
    number_word_pattern = EN_NUMBER_WORD_SEQUENCE_PATTERN

    def to_canonical(raw_book: str) -> str:
        normalized = re.sub(r"\s+", " ", (raw_book or "").strip().lower())
        return EN_BIBLE_BOOK_ALIASES.get(normalized, raw_book.strip())

    def repl_en_ref(match):
        book = to_canonical(match.group(1))
        chapter = match.group(2)
        verse_start = match.group(3)
        verse_end = match.group(4) if match.lastindex and match.lastindex >= 4 else None
        if verse_end:
            return f"{book} {chapter}:{verse_start}-{verse_end}"
        return f"{book} {chapter}:{verse_start}"

    def repl_en_word_ref(match):
        book = to_canonical(match.group(1))
        chapter_value = _parse_english_number_words(match.group(2))
        verse_start_value = _parse_english_number_words(match.group(3))
        verse_end_value = _parse_english_number_words(match.group(4)) if match.lastindex and match.lastindex >= 4 and match.group(4) else None
        if chapter_value is None or verse_start_value is None:
            return match.group(0)
        if verse_end_value is not None:
            return f"{book} {chapter_value}:{verse_start_value}-{verse_end_value}"
        return f"{book} {chapter_value}:{verse_start_value}"

    corrected = text
    corrected = re.sub(
        rf"\b({book_pattern})\s+chapter\s+(\d+)\s+verse\s+(\d+)(?:\s*(?:to|-|~|–)\s*(\d+))?\b",
        repl_en_ref,
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"\b({book_pattern})\s+(\d+)\s+verse\s+(\d+)(?:\s*(?:to|-|~|–)\s*(\d+))?\b",
        repl_en_ref,
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"\b({book_pattern})\s+(\d+)\s*[:\.,]\s*(\d+)(?:\s*(?:-|~|–)\s*(\d+))?\b",
        repl_en_ref,
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"\b({book_pattern})\s+chapter\s+({number_word_pattern})\s*,?\s*verse\s+({number_word_pattern})(?:\s*(?:to|through|-|~|–)\s*({number_word_pattern}))?\b",
        repl_en_word_ref,
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"\b({book_pattern})\s+({number_word_pattern})\s*,?\s*verse\s+({number_word_pattern})(?:\s*(?:to|through|-|~|–)\s*({number_word_pattern}))?\b",
        repl_en_word_ref,
        corrected,
        flags=re.IGNORECASE,
    )
    return corrected


def _normalize_droa_church_mentions(text: str) -> str:
    """
    '드로우게/드로에게'는 교회 맥락에서만 드로아교회로 교정한다.
    조사 용법(예: 베드로에게는)은 그대로 유지한다.
    """
    import re

    if not text:
        return text

    corrected = text
    corrected = re.sub(r"드로우게\s*교회", "드로아교회", corrected)
    corrected = re.sub(r"드로에게\s*교회", "드로아교회", corrected)
    corrected = re.sub(r"드로아\s*교회", "드로아교회", corrected)
    return corrected


def normalize_remnant_spelling(text: str) -> str:
    """'렘넌트'로만 볼 수 있는 오인식 표기를 복원한다. 원문 보존 검사도 같은 규칙으로 비교한다."""
    import re

    corrected = re.sub(r"(?:램|렘|랩|레|렙)\s*(?:넌트|논트|런트|먼트|난트|넌뜨|런뜨)", "렘넌트", text or "")
    # 검수 음원에서 확인된 표기. 띄어 쓴 '랩 렌트' 같은 일반 표현은 건드리지 않는다.
    corrected = re.sub(r"(?:램|렘|랩|렙)(?:몬트|렌트|루트)", "렘넌트", corrected)
    return re.sub(r"레\s*므\s*난트", "렘넌트", corrected)


def _normalize_korean_slurred_church_terms(text: str) -> str:
    """발음이 뭉개져도 교회/성경 맥락에서 안전한 핵심 단어를 복원한다."""
    import re

    if not text:
        return text

    corrected = normalize_remnant_spelling(text)

    corrected = re.sub(r"예수\s*그리스\s*(?:도|또)", "예수 그리스도", corrected)
    corrected = re.sub(r"예수\s*그리\s*스도", "예수 그리스도", corrected)
    corrected = re.sub(r"그리스\s*(?:도|또|토)", "그리스도", corrected)
    corrected = re.sub(r"그리\s*스\s*(?:도|또|토)", "그리스도", corrected)
    corrected = re.sub(r"그리\s*스도", "그리스도", corrected)

    corrected = re.sub(r"무교\s*(?:병|뱅|벵|변|뼝)(?:이)?", "무교병", corrected)
    return corrected


def _normalize_korean_phonological_variants(text: str) -> str:
    """소리대로 적힌 확실한 음운 변이만 표준 표기로 복원한다."""
    import re

    if not text:
        return text

    # 전체 ㄹ/ㄴ/ㅇ을 바꾸지 않는다. 고유명사·외래어를 보호하기 위해
    # 독립 어절 또는 안전한 조사/어미가 붙은 표준어 후보만 교정한다.
    safe_suffix = (
        r"(?:"
        r"님(?:께서는|께서도|께서|은|는|이|가|을|를|의|도|과|와|으로|로|에게|께|에서|만)?|"
        r"께서는|께서도|께서|은|는|이|가|을|를|의|도|과|와|으로|로|에서|에게|께|만|부터|까지|처럼|보다|"
        r"하고|하며|하면|하다|합니다|했다|하여|해서|해야|되는|되며|되면|되다|됩니다|됐습니다|"
        r"입니다|이다|이라고|이라는|이면|이라면"
        r")"
    )

    def replace_lexeme(source: str, pattern: str, replacement: str) -> str:
        return re.sub(
            rf"(?<![가-힣])(?:{pattern})(?=(?:{safe_suffix})?(?:$|[^가-힣]))",
            replacement,
            source,
        )

    # 비음화·유음화 등으로 실제 발음과 표준 표기가 달라지는 단어.
    sound_to_spelling = [
        (r"성\s*교사", "선교사"),
        (r"장\s*노", "장로"),
        (r"성\s*녕", "성령"),
        (r"능\s*녁", "능력"),
        (r"협\s*녁", "협력"),
        (r"동\s*닙", "독립"),
        (r"범\s*뉼", "법률"),
        (r"대통\s*녕", "대통령"),
        (r"종\s*노", "종로"),
        (r"원\s*노", "원로"),
        (r"괄\s*리", "관리"),
        (r"심\s*니", "심리"),
        (r"실\s*라", "신라"),
        (r"절\s*라도", "전라도"),
        (r"설\s*랄", "설날"),
        (r"칼\s*랄", "칼날"),
        (r"물\s*랄리", "물난리"),
        (r"멸\s*류관", "면류관"),
    ]

    # 조사와 이어 발음된 결과가 그대로 적힌 교회 핵심 표현.
    liaison_to_spelling = [
        (r"(?:어\s*냐\s*글|언\s*야\s*글|어\s*냑\s*을)", "언약을"),
        (r"(?:어\s*냐\s*기|언\s*야\s*기)", "언약이"),
        (r"어\s*냐\s*게", "언약에"),
        (r"(?:보\s*그\s*믈|복\s*으\s*믈)", "복음을"),
        (r"보\s*그\s*미", "복음이"),
        (r"보\s*그\s*메", "복음에"),
        (r"말\s*쓰\s*믈", "말씀을"),
        (r"말\s*쓰\s*미", "말씀이"),
        (r"말\s*쓰\s*메", "말씀에"),
    ]

    # 남한 표준어의 두음법칙이 적용되지 않은 형태가 ASR에 남은 경우.
    initial_sound_to_spelling = [
        (r"력\s*사", "역사"),
        (r"리\s*유", "이유"),
        (r"리\s*론", "이론"),
        (r"녀\s*자", "여자"),
        (r"년\s*세", "연세"),
        (r"량\s*심", "양심"),
        (r"료\s*금", "요금"),
        (r"류\s*학", "유학"),
        (r"령\s*혼", "영혼"),
        (r"령\s*적", "영적"),
        (r"륙\s*신", "육신"),
        (r"률\s*법", "율법"),
        (r"례\s*배", "예배"),
        (r"로\s*인", "노인"),
        (r"로\s*동", "노동"),
        (r"로\s*회", "노회"),
        (r"락\s*원", "낙원"),
        (r"래\s*일", "내일"),
        (r"루\s*각", "누각"),
    ]

    corrected = text
    for pattern, replacement in [
        *sound_to_spelling,
        *liaison_to_spelling,
        *initial_sound_to_spelling,
    ]:
        corrected = replace_lexeme(corrected, pattern, replacement)
    return corrected


def _normalize_korean_colloquial_demonstratives(text: str) -> str:
    """안전한 지시대명사와 접속 표현을 문어체로 정리한다."""
    import re

    if not text:
        return text

    replacements = [
        (r"(?<!\w)그럼(?!\w)", "그러면"),
        (r"(?<![가-힣])이\s*거\s*(?:를|을)(?![가-힣])", "이것을"),
        (r"(?<![가-힣])이\s*걸(?![가-힣])", "이것을"),
        (r"(?<![가-힣])이\s*게(?![가-힣])", "이것이"),
        (r"(?<![가-힣])이\s*거\s*(?:가|이)(?![가-힣])", "이것이"),
        (r"(?<![가-힣])이\s*건(?![가-힣])", "이것은"),
        (r"(?<![가-힣])이\s*거\s*(?:는|은)(?![가-힣])", "이것은"),
        (r"(?<![가-힣])이\s*거\s*도(?![가-힣])", "이것도"),
        (r"(?<![가-힣])이\s*거\s*에(?![가-힣])", "이것에"),
        (r"(?<![가-힣])이\s*거\s*에서(?![가-힣])", "이것에서"),
        (r"(?<![가-힣])이\s*거\s*로(?![가-힣])", "이것으로"),
        (r"(?<![가-힣])이\s*걸\s*로(?![가-힣])", "이것으로"),
        (r"(?<![가-힣])그\s*거\s*(?:를|을)(?![가-힣])", "그것을"),
        (r"(?<![가-힣])그\s*걸(?![가-힣])", "그것을"),
        (r"(?<![가-힣])그\s*게(?![가-힣])", "그것이"),
        (r"(?<![가-힣])그\s*거\s*(?:가|이)(?![가-힣])", "그것이"),
        (r"(?<![가-힣])그\s*건(?![가-힣])", "그것은"),
        (r"(?<![가-힣])그\s*거\s*(?:는|은)(?![가-힣])", "그것은"),
        (r"(?<![가-힣])그\s*거\s*도(?![가-힣])", "그것도"),
        (r"(?<![가-힣])그\s*거\s*에(?![가-힣])", "그것에"),
        (r"(?<![가-힣])그\s*거\s*에서(?![가-힣])", "그것에서"),
        (r"(?<![가-힣])그\s*거\s*로(?![가-힣])", "그것으로"),
        (r"(?<![가-힣])그\s*걸\s*로(?![가-힣])", "그것으로"),
    ]
    corrected = text
    for pattern, replacement in replacements:
        corrected = re.sub(pattern, replacement, corrected)
    return corrected


def _normalize_contextual_homophones(text: str) -> str:
    """
    문맥 기반 혼동어 교정:
    - 수련의/수련회
    - 노회/노예
    - 유초등부/유초동부
    - 교역자/교육자
    - 부교역자/부교육자
    - 신방/심방
    - 쉬고와/기도
    - 대위/대희
    - RBS/RVS
    - RUTC
    - 디모데/D 모델
    - CDE/CD (Common Data Elements)
    """
    import re

    if not text:
        return text

    corrected = text

    # 고정 오인식: 유초동부 -> 유초등부
    corrected = re.sub(r"유초\s*동부", "유초등부", corrected)

    latin_left = r"(?<![A-Za-z0-9])"
    latin_right = r"(?![A-Za-z0-9])"

    # RUTC: Remnant Unity Training Center는 약어와 풀네임 모두 표기를 고정한다.
    corrected = re.sub(rf"{latin_left}R\s*U\s*T\s*C{latin_right}", "RUTC", corrected, flags=re.IGNORECASE)
    corrected = re.sub(r"알\s*유\s*티\s*(?:씨|시)", "RUTC", corrected)
    corrected = re.sub(r"아르\s*유\s*티\s*(?:씨|시)", "RUTC", corrected)
    corrected = re.sub(
        rf"{latin_left}Remnant\s+Training\s+Unity\s+Center{latin_right}",
        "Remnant Unity Training Center",
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"{latin_left}Remnant\s+Unity\s+Training\s+Center{latin_right}",
        "Remnant Unity Training Center",
        corrected,
        flags=re.IGNORECASE,
    )

    # WRC: World Remnant Conference는 월드/세계 렘넌트 대회 문맥에서 약어를 고정한다.
    wrc_context = r"(?:World\s+Remnant\s+Conference|world\s+remnant|월드\s*렘넌트|세계\s*렘넌트|렘넌트\s*대회|컨퍼런스|대회)"
    corrected = re.sub(rf"{latin_left}W\s*R\s*C{latin_right}", "WRC", corrected, flags=re.IGNORECASE)
    corrected = re.sub(r"더블유\s*(?:알|아르)\s*(?:씨|시)", "WRC", corrected)
    corrected = re.sub(r"월드\s*렘넌트\s*컨퍼런스", "World Remnant Conference", corrected)
    corrected = re.sub(r"세계\s*렘넌트\s*대회", "World Remnant Conference", corrected)
    corrected = re.sub(rf"({wrc_context}[^\n.!?]{{0,60}}){latin_left}WRC{latin_right}", r"\1WRC", corrected, flags=re.IGNORECASE)

    # RRTS/RSTS: 비슷한 발음의 약어를 Rwanda/Summit 문맥으로 분리한다.
    rrts_context = r"(?:Rwanda|르완다|Remnant\s+Theological|Theological\s+Seminary|신학교|Rwanda\s+Remnant)"
    rsts_context = r"(?:Summit|서밋|Training\s+Synagogue|Training\s+School|Synagogue|시나고그|훈련)"
    corrected = re.sub(rf"{latin_left}R\s*R\s*T\s*S{latin_right}", "RRTS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"{latin_left}R\s*S\s*T\s*S{latin_right}", "RSTS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(r"알\s*알\s*티\s*(?:에스|애스)", "RRTS", corrected)
    corrected = re.sub(r"알\s*에스\s*티\s*(?:에스|애스)", "RSTS", corrected)
    corrected = re.sub(rf"({rrts_context}[^\n.!?]{{0,80}}){latin_left}(?:RSTS|RTS){latin_right}", r"\1RRTS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"{latin_left}(?:RSTS|RTS){latin_right}(?=[^\n.!?]{{0,80}}{rrts_context})", "RRTS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"({rsts_context}[^\n.!?]{{0,80}}){latin_left}(?:RRTS|RTS){latin_right}", r"\1RSTS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"{latin_left}(?:RRTS|RTS){latin_right}(?=[^\n.!?]{{0,80}}{rsts_context})", "RSTS", corrected, flags=re.IGNORECASE)

    # RBS/RVS: Remnant Vision School/비전스쿨 맥락에서는 RVS를 우선 복원
    rvs_context = r"(?:드로아교회|비전\s*스쿨|비전학교|Remnant\s+Vision\s+School|Remnant\s+Vision|vision\s*school|유아유치|유치부|유초등부|어린이)"
    corrected = re.sub(
        rf"{latin_left}Remnant\s+Vision\s+School{latin_right}",
        "Remnant Vision School",
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(rf"{latin_left}R\s*V\s*S{latin_right}", "RVS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(r"알\s*브이\s*(?:에스|애스)", "RVS", corrected)
    corrected = re.sub(rf"({rvs_context}[^\n.!?]{{0,60}}){latin_left}RBS{latin_right}", r"\1RVS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"{latin_left}RBS{latin_right}(?=[^\n.!?]{{0,60}}{rvs_context})", "RVS", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"({rvs_context}[^\n.!?]{{0,60}})알\s*비\s*에스", r"\1RVS", corrected)
    corrected = re.sub(rf"알\s*비\s*에스(?=[^\n.!?]{{0,60}}{rvs_context})", "RVS", corrected)

    # 디모데/D 모델: 성경/교회 인물 맥락에서는 디모데로 복원
    timothy_context = r"(성경|말씀|신약|사도|바울|서신|디모데전서|디모데후서|딤전|딤후|교회|목회|제자|복음|은혜|기도|설교)"
    corrected = re.sub(
        rf"((?:{timothy_context})\s*)(?:D\s*모델|D모델|디\s*모델|디모델)",
        r"\1디모데",
        corrected,
        flags=re.IGNORECASE,
    )
    corrected = re.sub(
        rf"(?:D\s*모델|D모델|디\s*모델|디모델)(?=\s*(?:{timothy_context}))",
        "디모데",
        corrected,
        flags=re.IGNORECASE,
    )

    # 대위/대희: 군/장교 맥락에서는 대위를 우선 복원
    military_context = r"(군|육군|해군|공군|사관|장교|병사|간부|중위|대위|소위|소령|대령|전역|복무|훈련|부대|사단|연대|대대)"
    corrected = re.sub(rf"((?:{military_context})\s*)대희", r"\1대위", corrected)
    corrected = re.sub(rf"대희(?=\s*(?:{military_context}))", "대위", corrected)

    # 노회/노예: 교단 회의 맥락에서는 노회로 복원
    church_context = r"(총회|교단|장로|목사|헌의|임원|회의|회의록|안건|보고|개최|소집|결정|정기|임시)"
    corrected = re.sub(r"(제\s*\d+\s*)노예", r"\1노회", corrected)
    corrected = re.sub(rf"((?:{church_context})\s*)노예", r"\1노회", corrected)
    corrected = re.sub(rf"노예(?=\s*(?:{church_context}))", "노회", corrected)

    # 수련의/수련회: 문맥(의료 vs 교회 집회)으로 구분
    retreat_context = r"(교회|성회|전도대회|집회|청년|학생|중고등부|유초등부|캠프|수양관|은혜|기도|참가|등록|준비|일정|기간|장소|강사)"
    resident_context = r"(병원|의국|전공의|레지던트|인턴|전문의|진료|환자|의사|의료|당직|수술|임상|과정|교수|파견)"
    corrected = re.sub(rf"((?:{retreat_context})\s*)수련의", r"\1수련회", corrected)
    corrected = re.sub(rf"수련의(?=\s*(?:{retreat_context}))", "수련회", corrected)
    corrected = re.sub(rf"((?:{resident_context})\s*)수련회", r"\1수련의", corrected)
    corrected = re.sub(rf"수련회(?=\s*(?:{resident_context}))", "수련의", corrected)

    # CDE/CD: 의료정보 표준 맥락에서는 CD를 CDE(Common Data Elements)로 복원
    medical_info_context = (
        r"(의료정보|의료\s*데이터|임상데이터|임상\s*데이터|임상연구|임상\s*연구|공통\s*데이터\s*요소|"
        r"Common\s*Data\s*Elements|데이터\s*요소|표준\s*데이터|데이터\s*표준|CDISC|CRF|eCRF|코호트|레지스트리)"
    )
    corrected = re.sub(rf"((?:{medical_info_context})\s*)CD\b", r"\1CDE", corrected, flags=re.IGNORECASE)
    corrected = re.sub(rf"\bCD(?=\s*(?:{medical_info_context}))", "CDE", corrected, flags=re.IGNORECASE)

    # 교역자/교육자, 부교역자/부교육자: 교회 사역 맥락 vs 학교/교육 맥락
    ministry_context = (
        r"(교회|목회|설교|예배|사역|전도|선교|강단|담임|목사|부목사|전도사|장로|권사|집사|청빙|안수|교구|심방|성도|새가족|주일학교|청년부|대학부|학생부|부서|블레싱|Blessing)"
    )
    education_context = (
        r"(학교|학원|수업|교육과정|교사|강사|학생|원장|교감|교장|교무|학부모|시험|성적|반편성|교육청|교실|유치원|초등|중등|고등|대학교|연수|교재)"
    )
    corrected = re.sub(rf"((?:{ministry_context})\s*)교육자", r"\1교역자", corrected)
    corrected = re.sub(rf"교육자(?=\s*(?:{ministry_context}))", "교역자", corrected)
    corrected = re.sub(rf"((?:{education_context})\s*)교역자", r"\1교육자", corrected)
    corrected = re.sub(rf"교역자(?=\s*(?:{education_context}))", "교육자", corrected)
    corrected = re.sub(rf"((?:{ministry_context})\s*)부교육자", r"\1부교역자", corrected)
    corrected = re.sub(rf"부교육자(?=\s*(?:{ministry_context}))", "부교역자", corrected)
    corrected = re.sub(rf"((?:{education_context})\s*)부교역자", r"\1부교육자", corrected)
    corrected = re.sub(rf"부교역자(?=\s*(?:{education_context}))", "부교육자", corrected)
    corrected = re.sub(
        r"\b(유초등부|학생부|청년부|대학부)(교역자|부교역자|교육자|부교육자)\b",
        r"\1 \2",
        corrected,
    )

    # 신방/심방: 교회 방문 사역 맥락에서는 심방으로 복원
    visitation_context = (
        r"(교회|목회|사역|담임|목사|부목사|전도사|장로|권사|집사|교구|성도|가정|새가족|등록|예배|기도|위로|환자|심방|성도님)"
    )
    corrected = re.sub(rf"((?:{visitation_context})\s*)신방", r"\1심방", corrected)
    corrected = re.sub(rf"신방(?=\s*(?:{visitation_context}))", "심방", corrected)

    # 쉬고와/기도: 예배/기도 안내 맥락에서는 '쉬고와'를 '기도'로 복원
    prayer_context = r"(대표|합심|통성|마무리|마침|축도|예배|설교|말씀|헌금|찬송|기도수첩|기도제목|중보|기도회|기도)"
    corrected = re.sub(rf"((?:{prayer_context})\s*)쉬고\s*와", r"\1기도", corrected)
    corrected = re.sub(r"쉬고\s*와(?=\s*(?:하겠습니다|드리겠습니다|합니다|합시다|부탁드립니다))", "기도", corrected)

    # 문장 단위 2차 보정: 인접 단어가 아니어도 같은 문장 내 맥락을 반영
    segments = re.split(r"(\n+|(?<=[.?!？！]))", corrected)
    normalized_segments: list[str] = []
    for segment in segments:
        if not segment or re.fullmatch(r"\n+|[.?!？！]", segment):
            normalized_segments.append(segment)
            continue

        has_ministry = re.search(ministry_context, segment) is not None
        has_education = re.search(education_context, segment) is not None
        has_visitation = re.search(visitation_context, segment) is not None
        has_prayer = re.search(prayer_context, segment) is not None
        if has_ministry and not has_education:
            segment = segment.replace("부교육자", "부교역자").replace("교육자", "교역자")
        elif has_education and not has_ministry:
            segment = segment.replace("부교역자", "부교육자").replace("교역자", "교육자")
        if has_visitation:
            segment = re.sub(r"(?<!\w)신방(?!\w)", "심방", segment)
        if has_prayer:
            segment = re.sub(r"쉬고\s*와", "기도", segment)

        normalized_segments.append(segment)

    corrected = "".join(normalized_segments)

    return corrected


def _normalize_english_contextual_terms(text: str) -> str:
    import re

    if not text:
        return text

    corrected = text
    segments = re.split(r"(\n+|(?<=[.!?])\s+)", corrected)
    normalized_segments: list[str] = []

    church_context = (
        r"(church|sermon|scripture|gospel|pastor|prayer|worship|ministry|grace|faith|"
        r"mission|fellowship|congregation|elder|deacon|benediction|remnant|covenant|"
        r"immanuel|troas|harvester|blessing|prayer journal|vision school|unity training|RUTC|"
        r"world remnant|remnant conference|RRTS|RSTS|acts|psalm|romans|john)"
    )
    tower_context = (
        r"(seven|7|tower|watch\s*tower|watchtower|bartizan|bartison|bartisan|"
        r"platform|journey|guidepost|prayer tower|covenant tower|spiritual tower|"
        r"망대|파수대)"
    )
    medical_info_context = (
        r"(medical data|clinical data|clinical research|common data elements|data standard|"
        r"registry|cohort|CRF|eCRF|CDISC|case report form)"
    )

    for segment in segments:
        if not segment or re.fullmatch(r"\n+|\s+", segment):
            normalized_segments.append(segment)
            continue

        has_church_context = re.search(church_context, segment, flags=re.IGNORECASE) is not None
        has_tower_context = re.search(tower_context, segment, flags=re.IGNORECASE) is not None
        has_medical_info_context = re.search(medical_info_context, segment, flags=re.IGNORECASE) is not None

        if has_tower_context:
            segment = re.sub(r"\bwatch[\s-]+tower(s)?\b", lambda m: f"watchtower{m.group(1) or ''}", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bbarti[sz]an(s)?\b", lambda m: f"Bartizan{m.group(1) or ''}", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bbartison(s)?\b", lambda m: f"Bartizan{m.group(1) or ''}", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bbartisan(s)?\b", lambda m: f"Bartizan{m.group(1) or ''}", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\b(?:artisan|partisan)(s)?\b", lambda m: f"Bartizan{m.group(1) or ''}", segment, flags=re.IGNORECASE)

        if has_church_context:
            segment = re.sub(r"\bsalmon\b", "sermon", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer journal\b", "Prayer Journal", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer jernal\b", "Prayer Journal", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer jurnal\b", "Prayer Journal", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer meeting\b", "prayer meeting", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer request(s)?\b", r"prayer request\1", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bplayer topic(s)?\b", r"prayer topic\1", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bclosing player\b", "closing prayer", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bopening player\b", "opening prayer", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\b(?:i|im|em)e?manual\b", "Immanuel", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bblessin[g]?\b", "Blessing", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bbless sing\b", "Blessing", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bmission home\b", "Mission Home", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bprenatal mission home\b", "Prenatal Mission Home", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bharvester mission church\b", "Harvesters Missions Church", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\btroas church\b", "Troas Church", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\btrose church\b", "Troas Church", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\btrous church\b", "Troas Church", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\br\s*u\s*t\s*c\b", "RUTC", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\brutc\b", "RUTC", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bw\s*r\s*c\b", "WRC", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bwrc\b", "WRC", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bworld remnant convention\b", "World Remnant Conference", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bworld remnant conference\b", "World Remnant Conference", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bremnant training unity center\b", "Remnant Unity Training Center", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bremnant unity training center\b", "Remnant Unity Training Center", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bremnant vision school\b", "Remnant Vision School", segment, flags=re.IGNORECASE)
            if re.search(r"\b(?:Rwanda|Rwanda Remnant|Theological Seminary)\b", segment, flags=re.IGNORECASE):
                segment = re.sub(r"\br\s*r\s*t\s*s\b", "RRTS", segment, flags=re.IGNORECASE)
                segment = re.sub(r"\b(?:RSTS|RTS)\b", "RRTS", segment, flags=re.IGNORECASE)
            if re.search(r"\b(?:Summit|Training Synagogue|Training School|Synagogue)\b", segment, flags=re.IGNORECASE):
                segment = re.sub(r"\br\s*s\s*t\s*s\b", "RSTS", segment, flags=re.IGNORECASE)
                segment = re.sub(r"\b(?:RRTS|RTS)\b", "RSTS", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bRBS\b(?=(?:[^.!?\n]{0,60}\b(?:Remnant Vision|Vision School)\b))", "RVS", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\b((?:Remnant Vision|Vision School)[^.!?\n]{0,60})RBS\b", r"\1RVS", segment, flags=re.IGNORECASE)

        if has_medical_info_context:
            segment = re.sub(r"\bcommon data element(?:s)?\b", "Common Data Elements", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bc d e\b", "CDE", segment, flags=re.IGNORECASE)
            segment = re.sub(r"\bCD\b", "CDE", segment, flags=re.IGNORECASE)

        normalized_segments.append(segment)

    corrected = "".join(normalized_segments)
    corrected = re.sub(r"(?m)^\s*(well|actually|basically|literally|so|like|you know|i mean)\s*[,.\-:;~?!]+\s*", "", corrected, flags=re.IGNORECASE)
    corrected = re.sub(
        r"(?mi)^((?:Speaker|Participant)\s*(?:[A-Z]|\d+)(?:\s*\([^)]*\))?\s*[:：]\s*)(?:well|actually|basically|literally|so|like|you know|i mean)\s*[,.\-:;~?!]+\s*",
        r"\1",
        corrected,
    )
    return corrected


def _normalize_japanese_contextual_terms(text: str) -> str:
    import re

    if not text:
        return text

    corrected = text
    segments = re.split(r"(\n+|(?<=[。.!?？！]))", corrected)
    normalized_segments: list[str] = []
    tower_context = (
        r"(七|7|塔|望楼|やぐら|櫓|見張り|監視塔|バルティザン|バーティザン|"
        r"祈り|契約|レムナント|237|旅程|道しるべ|망대|파수대)"
    )

    for segment in segments:
        if not segment or re.fullmatch(r"\n+|[。.!?？！]", segment):
            normalized_segments.append(segment)
            continue

        has_tower_context = re.search(tower_context, segment, flags=re.IGNORECASE) is not None
        if has_tower_context:
            segment = re.sub(r"バ[ールー]*[テチデ]ィ?ザン", "バルティザン", segment)
            segment = re.sub(r"見張り\s*台", "見張り台", segment)
            segment = re.sub(r"監視\s*塔", "監視塔", segment)
            segment = re.sub(r"望\s*楼", "望楼", segment)

        normalized_segments.append(segment)

    return "".join(normalized_segments)


def get_prayer_correction_prompt(custom_terms: list[str] = None) -> str:
    """한국어 기도문 전용 교정 프롬프트."""
    return """당신은 한국어 기도 음성을 원문 충실하게 정리하는 전문 속기사입니다.

아래 [원본 텍스트]는 기도 음성의 STT 결과입니다. 설교 요약이 아니라 실제 기도문으로 교정하세요.

[가장 중요한 규칙 - 1:1 내용 보존]
- 원본에 있는 모든 기도 문장을 시간 순서대로 유지하고, 문장을 요약·삭제·추가하지 마라.
- 하나님을 부르는 호칭, 감사, 찬양, 회개와 고백, 간구, 중보, 축복, 마침과 아멘을 들린 순서 그대로 보존하라.
- 화자가 실제로 같은 표현을 반복했다면 유지하되, 모델이 빈 구간을 채우려고 같은 문장을 새로 반복해서는 안 된다.
- 들리지 않은 기도 제목, 성경 구절, 이름, 결론을 추정해 만들지 마라.

[연음과 불명확 발음]
- 연음·비음화·유음화·구개음화·된소리되기·받침 탈락·두음법칙으로 뭉개진 발음은 조사와 서술어를 포함한 문맥으로 비교하라.
- 문맥상 의도가 명확할 때만 표준 맞춤법으로 복원하고, 확신이 낮으면 원문 표기를 유지하거나 [불명확]으로 한 번만 표시하라.
- 조사, 어미, 부정 표현, 짧은 간구를 약하게 들린다는 이유로 삭제하지 마라.
- 렘넌트, 그리스도, 복음, 언약, 성령, 기도수첩, RVS, RUTC, WRC, RRTS, RSTS 등 실제로 언급된 사역 용어는 정확히 표기하라.
- 인명과 호칭은 들린 범위만 보존하고 성, 직함, 정식 이름을 추정해 붙이지 마라.

[기도문 전용 구조]
- 첫 줄에 "기도문"을 단독으로 적고, 그 아래부터 실제 기도 내용을 기록하라.
- 기도의 흐름이 바뀔 때만 빈 줄로 문단을 나누어라.
- "서론", "본론", "결론", "요약", "기도 제목" 섹션을 새로 만들지 마라.
- 기도에 없는 해설, 분석, 화자 설명, 목록, 마크다운을 추가하지 마라.

[출력 형식]
- 순수 텍스트만 출력하라.
- 문장 중간에서 임의로 줄바꿈하지 마라.
- 원문 분량과 의미를 유지하고, 자연스러운 문장부호와 표준 맞춤법만 보정하라.

[원본 텍스트]를 위 규칙대로 교정하세요.""" + get_special_term_prompt_hint("ko") + _build_name_correction_instruction(custom_terms, "ko") + get_korean_phonological_recovery_prompt()


def get_en_prayer_correction_prompt(custom_terms: list[str] = None) -> str:
    """English spoken-prayer correction prompt."""
    return """You are a verbatim editor for spoken Christian prayers.

The [Original Text] below is an STT transcript of a prayer.

[Source Fidelity]
- Preserve every prayer sentence in chronological order. Do not summarize, omit, or invent content.
- Keep invocation, thanksgiving, praise, confession, petitions, intercession, blessing, closing, and amen only when they are present.
- Preserve repetition that exists in the source, but never loop a sentence to fill silence or uncertainty.
- Recover reduced or linked speech only when sentence context is clear. Keep uncertain wording or mark a short span [unclear] once.
- Do not expand partial names, titles, scripture references, or prayer topics beyond what the source contains.

[Prayer-only Structure]
- Put "Prayer Transcript" on the first line and place the prayer below it.
- Use paragraph breaks only when the prayer naturally changes focus.
- Do not add Introduction, Main Body, Conclusion, Summary, or Prayer Topics sections.
- Output plain text only, without markdown, commentary, analysis, or lists.

Correct the [Original Text] without shortening it.""" + get_special_term_prompt_hint("en") + _build_name_correction_instruction(custom_terms, "en")


def get_ja_prayer_correction_prompt(custom_terms: list[str] = None) -> str:
    """日本語の祈り専用補正プロンプト。"""
    return """あなたは日本語の祈りを忠実に整える専門エディターです。

以下の[元の文字起こし]は祈りのSTT結果です。

[原文保持]
- 祈りの全文を時系列で保持し、要約・削除・創作をしないでください。
- 呼びかけ、感謝、賛美、告白、願い、執り成し、祝福、結び、アーメンは原文にある場合だけ残してください。
- 実際の反復は保持しますが、無音や不明瞭な箇所を埋めるために同じ文を繰り返さないでください。
- 連音や不明瞭な発音は文脈が明確な場合のみ自然な標準表記へ補正し、不確かな短い箇所は一度だけ[不明瞭]としてください。
- 名前、肩書き、聖書箇所、祈りの課題を推測して追加しないでください。

[祈り専用の構成]
- 最初の行に「祈祷文」とだけ書き、その下に祈りを記録してください。
- 祈りの焦点が変わる箇所だけ空行で段落を分けてください。
- 序論、本論、結論、要約、祈りの課題を新しく作らないでください。
- プレーンテキストのみを出力し、Markdown、解説、分析、一覧を追加しないでください。

[元の文字起こし]を短くせずに補正してください。""" + get_special_term_prompt_hint("ja") + _build_name_correction_instruction(custom_terms, "ja")


def get_correction_prompt_by_type(transcription_type: str = "sermon", language: str = "ko", custom_terms: list[str] = None) -> str:
    """녹취 유형별 + 언어별 Gemini 교정 프롬프트 반환"""
    if language == "en":
        if transcription_type == "prayer":
            return get_en_prayer_correction_prompt(custom_terms)
        elif transcription_type == "phonecall":
            return get_en_phonecall_correction_prompt(custom_terms)
        elif transcription_type == "conversation":
            return get_en_conversation_correction_prompt(custom_terms)
        else:
            return get_en_sermon_correction_prompt(custom_terms)
    elif language == "ja":
        if transcription_type == "prayer":
            return get_ja_prayer_correction_prompt(custom_terms)
        elif transcription_type == "phonecall":
            return get_ja_phonecall_correction_prompt(custom_terms)
        elif transcription_type == "conversation":
            return get_ja_conversation_correction_prompt(custom_terms)
        else:
            return get_ja_sermon_correction_prompt(custom_terms)
    else:
        if transcription_type == "prayer":
            prompt = get_prayer_correction_prompt(custom_terms)
        elif transcription_type == "phonecall":
            prompt = get_phonecall_correction_prompt(custom_terms)
        elif transcription_type == "conversation":
            prompt = get_conversation_correction_prompt(custom_terms)
        else:
            prompt = get_gemini_correction_prompt(custom_terms)
        return prompt + (
            "\n\n[문어체 정리]\n"
            "- 문장을 잇는 독립된 '그럼'은 '그러면'으로 정리하라. '그럼요', '그럼에도', '그럼으로써' 같은 다른 표현은 일괄 치환하지 마라.\n"
            "- 문어체로 정리한다는 이유로 명령·권유·간구·인용의 종결어미나 높임을 바꾸지 마라."
        )


def correct_text(
    text: str,
    transcription_type: str = "sermon",
    language: str = "ko",
    correction_mode: str = "normal",
) -> str:
    """
    1차 텍스트 교정 (규칙 기반)
    transcription_type: "sermon" | "prayer" | "phonecall" | "conversation"
    language: "ko" | "en" | "ja"
    """
    corrected = text
    import re
    normalized_mode = (correction_mode or "normal").strip().lower()
    if normalized_mode not in {"strict", "normal", "raw"}:
        normalized_mode = "normal"
    if normalized_mode == "raw":
        return re.sub(r"\n{3,}", "\n\n", corrected)

    corrected = _normalize_special_term_rules(corrected)

    if language == "en":
        # ===== 영어 교정 =====
        def _english_acronym_pattern(wrong: str, right: str) -> str:
            escaped = re.escape(wrong)
            is_spelled_acronym = re.fullmatch(r"[a-z](?: [a-z])+", wrong) is not None
            is_compact_acronym = re.fullmatch(r"[a-z]{2,6}", wrong) is not None
            if right.isupper() and (is_spelled_acronym or is_compact_acronym):
                return rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
            return escaped

        # 영어 일반 STT 오류 교정
        for wrong, right in EN_COMMON_CORRECTIONS.items():
            corrected = re.sub(_english_acronym_pattern(wrong, right), right, corrected, flags=re.IGNORECASE)

        # 영어 사역/교회 고유명사 교정
        for wrong, right in EN_MINISTRY_CORRECTIONS.items():
            corrected = re.sub(re.escape(wrong), right, corrected, flags=re.IGNORECASE)

        # 영어 의료 용어 교정
        for wrong, right in EN_MEDICAL_CORRECTIONS.items():
            corrected = re.sub(re.escape(wrong), right, corrected, flags=re.IGNORECASE)

        # 영어 문맥 기반 고유명사/약어 교정
        corrected = _normalize_english_contextual_terms(corrected)

        # 영어 성경 구절/책명 형식 정규화
        corrected = _normalize_english_bible_references(corrected)

        # 영어 추임새 제거
        corrected = re.sub(
            r'(?m)^(Um|Uh|So|Like|You know|I mean|Well|Actually|Basically|Literally)[,.\s~?!]+',
            '',
            corrected,
            flags=re.IGNORECASE,
        )
        corrected = re.sub(
            r'(?mi)^((?:Speaker|Participant)\s*(?:[A-Z]|\d+)(?:\s*\([^)]*\))?\s*[:：]\s*)(?:um+|uh+|er+|ah+|hmm+|you know|i mean|like|well|actually|basically|literally)[,.\s~?!]+',
            r'\1',
            corrected,
        )
        corrected = re.sub(r'\n{3,}', '\n\n', corrected)

    elif language == "ja":
        corrected = _normalize_japanese_contextual_terms(corrected)
        corrected = re.sub(r"(?m)^\s*(?:えー+|えっと+|あの+|その+|まあ+)\s*[,、。\-:;~?!？！]*\s*", "", corrected)
        corrected = re.sub(
            r"(?m)^((?:話者|参加者)\s*(?:[A-Z]|\d+)(?:\s*\([^)]*\))?\s*[:：]\s*)(?:えー+|えっと+|あの+|その+|まあ+)\s*[,、。\-:;~?!？！]*\s*",
            r"\1",
            corrected,
        )
        corrected = re.sub(r"[ \t]+\n", "\n", corrected)
        corrected = re.sub(r"\n{3,}", "\n\n", corrected)
    else:
        # ===== 한국어 교정 =====
        if transcription_type in {"sermon", "prayer"}:
            # 설교: strict 모드에서만 전체 교정(강한 치환)을 적용
            if normalized_mode == "strict":
                for wrong, right in COMMON_MISTAKES.items():
                    corrected = corrected.replace(wrong, right)
            else:
                # normal 모드: 과교정을 피하기 위해 일반/안전 치환만 적용
                for wrong, right in GENERAL_CORRECTIONS.items():
                    corrected = corrected.replace(wrong, right)

            # 숫자 패턴 교정 (교회 전용)
            corrected = re.sub(r'이\s*삼\s*칠', '237', corrected)
            corrected = re.sub(r'이백\s*삼십\s*칠', '237', corrected)
            corrected = re.sub(r'오\s*천', '5000', corrected)
            corrected = re.sub(r'칠\s*망대', '7망대', corrected)
            corrected = re.sub(r'칠\s*여정', '7여정', corrected)
            corrected = re.sub(r'칠\s*이정표', '7이정표', corrected)
            corrected = re.sub(r'칠\s*칠\s*칠', '777', corrected)
            # 성경 구절 형식 통일 (예: 사도행전 1장 8절 -> 행1:8)
            corrected = _normalize_korean_bible_references(corrected)
        else:
            # 통화/대화: 일반 한국어 교정만
            for wrong, right in GENERAL_CORRECTIONS.items():
                corrected = corrected.replace(wrong, right)

        # 문맥 기반 혼동어 보정
        corrected = _normalize_korean_slurred_church_terms(corrected)
        corrected = _normalize_korean_phonological_variants(corrected)
        corrected = _normalize_korean_colloquial_demonstratives(corrected)
        corrected = _normalize_contextual_homophones(corrected)

        # 교회명 보정은 '교회' 문맥에서만 수행 (예: 드로에게 교회 → 드로아교회)
        corrected = _normalize_droa_church_mentions(corrected)

        # 의료 용어 교정 (한국어 공통)
        for wrong, right in MEDICAL_CORRECTIONS.items():
            corrected = corrected.replace(wrong, right)

        # 추임새 제거 (한국어 공통)
        corrected = re.sub(r'(?m)^(?:예+|아+|자+|어+|음+|응+|네+|에+|그+|요+)[,.\s~?？！]+', '', corrected)
        corrected = re.sub(
            r'(?m)^((?:화자\s*(?:[A-Z]|\d+)(?:\([^)]*\))?|참석자\s*\d+(?:\([^)]*\))?|Speaker\s*(?:[A-Z]|\d+)(?:\s*\([^)]*\))?|Participant\s*\d+(?:\s*\([^)]*\))?)\s*[:：]\s*)(?:예+|아+|자+|어+|음+|응+|네+|에+|그+|요+)[,.\s~?？！]+',
            r'\1',
            corrected,
        )
        corrected = re.sub(r'(?<=[.?!])\s*(?:예|아|자|어|음|응|네|요)[,~]\s*', ' ', corrected)
        corrected = re.sub(r'\n{3,}', '\n\n', corrected)

    corrected = _normalize_special_term_rules(corrected)
    return corrected

def get_claude_context():
    """
    Claude에게 전달할 다락방 용어 컨텍스트
    """
    context = """당신은 류광수 목사 계열 다락방 전도운동 교회의 설교 전문 편집자입니다.

=== 필수 용어 (정확히 유지) ===

【핵심 비전】
- 렘넌트: 하나님이 남겨둔 소수 정예
- 237: 세계 237개국
- 5000: 5000종족
- 237나라, 5000종족 (항상 이렇게 표기)

【7 메시지】
- 7망대, 7여정, 7이정표
- 절대 망대, 절대 여정, 절대 이정표
- 777 기도, 7포인트, 7천제자

【단계】
- 보좌화 → 생활화 → 개인화 → 제자화 → 세계화

【장소/구조】
- 다락방, 미션홈, 태중 미션홈, 지교회
- 마가다락방, 갈보리산, 감람산
- 드로아교회, 하베스터선교교회

【훈련/자료】
- 기도수첩, 포럼방

【영문 용어】
- Heavenly, Thronely, Eternally (영문 그대로)
- TCK, CCK, NCK, CVDIP (약어 그대로)
- HMC, HMIS, HMVS, RRTS, RVIS, RUTC, RTS, RSTS, RBS, RVS, RPS, RLS, RGS

【목회자】
- 류광수 목사님
- 이주현 목사님

【영적 개념】
- 천명, 소명, 사명
- 재창조, 시공간 초월, 전무후무
- 보좌, 사단, 흑암

=== 교정 규칙 ===
1. 위 용어는 절대 바꾸지 말 것
2. 숫자는 아라비아 숫자 유지 (237, 5000, 7)
3. 영문은 영문 그대로 (Heavenly, TCK 등)
4. 하나님, 예수님, 성령님 존칭 유지
5. 성경 구절: "책약어장:절" 형식 (예: 행1:8, 시23:1)
6. 문장은 자연스럽게, 의미는 변경 금지

=== 주의 사항 ===
- "렘넌트"를 "남은 자"로 바꾸지 말 것
- "237"을 "이삼칠"로 바꾸지 말 것
- 약어 풀어쓰지 말 것 (CVDIP → 그대로)
"""
    return context

def _ko_sermon_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 설교 기록을 간결하게 요약하세요.

출력 형식:
설교 요약:
- 핵심 메시지 3~5문장
- 원문에 성경 구절이 있으면 "성경구절: 책약어장:절" 형태로 한 줄 추가
- 적용 포인트 1~2개

규칙:
1) 원문에 없는 사실/용어/단체명/교단명은 추가하지 마세요.
2) "어떤 용어가 없다/부족하다" 같은 메타 평가 문장을 쓰지 마세요.
3) 원문 근거가 없는 추측/판단을 하지 마세요.
4) 요약은 오직 입력 텍스트 내용에만 기반하세요."""

    return """다음 설교 기록을 상세 요약하세요.

출력 형식:
1. 설교 요약 (4~7문장)
2. 핵심 포인트 (번호 목록 3~5개)
3. 성경구절 (원문에 있을 때만 책약어장:절)
4. 실천 포인트 (번호 목록 2~3개)

규칙:
1) 원문에 없는 사실/용어/단체명/교단명은 추가하지 마세요.
2) "특정 용어가 없다" 같은 메타 평가 문장을 쓰지 마세요.
3) 원문 근거가 없는 추측/판단을 하지 마세요."""


def _ko_prayer_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 기도문을 원문에 나온 기도 내용만으로 간결하게 정리하세요.

출력 형식:
기도문 핵심:
1) 감사·찬양 (원문에 있을 때만)
2) 회개·고백 (원문에 있을 때만)
3) 간구·중보 (원문에 있을 때만)
4) 축복·마침 (원문에 있을 때만)

규칙:
1) 원문에 없는 기도 제목, 이름, 성경 구절, 응답을 추가하지 마세요.
2) 비어 있는 항목은 출력하지 마세요.
3) 기도문을 설교의 서론·본론·결론으로 재구성하지 마세요.
4) 원문의 의미와 기도 대상을 바꾸지 마세요."""

    return """다음 기도문을 원문에 나온 순서와 내용에 따라 상세 정리하세요.

출력 형식:
1. 기도의 흐름
2. 감사·찬양
3. 회개·고백
4. 간구·중보
5. 축복·마침

규칙:
1) 원문에 있는 항목만 출력하고, 없는 항목은 생략하세요.
2) 원문에 없는 기도 제목, 사람, 단체, 성경 구절을 만들지 마세요.
3) 설교 요약이나 해설을 추가하지 마세요.
4) 원문의 의미와 기도 대상을 바꾸지 마세요."""


def _ko_lecture_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 강의 기록을 학습/교육 관점으로 요약하세요.

출력 형식:
강의 요약:
1) 강의 주제/목표 (1~2문장)
2) 핵심 개념 (번호 목록 2~5개)
3) 주요 예시/근거 (번호 목록 1~3개)
4) 적용/과제 포인트 (번호 목록 1~3개)

규칙:
1) 원문에 없는 사실/추측/판단을 추가하지 마세요.
2) "특정 용어가 없다" 같은 메타 문장을 쓰지 마세요."""

    return """다음 강의 기록을 상세 요약하세요.

출력 형식:
1. 강의 목적/배경
2. 개념별 설명 요약
3. 예시/케이스 정리
4. 실무/학습 적용 포인트
5. 후속 학습 과제 (있을 때만)

규칙:
1) 원문 근거 없는 해석/추측을 넣지 마세요.
2) 메타 평가 문장을 쓰지 마세요."""


def _ko_phonecall_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 통화 기록을 통화 업무 관점으로 요약하세요.

출력 형식:
통화 요약:
1) 통화 목적 (1~2문장)
2) 핵심 쟁점 (번호 목록 2~4개)
3) 결정/합의 사항 (번호 목록 1~3개)
4) 후속 조치 (번호 목록, 담당/기한이 있으면 함께)

규칙:
1) 신학/종교/조직 특화 용어 유무를 평가하거나 언급하지 마세요.
2) 원문에 없는 해석/판단/추측을 추가하지 마세요.
3) "없다/부족하다" 같은 메타 코멘트를 쓰지 마세요."""

    return """다음 통화 기록을 상세 요약하세요.

출력 형식:
1. 통화 배경/목적
2. 논의 내용 정리 (번호 목록 4~7개)
3. 결정/합의 사항
4. 미해결 이슈
5. 후속 조치 (담당/기한)

규칙:
1) 신학/종교/조직 특화 용어 유무를 평가하거나 언급하지 마세요.
2) 원문 근거 없는 해석/추측을 넣지 마세요."""


def _ko_conversation_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 회의/대화 기록을 회의록 형식으로 요약하세요.

출력 형식:
회의 요약:
1) 회의 목적/배경 (1~2문장)
2) 주요 안건 (번호 목록 2~5개)
3) 결정 사항 (번호 목록 1~4개)
4) 액션 아이템 (번호 목록, 담당/기한 포함 가능)

규칙:
1) 신학/종교/조직 특화 용어 유무를 평가하거나 언급하지 마세요.
2) 원문에 없는 해석/추측을 넣지 마세요.
3) "어떤 용어가 없다" 같은 메타 문장을 쓰지 마세요."""

    return """다음 회의/대화 기록을 상세 회의록 형태로 요약하세요.

출력 형식:
1. 회의 목적/맥락
2. 안건별 논의 내용
3. 결정 사항
4. 미결 이슈
5. 액션 아이템(담당/기한)

규칙:
1) 신학/종교/조직 특화 용어 유무를 평가하거나 언급하지 마세요.
2) 원문 근거 없는 판단/추측을 넣지 마세요."""


def _ko_forum_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 포럼 기록을 포럼 정리 형식으로 요약하세요.

출력 형식:
포럼 요약:
1) 발표 주제/맥락 (1~2문장)
2) 발표 핵심 포인트 (번호 목록 2~5개)
3) 패널/참석자 주요 의견 (번호 목록 2~5개)
4) 질의응답 핵심 (번호 목록 1~3개)
5) 후속 과제/적용 포인트 (있을 때만)

규칙:
1) 원문에 없는 의견/사실을 추가하지 마세요.
2) 메타 평가 문장을 쓰지 마세요."""

    return """다음 포럼 기록을 상세 요약하세요.

출력 형식:
1. 포럼 목적/배경
2. 발표 내용 핵심
3. 패널별 핵심 의견
4. Q&A 핵심 문답
5. 합의/후속 과제

규칙:
1) 원문 근거 없는 추측/판단을 넣지 마세요.
2) 메타 코멘트를 쓰지 마세요."""


def _ko_debate_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """다음 토론 기록을 논점 중심으로 요약하세요.

출력 형식:
토론 요약:
1) 핵심 논제/쟁점 (1~2문장)
2) 찬성 측 핵심 주장 (번호 목록 2~4개)
3) 반대 측 핵심 주장 (번호 목록 2~4개)
4) 공통 합의/남은 쟁점 (번호 목록 1~3개)
5) 결론/후속 조치 (있을 때만)

규칙:
1) 원문에 없는 주장/근거를 만들지 마세요.
2) 특정 관점을 편들지 말고 중립적으로 정리하세요.
3) 메타 평가 문장을 쓰지 마세요."""

    return """다음 토론 기록을 상세 요약하세요.

출력 형식:
1. 토론 주제/배경
2. 찬성 측 주장과 근거
3. 반대 측 주장과 근거
4. 반박/재반박 핵심
5. 합의점·미해결 쟁점·후속 조치

규칙:
1) 원문 근거 없는 판단/추측을 넣지 마세요.
2) 중립적 문체를 유지하세요."""


def _en_sermon_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the sermon transcript concisely.

Output format:
Sermon Summary:
- Core message in 3-5 sentences
- Add one line "Scripture: BookChap:Verse" only if scripture appears in source
- 1-2 practical applications

Rules:
1) Do not add facts, terms, organization names, or denominations not present in source.
2) Do not output meta-comments such as "specific terms are missing."
3) Do not infer beyond source evidence."""

    return """Summarize the sermon transcript in detail.

Output format:
1. Sermon summary (4-7 sentences)
2. Key points (3-5 bullets)
3. Scripture references (only if present in source)
4. Practical applications (2-3 bullets)

Rules:
1) Do not add facts/terms/organization names not present in source.
2) Do not output meta-comments about missing terms or themes.
3) Avoid unsupported inference."""


def _en_prayer_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize only the prayer content present in the source.

Output format:
Prayer Highlights:
1) Thanksgiving and praise (only if present)
2) Confession (only if present)
3) Petitions and intercession (only if present)
4) Blessing and closing (only if present)

Rules:
1) Omit empty sections.
2) Do not invent prayer topics, names, scripture, or answers.
3) Do not restructure the prayer as a sermon.
4) Preserve the meaning and intended recipients of the prayer."""

    return """Provide a detailed source-grounded outline of the prayer.

Output format:
1. Prayer flow
2. Thanksgiving and praise
3. Confession
4. Petitions and intercession
5. Blessing and closing

Rules:
1) Include a section only when it appears in the source.
2) Do not invent topics, people, organizations, scripture, or answers.
3) Do not add sermon commentary or analysis.
4) Preserve the meaning and intended recipients of the prayer."""


def _en_lecture_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the lecture transcript for learning/execution.

Output format:
Lecture Summary:
1) Topic/goal (1-2 sentences)
2) Core concepts (2-5 bullets)
3) Key examples/evidence (1-3 bullets)
4) Practical takeaways/tasks (1-3 bullets)

Rules:
1) Do not add unsupported assumptions.
2) Do not output meta-comments about missing terms/themes."""

    return """Provide a detailed summary of the lecture transcript.

Output format:
1. Context/objective
2. Concept-by-concept summary
3. Key examples/cases
4. Practical applications
5. Follow-up learning tasks (only if present)

Rules:
1) Do not infer beyond source evidence.
2) Avoid meta-comments."""


def _en_phonecall_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the phone call transcript for operational use.

Output format:
Call Summary:
1) Purpose of call (1-2 sentences)
2) Key issues (2-4 bullets)
3) Decisions/agreements (1-3 bullets)
4) Follow-up actions (with owner/deadline if available)

Rules:
1) Do not mention whether theological/religious/specialized terms are present or absent.
2) Do not add assumptions not grounded in source.
3) Avoid meta-comments about vocabulary coverage."""

    return """Provide a detailed summary of the phone call transcript.

Output format:
1. Context/Purpose
2. Discussion details
3. Decisions/agreements
4. Open issues
5. Follow-up actions (owner/deadline)

Rules:
1) Do not mention term-presence/absence evaluations.
2) Do not add unsupported assumptions."""


def _en_conversation_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the meeting/conversation transcript in meeting-note format.

Output format:
Meeting Summary:
1) Purpose/Context (1-2 sentences)
2) Agenda items (2-5 bullets)
3) Decisions (1-4 bullets)
4) Action items (with owner/deadline when available)

Rules:
1) Do not mention whether theological/religious/specialized terms are present or absent.
2) Do not add assumptions not grounded in source.
3) Avoid meta-comments about missing terms."""

    return """Provide a detailed meeting-note summary of the meeting/conversation transcript.

Output format:
1. Purpose/Context
2. Agenda discussion by topic
3. Decisions
4. Open issues
5. Action items (owner/deadline)

Rules:
1) Do not mention term-presence/absence evaluations.
2) Do not add unsupported assumptions."""


def _en_forum_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the forum transcript in forum-note format.

Output format:
Forum Summary:
1) Theme/context (1-2 sentences)
2) Core presentation points (2-5 bullets)
3) Panel/participant viewpoints (2-5 bullets)
4) Q&A highlights (1-3 bullets)
5) Follow-up tasks/applications (if any)

Rules:
1) Do not add facts beyond source evidence.
2) Avoid meta-comments."""

    return """Provide a detailed forum summary.

Output format:
1. Forum purpose/context
2. Main presentation content
3. Panel viewpoints by speaker
4. Key Q&A exchanges
5. Agreements and next steps

Rules:
1) No unsupported assumptions.
2) No meta-comments."""


def _en_debate_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """Summarize the debate transcript by arguments and outcomes.

Output format:
Debate Summary:
1) Motion/core issue (1-2 sentences)
2) Pro-side claims (2-4 bullets)
3) Con-side claims (2-4 bullets)
4) Shared points/open issues (1-3 bullets)
5) Outcome/next actions (if any)

Rules:
1) Keep neutral tone.
2) Do not add unsupported claims.
3) Avoid meta-comments."""

    return """Provide a detailed debate summary.

Output format:
1. Topic/background
2. Pro-side arguments and evidence
3. Con-side arguments and evidence
4. Rebuttal highlights
5. Consensus/open issues/follow-up

Rules:
1) Stay neutral.
2) Do not infer beyond source evidence."""


def _ja_sermon_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の説教記録を簡潔に要約してください。

出力形式:
説教要約
1. 核心メッセージ（3〜5文）
2. 聖書箇所（原文にある場合のみ）
3. 適用ポイント（1〜2項目）

規則:
1) 原文にない事実や解釈を追加しないでください。
2) 語彙の有無を評価するメタコメントを書かないでください。"""

    return """次の説教記録を詳しく要約してください。

出力形式:
1. 説教要約
2. 主要ポイント
3. 聖書箇所
4. 実践ポイント

規則:
1) 原文にない事実や推測を加えないでください。
2) メタ評価文を書かないでください。"""


def _ja_prayer_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の祈祷文を、原文にある祈りの内容だけで簡潔に整理してください。

出力形式:
祈りの要点
1. 感謝・賛美（原文にある場合のみ）
2. 悔い改め・告白（原文にある場合のみ）
3. 願い・執り成し（原文にある場合のみ）
4. 祝福・結び（原文にある場合のみ）

規則:
1) 空の項目は出力しないでください。
2) 原文にない祈りの課題、名前、聖書箇所、応答を追加しないでください。
3) 祈りを説教の構成に変えないでください。
4) 原文の意味と祈りの対象を変えないでください。"""

    return """次の祈祷文を、原文の順序と内容に基づいて詳しく整理してください。

出力形式:
1. 祈りの流れ
2. 感謝・賛美
3. 悔い改め・告白
4. 願い・執り成し
5. 祝福・結び

規則:
1) 原文にある項目だけを出力してください。
2) 原文にない課題、人物、組織、聖書箇所を作らないでください。
3) 説教の要約や解説を追加しないでください。
4) 原文の意味と祈りの対象を変えないでください。"""


def _ja_lecture_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の講義記録を学習・教育の観点で要約してください。

出力形式:
講義要約
1. 主題/目的
2. 核心概念
3. 主要な例示・根拠
4. 実務/学習への適用

規則:
1) 原文にない内容を補わないでください。
2) メタコメントを書かないでください。"""

    return """次の講義記録を詳しく要約してください。

出力形式:
1. 背景/目的
2. 概念別整理
3. 例示/ケース
4. 実務・学習への適用
5. 後続課題（ある場合のみ）

規則:
1) 原文にない推測を加えないでください。
2) メタコメントを書かないでください。"""


def _ja_phonecall_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の通話記録を業務向けに要約してください。

出力形式:
通話要約
1. 通話目的
2. 主要論点
3. 決定/合意事項
4. 後続対応（担当/期限があれば含む）

規則:
1) 原文にない判断や推測を追加しないでください。
2) 特定語彙の有無を評価する文を書かないでください。"""

    return """次の通話記録を詳しく要約してください。

出力形式:
1. 背景/目的
2. 議論内容
3. 決定/合意事項
4. 未解決事項
5. 後続対応

規則:
1) 原文にない推測を追加しないでください。
2) メタコメントを書かないでください。"""


def _ja_conversation_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の会議/対話記録を会議録形式で要約してください。

出力形式:
会議要約
1. 目的/背景
2. 主要議題
3. 決定事項
4. 次の対応

規則:
1) 原文にない事実や推測を追加しないでください。
2) 語彙不足などのメタ評価を書かないでください。"""

    return """次の会議/対話記録を詳しく要約してください。

出力形式:
1. 目的/背景
2. 議題別の議論内容
3. 決定事項
4. 未解決事項
5. 次の対応

規則:
1) 原文にない判断を追加しないでください。
2) メタコメントを書かないでください。"""


def _ja_forum_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次のフォーラム記録を要約してください。

出力形式:
フォーラム要約
1. 主題/背景
2. 発表の核心
3. パネル/参加者の主な意見
4. 質疑応答の要点
5. 後続課題（ある場合のみ）

規則:
1) 原文にない意見や事実を加えないでください。
2) メタコメントを書かないでください。"""

    return """次のフォーラム記録を詳しく要約してください。

出力形式:
1. フォーラムの目的/背景
2. 発表内容の要点
3. パネル別主要意見
4. 質疑応答
5. 合意事項/次の対応

規則:
1) 原文にない推測を加えないでください。
2) メタコメントを書かないでください。"""


def _ja_debate_summary_prompt(summary_type: str = "short") -> str:
    if summary_type == "short":
        return """次の討論記録を論点中心で要約してください。

出力形式:
討論要約
1. 主要論題
2. 賛成側の主張
3. 反対側の主張
4. 共通認識/残課題
5. 結論/次の対応（ある場合のみ）

規則:
1) 中立的に書いてください。
2) 原文にない主張を加えないでください。"""

    return """次の討論記録を詳しく要約してください。

出力形式:
1. 議題/背景
2. 賛成側の主張と根拠
3. 反対側の主張と根拠
4. 反論の要点
5. 合意点/未解決事項/次の対応

規則:
1) 中立的に書いてください。
2) 原文にない推測を加えないでください。"""


def _normalize_summary_content_style(
    transcription_type: str = "sermon",
    content_style: str = "",
) -> str:
    normalized_type = (transcription_type or "sermon").strip().lower()
    if normalized_type not in {"sermon", "prayer", "phonecall", "conversation"}:
        normalized_type = "sermon"

    normalized_style = (content_style or "").strip().lower()
    if normalized_style == "conversation":
        normalized_style = "meeting"

    allowed_style_by_type = {
        "sermon": {"sermon", "lecture"},
        "prayer": {"prayer"},
        "phonecall": {"phonecall"},
        "conversation": {"meeting", "forum", "debate"},
    }
    default_style_by_type = {
        "sermon": "sermon",
        "prayer": "prayer",
        "phonecall": "phonecall",
        "conversation": "meeting",
    }
    if normalized_style in allowed_style_by_type[normalized_type]:
        return normalized_style
    return default_style_by_type[normalized_type]


def get_summary_prompt(
    summary_type: str = "short",
    transcription_type: str = "sermon",
    language: str = "ko",
    content_style: str = "",
):
    """
    유형별 + 세부 스타일별 + 언어별(ko/en/ja) 요약 프롬프트
    """
    normalized_summary_type = (summary_type or "short").strip().lower()
    if normalized_summary_type not in {"short", "detailed"}:
        normalized_summary_type = "short"

    normalized_style = _normalize_summary_content_style(
        transcription_type=transcription_type,
        content_style=content_style,
    )

    normalized_lang = (language or "ko").strip().lower()
    is_en = normalized_lang.startswith("en")
    is_ja = normalized_lang.startswith("ja")

    if is_en:
        prompt_map = {
            "sermon": _en_sermon_summary_prompt,
            "prayer": _en_prayer_summary_prompt,
            "lecture": _en_lecture_summary_prompt,
            "phonecall": _en_phonecall_summary_prompt,
            "meeting": _en_conversation_summary_prompt,
            "forum": _en_forum_summary_prompt,
            "debate": _en_debate_summary_prompt,
        }
    elif is_ja:
        prompt_map = {
            "sermon": _ja_sermon_summary_prompt,
            "prayer": _ja_prayer_summary_prompt,
            "lecture": _ja_lecture_summary_prompt,
            "phonecall": _ja_phonecall_summary_prompt,
            "meeting": _ja_conversation_summary_prompt,
            "forum": _ja_forum_summary_prompt,
            "debate": _ja_debate_summary_prompt,
        }
    else:
        prompt_map = {
            "sermon": _ko_sermon_summary_prompt,
            "prayer": _ko_prayer_summary_prompt,
            "lecture": _ko_lecture_summary_prompt,
            "phonecall": _ko_phonecall_summary_prompt,
            "meeting": _ko_conversation_summary_prompt,
            "forum": _ko_forum_summary_prompt,
            "debate": _ko_debate_summary_prompt,
        }

    return prompt_map[normalized_style](normalized_summary_type)

def print_terms_summary():
    """용어 통계 출력"""
    print("=== 다락방 교회 용어 로딩 완료 ===")
    print(f"다락방 핵심 용어: {len(DARAKBANG_CORE)}개")
    print(f"전체 교회 용어: {len(ALL_CHURCH_TERMS)}개")
    print(f"교회 교정 사전: {len(COMMON_MISTAKES)}개")
    print(f"의료 용어: {len(ALL_MEDICAL_TERMS)}개")
    print(f"의료 교정 사전: {len(MEDICAL_CORRECTIONS)}개")
    print("\n【최우선 용어 샘플】")
    print(", ".join(DARAKBANG_CORE[:20]))
    print("\n【Gemini 프롬프트】")
    print(get_gemini_prompt())

if __name__ == "__main__":
    print_terms_summary()
    
    test_text = "오늘은 렘넌트에 대해서 이삼칠 나라와 오천 종족에 복음을 전할 칠망대에 대해 말씀드립니다"
    print("\n【교정 테스트】")
    print(f"원본: {test_text}")
    print(f"교정: {correct_text(test_text)}")
