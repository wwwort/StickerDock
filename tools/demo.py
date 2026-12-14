"""Build four original typographic test cards and import them as two example groups."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from add_group import install,init_data,ROOT

def seed(root):
    groups={'打个招呼':[('HELLO!','你好','#5c58ad','#faf4ff'),('NIGHT','晚安','#252b4a','#f4dfb5')],
            '今天心情':[('OK!','收到','#bd2653','#fff0f4'),('WOW','震惊','#066156','#eaffdc')]}
    for group,items in groups.items():
        folder=root/'work/sample'/group
        folder.mkdir(exist_ok=True,parents=True)
        notes={}
        for title,tag,bg,fg in items:
            name=tag+'.png'
            im=Image.new('RGBA',(400,328))
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((15,26,384,291),radius=68,fill=bg)
            d.polygon([(92,267),(75,320),(175,268)],fill=bg)
            d.text((200,159),title,font=ImageFont.load_default(size=80),anchor='mm',fill=fg,stroke_width=1)
            im.save(folder/name)
            notes[name]={'text':title,'tags':[tag],'scene':'用「'+tag+'」回复朋友','pick':True}
        (folder/'group.json').write_text(json.dumps({'group':group,'source':'StickerDock 示例','items':notes},ensure_ascii=False),'utf8')
        install(folder,None,root)
if __name__=='__main__':
    init_data()
    seed(ROOT)
