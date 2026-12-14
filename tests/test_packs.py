import unittest,json,tempfile,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'tools')]
import server,collections_store
from demo import seed

class Packs(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.path=self.root/'user/packs.json'
        self.path.parent.mkdir()
        seed(self.root)
        self.rows=json.loads((self.root/'data/library.json').read_text('utf8'))
        self.byid={r['id']:r for r in self.rows}
        self.a,self.b=self.rows[0]['id'],self.rows[2]['id']
    def tearDown(self):self.tmp.cleanup()
    def change(self,op,**kw):
        return collections_store.change(self.path,self.byid,dict(op=op,**kw))
    def test_import_twice(self):
        seed(self.root)
        self.assertEqual(len(self.rows),4)
        self.assertEqual(json.loads((self.root/'data/library.json').read_text('utf8')),self.rows)
        self.assertNotEqual(self.byid[self.a]['group'],self.byid[self.b]['group'])
    def test_cross_groups(self):
        p=self.change('create',name='任选',row=self.a)[0]['id']
        self.change('set',id=p,row=self.b,on=True)
        self.change('set',id=p,row=self.b,on=True)
        q=self.change('create',name='第二个',row=self.a)[0]['id']
        both=self.change('rename',id=p,name='日常')
        self.assertEqual(both[1]['ids'],[self.b,self.a])
        self.assertEqual(both[0]['ids'],[self.a])
        self.change('set',id=p,row=self.a,on=False)
        self.assertEqual(self.change('delete',id=p),[{'id':q,'name':'第二个','ids':[self.a]}])
        for row in self.rows:self.assertEqual(server.sha(self.root/row['path']),row['sha256'])
    def test_validation(self):
        p=self.change('create',name='First')[0]['id']
        saved=self.path.read_bytes()
        for bad in (' ','first','a'*25,'a\nb'):
            with self.assertRaises(ValueError):self.change('create',name=bad)
        for bad in ({'id':p,'row':'bogus','on':True},{'id':'bogus','row':self.a,'on':True},{'id':p,'row':self.a,'on':'false'}):
            with self.assertRaises(ValueError):self.change('set',**bad)
        self.assertEqual(self.path.read_bytes(),saved)
    def test_persistence_and_marks(self):
        g=server.Gallery(self.path.parent,use_model=False)
        g.byid=self.byid
        g.mark(self.a,'fav')
        p=g.packs(dict(op='create',name='收藏外的包'))[0]['id']
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda k:g.packs(dict(op='set',row=k,id=p,on=True)),self.byid))
        again=server.Gallery(self.path.parent,use_model=False)
        self.assertEqual(set(again.packs()[0]['ids']),set(self.byid))
        again.packs(dict(op='delete',id=p))
        self.assertTrue(again.getstate()[self.a]['fav'])
if __name__=='__main__':unittest.main()
