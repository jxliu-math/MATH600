"""Bootstrap a clean GitHub checkout using a verified local data ZIP."""
import hashlib
import sys
from urllib.request import urlopen
from library import ROOT, require
from offline import HASHES
from portable import restore

def install(archive,fetch=urlopen):
    for name in ('data','policy','MSC_2020.csv','bootstrap-copy','web/vendor'):
        p=ROOT/name
        require(not p.exists() and not p.is_symlink() and p.resolve()==p,'请使用全新克隆目录')
    result=restore(archive,'bootstrap-copy')
    require(result['kind']=='data' and not result['simulation'],'请选择主库数据 ZIP')
    assets={}
    for name,version in [('katex','0.16.22'),('markdown-it','14.1.1')]:
        with fetch(f'https://registry.npmjs.org/{name}/-/{name}-{version}.tgz',timeout=45) as response:
            raw=response.read(8*1024**2)
        require(hashlib.sha256(raw).hexdigest()==HASHES[name],'依赖校验失败 '+name)
        assets[name]=raw
    vendor=ROOT/'web/vendor'
    vendor.mkdir()
    for name,raw in assets.items():
        with (vendor/(name+'.tgz')).open('xb') as f:
            f.write(raw)
    for name in ('policy','MSC_2020.csv','data'):
        (ROOT/'bootstrap-copy'/name).rename(ROOT/name)

if __name__=='__main__':
    install(sys.argv[1])
    print('已校验并恢复，双击 Start.cmd 启动。')

