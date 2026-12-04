"""Optional pinned local HHEM scorer; no import-time model load or network.

The model is a source-consistency detector, not a truth/decision oracle.
Only operator-owned, hash-verified public artifacts are loaded. Third-party
custom code is explicitly reviewed/pinned, never fetched by this module.
"""
import hashlib,json,math,os
from pathlib import Path

MODEL_REVISION='de9a5e6ba9ba49531a022dba17e35ffeb2a6fad8'
FOUNDATION_REVISION='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2'
THRESHOLD=0.5
PINNED_FILES={
'hhem/README.md':'85f87c95ca2ced124cc3a2f2ff27ea00874787d460b684ab12755b9eac0f677c',
'hhem/config.json':'773139fe764fe20e146ab14e627b188ccafae35f93cf6f5258dc6c237016b870',
'hhem/configuration_hhem_v2.py':'ec57fe344e3104d0d4a99b13d893529aac1e2bd69e83c2814235baf37cdcacc7',
'hhem/modeling_hhem_v2.py':'f1fcfd46e85eef7b941efdcc854ad33e914d328126e28206ca965154e64da262',
'hhem/model.safetensors':'634de18a38cf1e991c1acd0f7a9e0d30f7ea187fba42bb4798f862d3edd31e72',
'foundation/config.json':'7c1853dbfa0e4aac093eb109a358b6ab25fe86b7c15185a91322f0ed26f0f940',
'foundation/special_tokens_map.json':'5c87151ef0f72a99d1f766a4c418bd2a1f90aaa30a8e22fe5eca9641daebb64f',
'foundation/spiece.model':'d60acb128cf7b7f2536e8f38a5b18a05535c9e14c7a355904270e15b0945ea86',
'foundation/tokenizer.json':'fe2ebbbbde2985be723e0ce18217853e4020c5e9d35bd07be2c27ab9d3ead57a',
'foundation/tokenizer_config.json':'4c55124402e4ce48c7125d04b9af152a125eda9e7c80829f8f99f2ec69f3f68d'}

def file_sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()

def verify_artifacts(folder,manifest_sha256):
    root=Path(folder)
    if root.is_symlink() or not root.is_dir():raise ValueError('OWNED_MODEL_DIRECTORY_REQUIRED')
    manifest=root/'download_manifest.json'
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>100000 or file_sha(manifest)!=manifest_sha256:raise ValueError('MODEL_MANIFEST_CHANGED')
    rows=json.loads(manifest.read_text(encoding='utf-8'))['files']
    if type(rows) is not list or len(rows)!=len(PINNED_FILES):raise ValueError('MODEL_FILE_SET')
    seen=set()
    for row in rows:
        rel=row['relative_path']
        if rel not in PINNED_FILES or rel in seen or row['sha256']!=PINNED_FILES[rel]:raise ValueError('MODEL_FILE_BINDING')
        seen.add(rel);path=root/rel
        if any(parent.is_symlink() or (hasattr(parent,'is_junction') and parent.is_junction()) for parent in (path,path.parent,root)) or not path.resolve().is_relative_to(root.resolve()) or not path.is_file() or path.stat().st_size>450000000 or file_sha(path)!=PINNED_FILES[rel]:raise ValueError('MODEL_FILE_CHANGED')
        if row['revision']!=(MODEL_REVISION if rel.startswith('hhem/') else FOUNDATION_REVISION):raise ValueError('MODEL_REVISION_CHANGED')
    return root.resolve()

def verdict_from_score(score):
    if type(score) not in (int,float) or not math.isfinite(score) or not 0<=score<=1:raise ValueError('FINITE_CONSISTENCY_SCORE_REQUIRED')
    return int(score>=THRESHOLD)

def check_text_pair(context,response):
    if any(type(v) is not str or not v.strip() for v in (context,response)):raise ValueError('SOURCE_AND_RESPONSE_REQUIRED')
    if len(context.encode())>50000 or len(response.encode())>16000:raise ValueError('TEXT_BYTE_CAP')

class LocalHHEMScorer:
    def __init__(self,folder,manifest_sha256,*,max_input_tokens=3072,cpu_threads=2):
        if type(max_input_tokens) is not int or not 1<=max_input_tokens<=4096 or type(cpu_threads) is not int or not 1<=cpu_threads<=4:raise ValueError('EXPLICIT_LOCAL_RESOURCE_BOUNDS')
        if os.environ.get('HF_HUB_OFFLINE')!='1':raise PermissionError('EXPLICIT_OFFLINE_MODEL_ENV_REQUIRED')
        root=verify_artifacts(folder,manifest_sha256)
        import torch
        from transformers import AutoConfig,AutoModelForSequenceClassification
        torch.set_num_threads(cpu_threads)
        config=AutoConfig.from_pretrained(str(root/'hhem'),trust_remote_code=True,local_files_only=True)
        # Rebind the upstream loader to the independently pinned local foundation,
        # rather than allowing its default model-ID lookup to reach the network.
        config.foundation=str(root/'foundation')
        model,info=AutoModelForSequenceClassification.from_pretrained(str(root/'hhem'),config=config,trust_remote_code=True,local_files_only=True,use_safetensors=True,output_loading_info=True,dtype=torch.float32)
        if any(info.get(k) for k in ['missing_keys','unexpected_keys','mismatched_keys','error_msgs']):raise ValueError('MODEL_WEIGHT_BINDING_INCOMPLETE')
        self.model=model.to('cpu').eval();self.max_input_tokens=max_input_tokens;self.calls=0
        self.loading_info={k:sorted(v) if isinstance(v,set) else v for k,v in info.items()}
    def score(self,context,response):
        check_text_pair(context,response)
        prompt=self.model.prompt.format(text1=context,text2=response)
        tokens=self.model.tokenzier(prompt,add_special_tokens=True,truncation=False)['input_ids']
        if len(tokens)>self.max_input_tokens:raise ValueError('LOCAL_TOKEN_CAP_NO_TRUNCATION')
        self.calls+=1
        score=float(self.model.predict([(context,response)])[0])
        verdict=verdict_from_score(score)
        return dict(score=score,verdict=verdict,input_tokens=len(tokens),threshold=THRESHOLD,
            model_revision=MODEL_REVISION,weights_trained=False,truth_verified=False)
