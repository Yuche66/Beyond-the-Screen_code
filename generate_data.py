from agents import ROOT,OPTIONS
import pandas as pd
# name, location, minutes, cost, min age, max age, energy, interests, purpose, game, theme, safety
DATA=[
('公園昆蟲觀察','戶外',60,0,5,15,1,'自然 動物 探索','學習 自由探索','收集 冒險','自然生態','成人陪同，不觸碰未知昆蟲'),
('自然手繪圖鑑','皆可',60,100,4,15,0,'自然 繪畫 動物','學習 放鬆','收集','自然生態 藝術創作','使用適齡畫具'),
('家庭積木挑戰','室內',30,0,3,15,0,'積木 科學','學習 親子互動','建造 益智','數學邏輯','避免幼兒誤吞小零件'),
('親子圖書館閱讀','室內',60,0,3,15,0,'閱讀 探索','放鬆 學習','角色扮演','語文閱讀','確認開館時間'),
('戶外球類運動','戶外',60,0,5,15,2,'運動','運動 親子互動','競技','健康運動','補水並注意場地'),
('居家科學小實驗','室內',45,100,6,15,1,'科學 探索','學習','益智','生活科學','成人陪同，僅使用安全材料'),
('親子美術創作','室內',60,100,3,15,0,'繪畫','放鬆 親子互動','建造','藝術創作','使用無毒材料'),
('社區尋寶探險','戶外',90,0,5,15,2,'探索 自然 運動','自由探索 運動','冒險 收集','社會文化','成人陪同，注意交通'),
('家庭桌遊挑戰','室內',30,0,4,15,0,'積木 探索','親子互動 放鬆','益智 競技','數學邏輯','選擇適齡桌遊'),
('親子音樂創作','室內',30,0,3,15,0,'音樂','放鬆 親子互動','音樂','藝術創作','保持適當音量'),
('博物館探索','室內',120,300,5,15,1,'科學 探索 閱讀','學習 自由探索','冒險 收集','社會文化 生活科學','確認開館與票價'),
('親子烘焙','室內',90,300,5,15,1,'科學 繪畫','學習 親子互動','建造','生活科學','成人操作烤箱，確認過敏原'),
('植物種植與觀察','皆可',30,100,3,15,0,'自然 科學','學習 放鬆','收集 建造','自然生態','選擇無毒植物'),
('親子單車探索','戶外',120,300,7,15,2,'運動 探索','運動 自由探索','冒險 競技','健康運動','戴安全帽，選擇安全路線'),
('故事角色扮演','室內',30,0,3,15,0,'閱讀 音樂','親子互動 自由探索','角色扮演','語文閱讀 藝術創作','尊重兒童參與意願')]
a=pd.DataFrame(DATA,columns=['name','location','minutes','cost','min_age','max_age','energy','interests','purposes','games','themes','safety']); a.insert(0,'id',[f'A{i:02}' for i in range(1,16)])
def score(f,o,x):
    if f=='time': return 100 if int(o)>=x.minutes else 0
    if f=='budget': return 100 if int(o)>=x.cost else 0
    if f=='age': return 100 if x.min_age<=int(o)<=x.max_age else 0
    if f=='location': return 100 if o=='皆可' or x.location in [o,'皆可'] else 0
    if f=='energy': return 100 if OPTIONS[f].index(o)>=x.energy else 30
    if f=='screen': return [70,80,90,100][OPTIONS[f].index(o)] if x.location=='戶外' else 85
    if o in ['無特定偏好','無特定主題']: return 50
    return 100 if o in getattr(x,{'interest':'interests','purpose':'purposes','game':'games','theme':'themes'}[f]).split() else 20
rows=[{'field':f,'option':o,**{x.id:score(f,o,x) for x in a.itertuples()}} for f,opts in OPTIONS.items() for o in opts]
if __name__=='__main__':
    a.to_csv(ROOT/'activities.csv',index=False,encoding='utf-8-sig'); pd.DataFrame(rows).to_csv(ROOT/'scores.csv',index=False,encoding='utf-8-sig')
