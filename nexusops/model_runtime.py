"""Start checksum-verified local model servers in the foreground; Ctrl+C stops both."""
import argparse
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from .portable_models import download

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--models",type=Path,default=Path("models"))
    p.add_argument("--logs",type=Path,default=Path("runs"))
    args=p.parse_args()
    models=args.models.resolve();logs=args.logs.resolve()
    download(models)
    server=next((models/"runtime").rglob("llama-server.exe"))
    check=subprocess.run([str(server),"--version"],cwd=server.parent,capture_output=True,timeout=30)
    if check.returncode:
        raise SystemExit(f"llama.cpp startup failed: {check.returncode}. Check Microsoft Visual C++ x64 Redistributable.")
    logs.mkdir(parents=True,exist_ok=True)
    processes=[];streams=[]
    try:
        for port,name,weights,flags in [(8766,"chat","qwen.gguf",["-c","4096","-t","4","--alias","qwen"]),(8767,"embed","nomic.gguf",["--embedding","--pooling","mean","-c","4096","-t","2","--alias","nomic"])]:
            # Refuse to start another service on occupied port.
            import socket
            with socket.socket() as s:s.bind(("127.0.0.1",port))
            log=(logs/f"llama-{name}.log").open("wb");streams.append(log)
            proc=subprocess.Popen([str(server),"-m",str(models/weights),"--host","127.0.0.1","--port",str(port),*flags],cwd=server.parent,stdout=log,stderr=subprocess.STDOUT)
            processes.append((port,proc))
        deadline=time.monotonic()+180
        pending={port for port,_ in processes}
        while pending and time.monotonic()<deadline:
            for port,proc in processes:
                if proc.poll() is not None:raise RuntimeError(f"Model service {port} exited: {proc.returncode}")
                if port in pending:
                    try:
                        with urlopen(f"http://127.0.0.1:{port}/health",timeout=2) as response:
                            if response.status==200:pending.remove(port)
                    except OSError:pass
            time.sleep(1)
        if pending:raise RuntimeError(f"Health timeout: {sorted(pending)}")
        print("LOCAL_MODELS_READY: 8766, 8767",flush=True)
        while all(proc.poll() is None for _,proc in processes):time.sleep(2)
        raise RuntimeError("A model service stopped; inspect logs")
    except KeyboardInterrupt:pass
    finally:
        for _,proc in processes:
            if proc.poll() is None:proc.terminate()
        for _,proc in processes:
            try:proc.wait(timeout=8)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        for stream in streams:stream.close()
if __name__=="__main__":main()
