import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from nexusops import deploy

class RuntimeRepairTests(unittest.TestCase):
    def test_prepare_repairs_corrupt_extracted_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);runtime=root/"runtime";runtime.mkdir()
            exe=runtime/"llama-server.exe";exe.write_bytes(b"corrupted")
            archive=root/"llama-cpu.zip"
            with zipfile.ZipFile(archive,"w") as z:z.writestr("llama-server.exe",b"verified")
            artifacts=[(archive.name,"https://unused.invalid",archive.stat().st_size,hashlib.sha256(archive.read_bytes()).hexdigest())]
            def repair(path):
                with zipfile.ZipFile(path/"llama-cpu.zip") as z:z.extractall(path/"runtime")
            with patch.object(deploy,"ARTIFACTS",artifacts),patch.object(deploy,"download",side_effect=repair) as download,patch.object(deploy.subprocess,"run",return_value=type("Result",(),{"returncode":0})()):
                with self.assertRaises(RuntimeError):deploy.runtime(root,False)
                self.assertEqual(deploy.runtime(root,True),exe)
                download.assert_called_once_with(root)
            self.assertEqual(exe.read_bytes(),b"verified")
