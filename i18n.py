"""Display translations only. Canonical CSV data, IDs and callback values stay Chinese."""
EN = "en"
ZH = "zh"
LANGUAGES = (ZH, EN)

def language(value):
    return EN if value == EN else ZH

def tr(lang, zh, en):
    return en if language(lang) == EN else zh

ROLE_EN = {"家長":"Parent", "兒童":"Child", "學校":"School"}
FIELD_EN = {
    "time":"Available time", "budget":"Budget", "energy":"Energy level",
    "location":"Setting", "purpose":"Goal", "age":"Age", "interest":"Interests",
    "screen":"Daily screen time", "game":"Game preferences", "theme":"Class theme",
    "parent_other":"Other needs", "child_other":"Other needs", "region":"City / district",
}
OPTION_EN = {
    "疲累":"Tired", "普通":"Moderate", "充足":"High",
    "室內":"Indoor", "戶外":"Outdoor", "皆可":"Either",
    "放鬆":"Relaxation", "學習":"Learning", "運動":"Sports",
    "親子互動":"Family bonding", "自由探索":"Free exploration",
    "自然":"Nature", "動物":"Animals", "繪畫":"Drawing", "音樂":"Music",
    "科學":"Science", "閱讀":"Reading", "積木":"Blocks", "探索":"Exploration",
    "1 小時以下":"Under 1 hour","1–2 小時":"1–2 hours",
    "2–4 小時":"2–4 hours","4 小時以上":"Over 4 hours",
    "冒險":"Adventure","收集":"Collecting","建造":"Building","益智":"Puzzles",
    "競技":"Competition","角色扮演":"Role-play","無特定偏好":"No preference",
    "自然生態":"Nature & ecology","數學邏輯":"Math & logic","語文閱讀":"Language & reading",
    "藝術創作":"Creative arts","健康運動":"Health & sports",
    "生活科學":"Everyday science","社會文化":"Society & culture","無特定主題":"No specific theme",
}
ACTIVITY_EN = {
    "公園昆蟲觀察":"Insect Discovery in the Park",
    "自然手繪圖鑑":"Illustrated Nature Journal",
    "家庭積木挑戰":"Family Building Block Challenge",
    "親子圖書館閱讀":"Family Library Reading",
    "戶外球類運動":"Outdoor Ball Games",
    "居家科學小實驗":"Simple Science Experiments at Home",
    "親子美術創作":"Family Art Creation",
    "社區尋寶探險":"Neighborhood Treasure Hunt",
    "家庭桌遊挑戰":"Family Board Game Challenge",
    "親子音樂創作":"Family Music Making",
    "博物館探索":"Museum Exploration",
    "親子烘焙":"Family Baking",
    "植物種植與觀察":"Planting and Observing Plants",
    "親子單車探索":"Family Bicycle Exploration",
    "故事角色扮演":"Story Role-play",
}
SAFETY_EN = {
    "成人陪同，不觸碰未知昆蟲":"An adult should accompany the child; do not touch unknown insects.",
    "使用適齡畫具":"Use age-appropriate drawing supplies.",
    "避免幼兒誤吞小零件":"Prevent young children from swallowing small pieces.",
    "確認開館時間":"Check the library's opening hours.",
    "補水並注意場地":"Stay hydrated and check that the playing area is safe.",
    "成人陪同，僅使用安全材料":"An adult should supervise; use only safe materials.",
    "使用無毒材料":"Use non-toxic materials.",
    "成人陪同，注意交通":"An adult should accompany the child; watch for traffic.",
    "選擇適齡桌遊":"Choose an age-appropriate board game.",
    "保持適當音量":"Keep the volume at a comfortable level.",
    "確認開館與票價":"Check opening hours and ticket prices.",
    "成人操作烤箱，確認過敏原":"Adults should operate the oven; check for allergens.",
    "選擇無毒植物":"Choose non-toxic plants.",
    "戴安全帽，選擇安全路線":"Wear helmets and choose a safe cycling route.",
    "尊重兒童參與意願":"Respect the child's choice about participating.",
}
EXCLUSION_EN = {"時間不足":"Insufficient time","超出預算":"Over budget",
                "年齡不符":"Age mismatch","地點不符":"Setting mismatch"}
DIRECTION_EN = {"family":"Family & child preferences", "learning":"Learning & resources",
                "feasibility":"Feasibility & constraints"}
DIRECTION_ZH = {"family":"家庭與兒童", "learning":"學習與資源","feasibility":"可行性與限制"}

def role_label(role, lang):
    return ROLE_EN.get(role, role) if language(lang) == EN else role

def field_label(field, lang):
    if language(lang) == EN:
        return FIELD_EN[field]
    from agents import FORM_FIELDS
    return FORM_FIELDS[field][1]

def option_label(value, lang):
    return OPTION_EN.get(value, value) if language(lang) == EN else value

def activity_name(value, lang):
    return ACTIVITY_EN.get(value, value) if language(lang) == EN else value

def base_safety(value, lang):
    # Preserve unknown edited CSV text rather than guessing its meaning.
    return SAFETY_EN.get(value, value) if language(lang) == EN else value

def excluded_label(value, lang):
    return ", ".join(EXCLUSION_EN.get(x,x) for x in value.split("、")) if language(lang)==EN and value else value

def direction_label(value, lang):
    return (DIRECTION_EN if language(lang)==EN else DIRECTION_ZH)[value]
