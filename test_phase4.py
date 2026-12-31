import io, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import github_sync as g
import math600, setup_assets

class SyncTests(unittest.TestCase):
    def test_scope(self):
        files, digest=g.snapshot()
        self.assertEqual(digest,g.preview()['digest'])
        for name in files:
            self.assertFalse(name.startswith(('data/','tests/demo','backups/','policy/')))
            self.assertNotIn(Path(name).suffix,['.sqlite','.pdf','.zip','.env','.tgz'])
        self.assertNotIn('PROGRESS.md',files)
        self.assertNotIn('MATH600_V1_Handoff.md',files)
        self.assertNotIn('上课指令.md',files)
        with self.assertRaises(ValueError):
            g.push('stale')
        with self.assertRaises(Exception):
            math600.manage('tests/demo',dict(op='github',confirm=True))
        with self.assertRaises(Exception):
            math600.manage('data',dict(op='github'))
        self.assertTrue(g.SECRET.search(b'ghp_'+b'x'*40))

    def test_private(self):
        repo=dict(id=1518814932,full_name=g.NAME,private=False,visibility='public',
                  permissions=dict(push=True),archived=False,default_branch='main')
        for change in [dict(private=True),dict(id=1),dict(permissions=dict(push=False)),
                       dict(full_name='other'),dict(default_branch='other')]:
            with patch.object(g,'api',side_effect=[dict(login=g.OWNER),repo|change]):
                with self.assertRaises(ValueError):
                    g.verify()

    def test_data_isolation(self):
        target=(g.OWNER+'/private-test',123)
        repo=dict(id=123,full_name=target[0],private=False,visibility='public',
                  permissions=dict(push=True),archived=False,default_branch='main')
        with patch.object(g,'api',side_effect=[dict(login=g.OWNER),repo]):
            with self.assertRaises(ValueError):
                g.verify(target)
        with self.assertRaises(ValueError):
            g.publish(None,{'latest.zip':b'blocked'})
        with patch.object(g,'data_config',return_value=target):
            with self.assertRaises(ValueError):
                g.publish(None,{'README.md':b'blocked'},target)
        with self.assertRaises(Exception):
            math600.manage('tests/demo',dict(op='github-data',confirm=True))

    def test_blank_install(self):
        import library
        with tempfile.TemporaryDirectory(dir=g.ROOT/'tests') as folder:
            root=Path(folder)
            (root/'web').mkdir()
            for name in ('schema.sql','phase2.sql','phase3.sql'):
                (root/name).write_bytes((g.ROOT/name).read_bytes())
            def fetch(url,timeout):
                p=g.ROOT/'MSC_2020.csv' if url==library.SOURCE else g.ROOT/'web/vendor'/(url.split('/')[3]+'.tgz')
                return io.BytesIO(p.read_bytes())
            with patch.object(setup_assets,'ROOT',root),patch.object(library,'ROOT',root):
                setup_assets.install(fetch=fetch)
                self.assertTrue((root/'data/library.sqlite').is_file())

    def test_git(self):
        with tempfile.TemporaryDirectory(dir=g.ROOT/'tests') as folder:
            root=Path(folder)
            remote=root/'remote'
            g.git(root,'init','--bare','-b','main','remote')
            def publish(n,raw):
                tmp=root/str(n)
                tmp.mkdir()
                return g.publish(tmp,{'web/app.js':raw,'创建桌面快捷方式.cmd':b'echo test'})
            with patch.object(g,'URL',remote.as_posix()),patch.object(g,'STATE',root/'base'),patch.object(g,'verify',return_value=1):
                first=publish(1,b'one')
                self.assertTrue(first['changed'])
                self.assertEqual(first['repo'],g.NAME)
                self.assertFalse(publish(2,b'one')['changed'])
                old=g.STATE.read_bytes()
                second=publish(3,b'two')
                self.assertEqual(g.git(remote,'rev-parse','main^').decode(),first['commit'])
                g.STATE.write_bytes(old)
                with self.assertRaisesRegex(ValueError,'不一致'):
                    publish(4,b'three')
                self.assertEqual(g.head(root,g.URL),second['commit'])

    def test_clean_clone(self):
        import portable, shutil, library
        from contextlib import closing
        with tempfile.TemporaryDirectory(dir=g.ROOT/'tests') as folder:
            root=Path(folder)
            with closing(library.connect(root.relative_to(g.ROOT))) as db, db:
                library.init(db)
                library.export(db,root.relative_to(g.ROOT))
            target=root/'clean'
            target.mkdir()
            for name in g.FILES:
                (target/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(g.ROOT/name,target/name)
            package=portable.backup(root.relative_to(g.ROOT),'data')
            def fetch(url,timeout):
                return io.BytesIO((g.ROOT/'web/vendor'/(url.split('/')[3]+'.tgz')).read_bytes())
            with patch.object(setup_assets,'ROOT',target),patch.object(portable,'ROOT',target),patch.object(library,'ROOT',target):
                shutil.copyfile(g.ROOT/package['path'],target/'input.zip')
                setup_assets.install('input.zip',fetch)
                self.assertTrue((target/'data/library.sqlite').is_file())
                self.assertTrue(portable.backup('data','project')['verified'])
                for name in portable.LEGACY_HANDOFF:
                    self.assertFalse((target/name).exists())
                    (target/name).write_text('private '+name,encoding='utf8')
                legacy=portable.backup('data')
                self.assertTrue(portable.restore(legacy['path'])['verified'])
                (target/'上课指令.md').write_text('private guide',encoding='utf8')
                package=portable.backup('data')
                self.assertIn('上课指令.md',g.contents((target/package['path']).read_bytes()))
                self.assertTrue(portable.HANDOFF<=g.contents((target/package['path']).read_bytes()).keys())
            clone=root/'clone'
            clone.mkdir()
            for name in g.FILES:
                (clone/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(g.ROOT/name,clone/name)
            shutil.copyfile(target/package['path'],clone/'input.zip')
            with patch.object(setup_assets,'ROOT',clone),patch.object(portable,'ROOT',clone),patch.object(library,'ROOT',clone):
                setup_assets.install('input.zip',fetch)
                for name in portable.HANDOFF:
                    self.assertEqual((clone/name).read_bytes(),(target/name).read_bytes())
                self.assertTrue(portable.backup('data','project')['verified'])

