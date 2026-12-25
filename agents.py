from pathlib import Path
import pandas as pd
ROOT=Path(__file__).parent
FIELDS={'time':('家長','可用時間',10),'budget':('家長','預算',10),'energy':('家長','體力',5),'location':('家長','地點',5),'purpose':('家長','目的',10),'age':('兒童','年齡',10),'interest':('兒童','興趣',20),'screen':('兒童','3C 時間',5),'game':('兒童','遊戲類型',10),'theme':('學校','課程主題',15)}
OPTIONS={'time':['30','60','120','180'],'budget':['0','100','300','500','1000'],'energy':['疲累','普通','充足'],'location':['室內','戶外','皆可'],'purpose':['放鬆','學習','運動','親子互動','自由探索'],'age':list(map(str,range(3,16))),'interest':['自然','動物','繪畫','音樂','運動','科學','閱讀','積木','探索'],'screen':['1 小時以下','1–2 小時','2–4 小時','4 小時以上'],'game':['冒險','收集','建造','益智','競技','角色扮演','音樂','無特定偏好'],'theme':['自然生態','數學邏輯','語文閱讀','藝術創作','健康運動','生活科學','社會文化','無特定主題']}
def load():
    a=pd.read_csv(ROOT/'activities.csv',encoding='utf-8-sig'); s=pd.read_csv(ROOT/'scores.csv',encoding='utf-8-sig',dtype={'option':str})
    if a.id.duplicated().any() or s.duplicated(['field','option']).any(): raise ValueError('活動 ID 或評分選項重複')
    expected={(f,o) for f,opts in OPTIONS.items() for o in opts}
    if set(zip(s.field,s.option))!=expected: raise ValueError('評分表選項不完整或有未知選項')
    m=s.set_index(['field','option'])[a.id.tolist()].apply(pd.to_numeric)
    if not ((m>=0)&(m<=100)).all().all(): raise ValueError('評分必須介於 0–100')
    return a,m

def agent(role,inputs,m):
    out={}
    for f,(r,label,w) in FIELDS.items():
        if r!=role: continue
        vals=inputs[f] if isinstance(inputs[f],list) else [inputs[f]]
        raw=m.loc[[(f,str(v)) for v in vals]].mean() if vals else pd.Series(50.,index=m.columns)
        out[f]=raw*w/100
    return pd.DataFrame(out)

def recommend(inputs,a,m):
    parts=[agent(r,inputs,m) for r in ['家長','兒童','學校']]
    points=pd.concat(parts,axis=1)
    rows=a.set_index('id').join(points.add_prefix('score_'))
    rows['total']=points.sum(axis=1)
    rows['parent']=parts[0].sum(axis=1); rows['child']=parts[1].sum(axis=1); rows['teacher']=parts[2].sum(axis=1)
    def violations(x):
        v=[]
        if x.minutes>int(inputs['time']): v.append('時間不足')
        if x.cost>int(inputs['budget']): v.append('超出預算')
        if not x.min_age<=int(inputs['age'])<=x.max_age: v.append('年齡不符')
        if inputs['location']!='皆可' and x.location not in [inputs['location'],'皆可']: v.append('地點不符')
        return '、'.join(v)
    rows['excluded']=rows.apply(violations,axis=1)
    return rows.sort_values(['total','cost'],ascending=[False,True],kind='stable')

# Separate UI-only optional fields; do not change original CSV weights.
EXTRA_FIELDS = {
    "parent_other": ("家長", "其他需求"),
    "region": ("家長", "所在縣市／行政區"),
    "child_other": ("兒童", "其他需求"),
}
FORM_FIELDS = {}
for role in ("家長", "兒童", "學校"):
    FORM_FIELDS.update({f: (r, label) for f, (r, label, _) in FIELDS.items() if r == role})
    FORM_FIELDS.update({f: (r, label) for f, (r, label) in EXTRA_FIELDS.items() if r == role})
