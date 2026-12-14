"""Small per-user sticker packs. Membership is by immutable image ID."""
from catalog import load,save
import secrets

def change(path,rows,request):
    packs=load(path,[])
    op=request.get('op')
    key=request.get('id')
    row=request.get('row')
    pack=next((p for p in packs if p['id']==key),None)
    if op!='create' and not pack:raise ValueError('这个包已删除，请重新打开')
    if op in ('create','rename'):
        name=request.get('name')
        if not isinstance(name,str) or not 1<=len(name.strip())<=24 or not name.isprintable():
            raise ValueError('包名请填写 1 至 24 个字符')
        name=name.strip()
        if any(p['name'].casefold()==name.casefold() and p is not pack for p in packs):
            raise ValueError('这个包名已存在')
        if op=='create':
            if len(packs)>=200:raise ValueError('最多创建 200 个自定义包')
            if row is not None and row not in rows:raise ValueError('找不到表情')
            pack={'id':secrets.token_hex(8),'name':name,'ids':[row] if row else []}
            packs.insert(0,pack)
        else:pack['name']=name
    elif op=='delete':packs.remove(pack)
    elif op=='set':
        if row not in rows or type(request.get('on'))!=bool:raise ValueError('无效的表情或操作')
        present=row in pack['ids']
        if request['on'] and not present:pack['ids'].insert(0,row)
        if not request['on'] and present:pack['ids'].remove(row)
    else:raise ValueError('未知操作')
    save(path,packs)
    return packs
