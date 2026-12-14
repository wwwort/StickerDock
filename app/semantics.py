"""CPU-only CLS pooling for the local BGE model. Does not call a model hub."""
from catalog import *
import hashlib,threading
import numpy as np
class Index:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=3
        opt.inter_op_num_threads=1
        opt.add_session_config_entry("session.intra_op.allow_spinning","0")
        self.session=ort.InferenceSession(str(ROOT/'model/model_quantized.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
        self.tok=Tokenizer.from_file(str(ROOT/'model/tokenizer.json'))
        self.tok.enable_truncation(max_length=96)
        self.tok.enable_padding(pad_id=0,pad_token='[PAD]')
        self.lock=threading.RLock()
        self.records={}
    def encode(self,texts):
        t=self.tok.encode_batch(texts)
        feed={k:np.array([getattr(i,v) for i in t],dtype=np.int64) for k,v in [('input_ids','ids'),('token_type_ids','type_ids'),('attention_mask','attention_mask')]}
        x=self.session.run(None,feed)[0][:,0,:].copy()
        return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)
    def refresh(self,rows,cache=None):
        with self.lock:
            if not rows:
                self.records={}
                return
            docs={r['id']:r['scene']+'。'+ '，'.join(r['tags'])+'。'+r['text']+'。'+r['description'] for r in rows}
            sig=hashlib.sha256(json.dumps(docs,ensure_ascii=False).encode()).hexdigest()
            if cache and cache.exists():
                try:
                    with np.load(cache,allow_pickle=False) as saved:
                        if saved['hash'].item()==sig:
                            self.records=dict(zip(docs,saved['matrix']));return
                except (ValueError,KeyError,OSError): pass
            todo=[k for k in docs if k not in self.records]
            for i in range(0,len(todo),12):
                keys=todo[i:i+12]
                self.records.update(zip(keys,self.encode([docs[k] for k in keys])))
            if cache:
                np.savez(cache,hash=sig,matrix=np.stack([self.records[k] for k in docs]))
    def search(self,query):
        with self.lock:
            x=self.encode([query])[0]
            return {k:round(float(v@x),5) for k,v in self.records.items()}
