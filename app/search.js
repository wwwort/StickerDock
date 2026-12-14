/* Same scoring in the file:// edition and in the local-model edition. */
(function(g){
const simp=Object.fromEntries(Array.from('為麼妳還說覺得愛樂團燈樣謝難題個機來辦過這們開實顧會沒別錯時間進剛對認經從聽點錯還時買發氣頭現願關係戲讓嗎隻練動話裡過辭語厭厲尷覓').map((c,i)=>[c,'为么你还说觉得爱乐团灯样谢难题个机来办过这们开实顾会没别错时间进刚对认经从听点错还时买发气头现愿关系戏让吗只练动话里过辞语厌厉尴觅'[i]]));
const clean=v=>String(v||'').normalize('NFKC').toLowerCase().replace(/[\s\p{P}\p{S}]/gu,'').replace(/[\u3400-\u9fff]/g,c=>simp[c]||c);
const rules=[
['赞同 共鸣 点头','有道理 说得对 说的对 同意 确实 没错 英雄所见 附议 就是这样 言之有理 在理 有理 俺也一样 完全正确 支持这个观点'],
['夸奖 完美 认可','太强 牛逼 牛啊 绝了 厉害 大佬 做得好 真棒 优秀 佩服 太神 666 yyds 太帅 真不错 赞美 夸他 夸她 夸夸 表扬 夸一下'],
['尴尬 慌张','社死 发错群 发错了 找个地缝 丢脸 丢人 现眼 大型翻车'],
['慰问 感谢','辛苦了 辛苦啦'],
['庆祝 祝福','祝贺 道喜 道个喜 恭喜'],
['收到 答应 就绪','了解 收到了 好的 明白了 包在 没问题 ok 安排 妥了'],
['感谢 感动','谢谢 多谢 辛苦啦 谢啦 感激 感恩 thank'],
['鼓励 支持','加油 打气 冲鸭 打call 你可以 别放弃 能行 一定行'],
['安慰 关心 温柔','别难过 抱抱你 不要哭 没关系 别伤心 哄哄他 哄哄她 已经很努力 不用自责 不要自责 别自责 陪着你'],
['开心 好耶 欢呼','太好了 太棒了 高兴 耶耶 快乐 好诶 好哎 好欸 喜报 美滋滋'],
['庆祝 欢呼 胜利 好耶','庆祝 庆功 干杯 撒花 放礼花 上线了 发布啦 终于上线 发版 正式发布 官宣 新版本 赢了 成功了 恭喜'],
['期待 心动','等不及 迫不及待 坐等 蹲一个 盼着'],
['激动 兴奋 狂喜 欢呼 尖叫','兴奋 激动 开心得要疯 嗨起来 太燃了 狂喜 尖叫 啊啊啊'],
['发癫 尖叫','发疯 发颠 发癫 疯一下 精神失常'],
['贴贴 喜欢 拥抱 比心','抱抱 蹭蹭 想抱 贴一下 亲亲 我爱你 爱了 比心 贴贴'],
['可爱 卖萌 撒娇','萌萌 萌的 超萌 软萌 卖萌 装可爱 kawaii'],
['打招呼 早安','早上好 早呀 早啊 早哇 早安'],
['打招呼 到场 欢迎','打个招呼 你好 进群 冒泡 大家好 来啦 hi hello'],
['晚安 困倦','睡了 跪安 睡觉 去睡 困死 睡啦 晚安 做个好梦 睡着 打瞌睡'],
['告别','拜拜 再见 下线 撤了 溜了 开溜 先走 下次见'],
['道歉 自责','对不起 抱歉 赔罪 认错 搞砸 我错 我的问题 是我的锅 sorry 赔个不是 赔礼 说声抱歉'],
['请求 求助','帮帮 救命 求救 帮个忙 拜托 求你 麻烦你 救我'],
['拒绝 婉拒','拒绝 不行 算了吧 不需要 不用了 不想要 回绝 婉拒 免了'],
['力竭 躺平 麻木','没力气 疲惫 没电 累了 累得 好累 很累 累瘫 累死 累到 心累 累趴 没劲 不想动 不想思考 脑子转不动 精疲力尽 只想躺 被榨干'],
['摆烂 躺平 随意','随便吧 躺平 不干了 爱咋咋地 算了 懒得动 不想干 毁灭吧 摆烂 摸鱼'],
['困倦 力竭','睁不开眼 想睡 好困 犯困 缺觉 熬夜 没睡醒'],
['崩溃 破防 绝望','心态炸 受不了 破大防 完蛋了 绷不住要哭 心碎 搞砸 想哭 救不回 没救了 麻了 裂开'],
['麻木 失去灵魂 怀疑人生','灵魂出窍 灵魂没了 人没了 失去高光 生无可恋 人傻了'],
['怀疑人生 无法理解 震惊','怀疑人生 怀疑自己 怀疑世界 世界观 三观 瞳孔地震 目瞪口呆 石化'],
['疑惑 无法理解','什么情况 搞不懂 不太懂 不理解 看不懂 听不懂 难以理解 说啥 说什么 没看懂 没听懂 理解不了 没听明白 迷惑 一头雾水 什么意思'],
['无语 无法理解 嫌弃','离谱 无话可说 懒得回 懒得反驳 懒得认真反驳 不想反驳 说不出话 沉默 胡说八道 不知道说什么 无言以对'],
['惊恐 震惊 震撼','吓死 吓到 真的假的 不敢相信 不可思议 大吃一惊 震撼 吓一跳 吓人'],
['看戏 吃瓜 偷看','围观 看热闹 蹲后续 不插嘴 围观群众 继续说 偷窥 看八卦 看戏 吃瓜 潜水 旁观'],
['审视 质疑 疑惑','认真的吗 真的么 你确定 静静看 盯着 质疑 真的嘛'],
['阴阳怪气 反讽 假笑','阴阳 阴阳怪气 挖苦 暗讽 反话 讽刺 皮笑肉不笑 嘲一下 呵呵'],
['委婉 调侃','委婉 不伤人 轻轻 友善 不要太凶 别太狠 不冒犯 不伤和气 含蓄 温和 别太冲 不太冲 克制'],
['反驳 质问 生气','怼回去 回怼 不同意 怒了 发火 恼火 闭嘴 反对'],
['大笑 绷不住 偷笑','笑不活 绷不住 忍不住笑 笑死 哈哈哈 好笑 蚌埠住 笑疯 笑喷 乐死 憋笑 憋不住 笑出声'],
['委屈 难过 哭泣 破防','流泪 伤心 哭哭 难受 想哭 欲哭无泪 眼泪 失落'],
['得意 自信','炫耀 得瑟 显摆 拿捏 自夸 赢麻了'],
['吃饭 投喂 满足','饿了 干饭 蹭饭 想吃 开饭 吃东西 好吃 美食'],
['经典台词 名场面 角色梗','经典 圈内梗 系列梗 名台词 名场面 剧情梗 作品梗'],
['顿悟 理解','懂了 原来如此 恍然大悟 明白了 想到了 想通了'],
['装傻 无辜','不知道 不关我事 啥也不懂 装作不知道'],
['紧张 慌张','手忙脚乱 心跳加速 手足无措 怎么办 赶不上 来不及'],
['害羞 嘴硬','不好意思 脸红 傲娇 口是心非 不承认']
].map(([x,y])=>[x.split(' '),y.split(' ')]);
const bandMap={};
function rank(rows,query,semantic={}){
 let q=clean(query);
 if(!q)return query.trim().match(/^[?？]+$/)?rank(rows,'疑惑'):rows;
 const community=/二创|同人|社区扩展|社区改图|玩家改图/.test(q);
 if(community){
   rows=rows.filter(r=>r.series==='社区扩展'||['社区动图','社区贴纸'].includes(r.kind));
   q=q.replace(/二创|同人|社区扩展|社区改图|玩家改图|贴纸|表情包|来点|看看/g,'');
   if(!q)return rows;
 }
 let person=new Set(),band=new Set(),keys=new Set(),alts=new Set();
 // Match names before filtering so an excluded character cannot silently become another one.
 const everyone=(g.BANDORI||rows);
 for(let r of everyone){
   for(let n of [...r.characters,...r.aliases]){
     const s=clean(n);if(!s||s==='未知')continue;
     if((s.length>=2&&q.includes(s))||q===s)person.add(s);
   }
   for(let b of r.bands){
     if([b,...bandMap[b]||[]].map(clean).some(s=>s&&(s.length<=2?q===s||q.startsWith(s+'的'):q.includes(s))))band.add(b);
   }
 }
 const longest=[...person].filter(s=>![...person].some(k=>s!==k&&k.includes(s)));
 const soft=/不.{0,7}(?:攻击性|冒犯|伤人|太重|太凶|太冲|太狠)|委婉|温和|友善|含蓄|轻轻/.test(q);
 const avoid=/不想.{0,4}反驳|懒得.{0,5}反驳/.test(q);
 const noThink=/不想思考|不想动脑/.test(q);
 const noAgree=/不同意|不赞同|不认同|没有道理|没道理/.test(q);
 const noCry=/不要哭|别哭|不想哭/.test(q);
 const noMock=/(别|不要|不想|避免|没有|不带|不含)(太|有|带|带有|那么|显得|显得很)?(阴阳|挖苦|嘲讽|讽刺|反讽)/.test(q);
 const reject=t=>(noMock&&['阴阳怪气','反讽','假笑','嘲讽','调侃'].includes(t))||(avoid&&['反驳','质问','生气'].includes(t))||(noThink&&t==='思考')||(noAgree&&['赞同','认可','共鸣','点头'].includes(t))||(noCry&&['哭泣','崩溃'].includes(t));
 if(noAgree)alts.add('反驳');
 const memeDian=q==='典'||/典中典|典完了|回个典|老一套|又是这一套|又是这套|熟悉的戏码/.test(q);
 if(memeDian&&!noMock)keys.add('典');
 for(let [tags,terms] of rules)if(terms.some(t=>q.includes(t)))tags.forEach(t=>{if(!reject(t))alts.add(t)});
 if(soft)alts.add('委婉');
 for(let r of everyone)for(let t of r.tags)if(t.length>1&&q.includes(clean(t))&&!reject(t))keys.add(t);
 const decline=soft&&alts.has('拒绝')&&!alts.has('阴阳怪气');
 const excite=/激动|兴奋|喜悦|开心|狂喜|太爽/.test(q);
 const party=/发布|上线|庆祝|官宣|更新|新模型|发版/.test(q);
 const cute=/可爱|萌/.test(q);
 const isStatic=/静态|静图|不要动图/.test(q),isGif=!isStatic&&/gif|动图|动态|会动/.test(q);
 const formats=['png','jpg','webp','jpeg'].filter(t=>q.includes(t));
 const chars=/透明|抠图/.test(q);
 let scored=[];
 for(const r of rows){
    const names=[...r.characters,...r.aliases].map(clean);
    if(longest.length&&!longest.some(n=>names.includes(n)))continue;
    if(band.size&&!r.bands.some(n=>band.has(n)))continue;
    if((isStatic&&r.frames>1)||(isGif&&r.frames===1)||(chars&&!r.alpha)||(formats.length&&!formats.some(s=>s.replace('jpeg','jpg')===r.format.toLowerCase())))continue;
    if(/无字|没字|不要字|没有字|纯表情/.test(q)&&r.text)continue;
    if(/截图|字幕/.test(q)&&r.kind!=='动画截图')continue;
    if(/字幕/.test(q)&&!r.text)continue;
    let facets=!!(community||longest.length||band.size||isGif||isStatic||chars||formats.length||/截图|字幕|无字|没字|不要字|没有字|纯表情/.test(q));
    let tags=r.tags;
    let s=0,match=false;
    const norm=clean(r.text),text=clean([r.text,r.description,r.scene,r.author,r.source,r.group,r.key,r.category,r.kind,r.tags.join(' ')].join(' '));
    if((norm&&q===norm)||q===clean(r.key)||q===clean(r.id)||q===clean(r.publisher))s+=25;
    if(q===clean(r.key)||q===clean(r.id))s+=80;
    if(norm===q)s+=24;
    if(q==='典' ? tags.includes('典')||norm==='典' : text.includes(q)||tags.some(t=>clean(t).includes(q)))s+=11;
    if(q.length>2&&norm.length>=3&&q.includes(norm))s+=9;
    if(q.length>=3)for(let i=0;i<q.length-1;i++)if(text.includes(q.slice(i,i+2)))s+=.42;
    if(q.length>=4){const desc=clean(r.description);for(let i=0;i<q.length-2;i++)if(desc.includes(q.slice(i,i+3)))s+=2.5;}
    if(s>=.83)match=true;
    for(let [i,t] of tags.entries()){
        if(keys.has(t)){s+=i===0?9:7;match=true}
        if(alts.has(t)){s+=i===0?6:4.4;match=true}
    }
    let sim=semantic[r.id]||0;
    if(tags.some(t=>['粗口','吓人'].includes(t))&&!/粗口|吓人|脏话|骂人|恐怖/.test(q)&&s<15)s-=15;
    if(!match&&!facets&&(keys.size||alts.size||sim<.55))continue;
    if(tags.some(reject))continue;
    if(decline&&!tags.some(t=>['拒绝','婉拒'].includes(t)))continue;
    if(decline&&tags.includes('婉拒'))s+=6;
    if(memeDian&&!noMock&&tags.includes('典'))s+=11;
    if(soft&&tags.some(t=>['生气','嘲讽','质问','批评','嫌弃','发癫'].includes(t)))continue;
    if(soft&&tags.includes('委婉'))s+=4;
    if(/急了|火大|生气/.test(q)&&/笑/.test(q)&&tags.includes('假笑')&&tags.includes('生气'))s+=7;
    if(soft&&r.intensity>3)s-=6;
    if(excite&&tags.some(t=>['崩溃','绝望','愤怒','尖叫'].includes(t))&&!tags.includes('激动'))s-=11;
    if(party&&tags.some(t=>['生日','新年','圣诞'].includes(t))&&!tags.some(t=>q.includes(t)&&['生日','新年','圣诞'].includes(t)))s-=14;
    if(cute&&tags.includes('可爱'))s+=4;
    if(cute&&r.frames===1&&r.alpha)s+=1.1;
    if(cute&&longest.length===1&&!norm)s+=3.4;
    if(cute&&r.emotion==='可爱')s+=4;
    if(cute&&r.emotion==='感谢'&&!alts.has('感谢'))s-=3;
    if(soft&&alts.has('阴阳怪气')&&tags.includes('阴阳怪气')&&tags.includes('委婉'))s+=2;
    if(longest.length===1&&r.characters.length===1)s+=2.2;
    if(isGif&&(keys.size||alts.size)&&!tags.some(t=>keys.has(t)||alts.has(t))&&s<3)continue;
    s+=Math.min(13,Math.max(0,sim-.45)*46)+r.score*.32+(r.pick ? .4 : 0);
    scored.push([s,r])
 }
 scored.sort((a,b)=>b[0]-a[0]);
 const best=scored[0]?.[0]||0;
 return scored.filter(([s])=>!longest.length&&!band.size&&best>14?s>=Math.min(9,best*.38):true).map(x=>x[1]);
}
g.rank=rank;
})(globalThis);
