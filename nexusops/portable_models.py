"""Pinned, checksum-verified CPU model runtime and weights. All files remain local."""
import hashlib
from pathlib import Path
import subprocess
import zipfile

ARTIFACTS = [
    ("llama-cpu.zip","https://github.com/ggml-org/llama.cpp/releases/download/b12864/llama-b12864-bin-win-cpu-x64.zip",25421270,"758fc7c4e1d1e80e5657367c4327673045972b1d92687c6293889577c01261f0"),
    ("qwen.gguf","https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf",491400032,"74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"),
    ("nomic.gguf","https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF/resolve/0188c9bf409793f810680a5a431e7b899c46104c/nomic-embed-text-v1.5.Q4_K_M.gguf",84106624,"d4e388894e09cf3816e8b0896d81d265b55e7a9fff9ab03fe8bf4ef5e11295ac")
]
def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def download(root):
    root.mkdir(parents=True,exist_ok=True)
    for name,url,size,sha in ARTIFACTS:
        target=root/name
        if target.exists() and target.stat().st_size==size and digest(target)==sha:
            print("Already verified",name,flush=True)
            continue
        part=root/(name+".part")
        if not part.exists() or part.stat().st_size!=size:
            subprocess.run(["curl.exe","--fail","--location","--retry","3","--connect-timeout","30","--max-time","3600","--continue-at","-","--output",str(part),url],check=True)
        if part.stat().st_size!=size or digest(part)!=sha:
            raise ValueError(f"Checksum mismatch: {name}; retained partial file")
        part.replace(target)
        print("Verified",name,size,flush=True)
    runtime=root/"runtime"
    runtime.mkdir(exist_ok=True)
    with zipfile.ZipFile(root/"llama-cpu.zip") as z:
        for item in z.infolist():
            if not (runtime/item.filename).resolve().is_relative_to(runtime.resolve()):
                raise ValueError("Unsafe zip path")
        z.extractall(runtime)
    server=list(runtime.rglob("llama-server.exe"))
    if len(server)!=1:
        raise ValueError("Expected one llama-server executable")
    print("Runtime:",server[0],flush=True)
if __name__=="__main__":
    download(Path("models"))

