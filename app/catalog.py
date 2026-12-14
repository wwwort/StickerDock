import json,re
from pathlib import Path
from media import ROOT
GROUPS={
'正向交流':'赞同 收到 开心 感谢 支持 鼓励 贴贴 喜欢 夸奖 分享 微笑 满足 幸福 自信 感动 共鸣 点头 可爱 陶醉 认可 完美',
'认知反应':'疑惑 震惊 思考 顿悟 无法理解 怀疑人生 无语 目瞪口呆 惊讶 好奇 求证 质疑 迷茫 迟疑',
'群聊斗图':'绷不住 典 急了 看戏 吃瓜 阴阳怪气 嘲讽 嫌弃 反驳 审视 得意 偷看 假笑 碎碎念 玩笑 点名 生气 质问 大笑 挑战 批评 嘴硬 发癫 偷笑 俏皮',
'精神状态':'力竭 摆烂 破防 发癫 崩溃 困倦 麻木 绝望 欲哭无泪 失去灵魂 厌世 压力 失落 自责 无奈 紧张 害怕 慌张 尴尬 难过 委屈 惊恐 不甘心 逞强 不安 躺平',
'社交互动':'打招呼 早安 晚安 道歉 请求 拒绝 安慰 催促 求助 装傻 撒娇 告别 关心 邀请 挽留 欢迎 询问 保密 害羞 慰问 约定 帮忙 劝阻 送礼 提醒 谦虚 答应 卖萌 辩解 沟通 不客气',
'兴奋庆祝':'狂喜 好耶 欢呼 激动 期待 尖叫 庆祝 胜利 生日 兴奋 惊喜 祝福',
'作品梗':'经典台词 角色梗 剧情梗 系列梗 名场面 ',
'日常生活':'吃饭 投喂 出发 购物 喝水 开始 到场 休息 淡定 认真 放心 随意'}
def category(tags):
    for t in tags:
        for g,words in GROUPS.items():
            if t in words.split():return g
    return '其他'
def save(path,obj):
    p=Path(path);tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
    tmp.replace(p)
def load(p,default=None):
    p=Path(p)
    return json.loads(p.read_text('utf-8-sig')) if p.exists() else default
def library():
    return load(ROOT/'data/library.json',[])+load(ROOT/'user/imports.json',[])
def init_data():
    (ROOT/'data').mkdir(exist_ok=True)
    defaults={'library.json':'[]','people.json':'[]','clarity.json':'[]','offline.js':'window.BANDORI=[];','clarity.js':'window.BANDORI_HD={};'}
    for k,value in defaults.items():
        p=ROOT/'data'/k
        if not p.exists():
            try:
                with p.open('x',encoding='utf8') as f:f.write(value)
            except FileExistsError:pass
def site_record(d):
    return {k:v for k,v in d.items() if k not in ['motion','sha256','phash']}
def clean(s):return re.sub(r'[\x00-\x1f<>:"/\\|?*]','',s).strip()[:42]
