"""Bootstrap a clean GitHub checkout using a verified local data ZIP."""
import hashlib
import sys
from urllib.request import urlopen
from library import ROOT, require
from offline import HASHES
from portable import restore, HANDOFF

def install(archive=None,fetch=urlopen):
    for name in ('data','policy','MSC_2020.csv','bootstrap-copy','web/vendor',*HANDOFF):
        p=ROOT/name
        require(not p.exists() and not p.is_symlink() and p.resolve()==p,'请使用全新克隆目录')
    if archive:
        result=restore(archive,'bootstrap-copy')
        require(result['kind']=='data' and not result['simulation'],'请选择主库数据 ZIP')
    else:
        from library import SOURCE, SHA
        with fetch(SOURCE,timeout=45) as source:
            csv=source.read(16*1024**2)
        require(hashlib.sha256(csv).hexdigest()==SHA,'MSC 版本不一致')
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
    if not archive:
        import library
        from contextlib import closing
        (ROOT/'MSC_2020.csv').write_bytes(csv)
        (ROOT/'policy').mkdir()
        (ROOT/'policy/CLASSIFICATION.md').write_text(
            '# 分类原则\n规范问题主导，每个问题最多一篇有效 A 代表。MSC 仅辅助索引。工具关联不视为充分覆盖。\n',encoding='utf8')
        with closing(library.connect()) as db,db:
            library.init(db)
            library.export(db,'data')
        return
    for name in ('policy','MSC_2020.csv',*(n for n in HANDOFF if (ROOT/'bootstrap-copy'/n).is_file()),'data'):
        (ROOT/'bootstrap-copy'/name).rename(ROOT/name)

if __name__=='__main__':
    install(sys.argv[1] if len(sys.argv)>1 else None)
    print('安装完成，双击 Start.cmd 启动。')

