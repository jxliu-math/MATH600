"""Pinned browser assets. Read only whitelisted files, never execute package scripts."""
import hashlib, tarfile, re
from library import ROOT, require

HASHES={
    'katex':'e9e0d167db3175481cbadaff38e8d90b130f6a3ddb451a47e43c577fd511f365',
    'markdown-it':'26ae94d662cc6ccfde9a36660e281fed0e363470ff7e532127a313d7a4437f15'
}

def assets():
    result={}
    for name,digest in HASHES.items():
        path=ROOT/'web'/'vendor'/(name+'.tgz')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'渲染库校验失败 '+name)
        with tarfile.open(path) as tar:
            for f in tar:
                if not f.isfile() or not re.fullmatch(r'package/dist/(?:markdown-it\.min\.js|katex\.min\.(?:js|css)|fonts/KaTeX_[\w-]+\.woff2)',f.name):
                    continue
                mime={'js':'text/javascript','css':'text/css','woff2':'font/woff2'}[f.name.split('.')[-1]]
                result['/vendor/'+f.name.split('dist/')[1]]=tar.extractfile(f).read(),mime
    return result
