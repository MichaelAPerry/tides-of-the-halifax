"""Switch tests use disposable game data and never start Steam."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch
import manager as m

class Switching(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.game=self.root/'game'
        self.game.mkdir()
        (self.game/'castnchill.exe').write_bytes(b'test')
        (self.game/'version.txt').write_text(m.VERSION)
        self.stock={m.ROOT/'catalog.bin':b'base',m.ROOT/'data'/'one.bundle':b'art'}
        for k,b in self.stock.items():
            p=self.game/k.relative_to(m.ROOT)
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(b)
        self.enterContext(patch.object(m,'HASHES',{k:m.digest(b) for k,b in self.stock.items()}))
        self.enterContext(patch.object(m,'compile_pack',lambda orig:{k:b+' mod'.encode() for k,b in orig.items()}))
        self.m=m.Manager(self.game,self.root/'home',self.root/'saves',guard=lambda:None)
        self.m.saves.mkdir()
        self.slot=self.m.saves/'journal0001'
        self.slot.write_bytes(b'original')
        self.cloud=self.m.saves/'steam_autocloud.vdf'
        self.cloud.write_bytes(b'ignore')

    def test_switch_and_return(self):
        self.m.switch(m.MOD)
        self.assertEqual(self.m.active(),m.MOD)
        self.slot.write_bytes(b'halifax-spot2')
        extra=self.m.saves/'journal0002'
        extra.write_bytes(b'new')
        self.m.switch(m.STOCK)
        self.assertEqual(self.slot.read_bytes(),b'original')
        self.assertFalse(extra.exists())
        self.slot.write_bytes(b'new progress')
        self.m.switch(m.MOD)
        self.assertEqual(self.slot.read_bytes(),b'halifax-spot2')
        self.assertEqual(extra.read_bytes(),b'new')
        self.m.switch(m.STOCK)
        self.assertEqual(self.slot.read_bytes(),b'new progress')
        self.assertEqual(self.cloud.read_bytes(),b'ignore')

    def test_upgrade_older_expansion(self):
        self.m.switch(m.MOD)
        self.slot.write_bytes(b'halifax-progress')
        # An older release: built differently and without a file this release adds.
        self.m.stamp.unlink()
        one=self.game/'data'/'one.bundle'
        one.write_bytes(b'art old mod')
        one.with_suffix('.halifax-sha256').write_bytes(m.digest(b'art old mod').encode())
        new=m.ROOT/'data'/'two.bundle'
        (self.game/'data'/'two.bundle').write_bytes(b'map')
        hashes={**m.HASHES,new:m.digest(b'map')}
        with patch.object(m,'HASHES',hashes):
            fresh=m.Manager(self.game,self.m.home,self.m.saves,guard=lambda:None)
            self.assertEqual(fresh.active(),m.MOD)
            self.assertTrue(fresh.stale())
            real=m.replace
            for fail in range(1,12):
                calls=0
                def interrupt(path,data):
                    nonlocal calls
                    calls+=1
                    if calls==fail:
                        raise OSError("interrupted")
                    real(path,data)
                self.m.stamp.unlink(missing_ok=True)
                one.write_bytes(b'art old mod')
                one.with_suffix('.halifax-sha256').write_text(m.digest(one.read_bytes()))
                two=self.game/'data'/'two.bundle'
                two.write_bytes(b'map')
                two.with_suffix('.halifax-original').unlink(missing_ok=True)
                two.with_suffix('.halifax-sha256').write_text(m.digest(b'map mod'))
                with patch.object(m,'replace',interrupt),self.assertRaises(OSError):
                    fresh.refresh()
                fresh.refresh()
                self.assertFalse(fresh.stale())
                self.assertEqual(two.read_bytes(),b'map mod')
                self.assertEqual(self.slot.read_bytes(),b'halifax-progress')
            fresh.switch(m.MOD)
            self.assertFalse(fresh.stale())
            self.assertEqual(one.read_bytes(),b'art mod')
            self.assertEqual((self.game/'data'/'two.bundle').read_bytes(),b'map mod')
            self.assertEqual(self.slot.read_bytes(),b'halifax-progress')
            fresh.switch(m.STOCK)
            self.assertEqual(fresh.active(),m.STOCK)
            self.assertEqual(self.slot.read_bytes(),b'original')
            self.assertEqual((self.game/'data'/'two.bundle').read_bytes(),b'map')

    def test_backup_corruption(self):
        self.m.switch(m.MOD)
        folder=self.m.backups/self.m.profiles()[m.STOCK]
        (folder/self.slot.name).write_bytes(b'corruption')
        with self.assertRaises(ValueError):self.m.switch(m.STOCK)
        self.assertEqual(self.m.active(),m.MOD)

    def test_live_guard(self):
        self.m.guard=lambda: m.require(False,'running')
        with self.assertRaises(ValueError):self.m.switch(m.MOD)
        self.assertFalse(self.m.home.exists())

    def test_external_update(self):
        self.m.switch(m.MOD)
        changed=next(iter(self.m.files.values()))
        changed.write_bytes(b'steam update')
        with self.assertRaises(ValueError):self.m.switch(m.STOCK)
        self.assertEqual(changed.read_bytes(),b'steam update')

    def test_unexpected_journal_change(self):
        def edit(progress):
            if progress.startswith('Building'):self.slot.write_bytes(b'cloud change')
        with self.assertRaises(ValueError):self.m.switch(m.MOD,edit)
        self.assertEqual(self.m.active(),m.STOCK)
        self.assertEqual(self.slot.read_bytes(),b'cloud change')

    def test_interrupted_transaction(self):
        real=m.replace
        def interrupt(p,b):
            if p.name=='one.bundle':raise KeyboardInterrupt
            real(p,b)
        with patch.object(m,'replace',interrupt),self.assertRaises(KeyboardInterrupt):
            self.m.switch(m.MOD)
        self.assertTrue(self.m.pending.exists())
        self.m.recover()
        self.assertEqual(self.m.active(),m.STOCK)
        self.assertEqual(self.slot.read_bytes(),b'original')

    def test_restore_failure(self):
        self.m.switch(m.MOD)
        self.slot.write_bytes(b'halifax-spot4')
        real=m.replace
        def fail(p,b):
            if p==self.slot and b==b'original':raise PermissionError
            real(p,b)
        with patch.object(m,'replace',fail),self.assertRaises(PermissionError):
            self.m.switch(m.STOCK)
        self.assertEqual(self.m.active(),m.MOD)
        self.assertEqual(self.slot.read_bytes(),b'halifax-spot4')

    def test_lost_history(self):
        self.m.switch(m.MOD)
        self.m.history.rename(self.root/'history')
        with self.assertRaises(ValueError):self.m.switch(m.STOCK)
        self.assertEqual(self.m.active(),m.MOD)

class Launcher(TestCase):
    def test_success_clears_failure(self):
        from unittest.mock import MagicMock
        with TemporaryDirectory() as folder, patch.dict('os.environ',LOCALAPPDATA=folder), \
             patch.dict('sys.modules',{'tkinter':MagicMock(),'PIL.ImageTk':MagicMock()}):
            import tides
            with patch.object(tides,'HOME',Path(folder)), patch.object(tides,'manager') as manager, \
                 patch.object(tides,'default_root'), patch('sys.argv',['tides','--check']):
                failure=Path(folder)/'failure.txt'
                failure.write_text('old crash')
                manager.return_value.active.side_effect=[ValueError(),m.STOCK]
                with self.assertRaises(ValueError):tides.main()
                self.assertTrue(failure.exists())
                self.assertEqual(tides.main(),0)
                self.assertFalse(failure.exists())

    def test_notices(self):
        from types import SimpleNamespace
        import package
        dists=[SimpleNamespace(name=n,version='1',files=[]) for n in
               ('fmod-toolkit','fmod_toolkit','PyFMODEx','UnityPy')]
        with patch.object(package.metadata,'distributions',return_value=dists), \
             patch.object(Path,'read_text',return_value='Python'), patch.object(Path,'write_text') as write:
            package.notices()
            notices=write.call_args.args[0]
            self.assertNotIn('fmod',notices.lower())
            self.assertIn('UnityPy',notices)

if __name__=='__main__':main()
