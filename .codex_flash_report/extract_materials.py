import ast
import json
from pathlib import Path


ROOT = Path(r"C:\sorce\document_now\circuit_project\exp\FLASH烧录")


def show_notebook(path: Path) -> None:
    nb = json.loads(path.read_text(encoding="utf-8"))
    print("\n" + "=" * 88)
    print(path.name)
    print("kernel:", nb.get("metadata", {}).get("kernelspec", {}))
    for idx, cell in enumerate(nb.get("cells", [])):
        print(f"\n--- CELL {idx} [{cell.get('cell_type')}] exec={cell.get('execution_count')} ---")
        print("".join(cell.get("source", [])))
        for out_idx, output in enumerate(cell.get("outputs", [])):
            print(f"[OUTPUT {out_idx} type={output.get('output_type')}]")
            if "text" in output:
                print("".join(output["text"]))
            if "ename" in output:
                print(output.get("ename"), output.get("evalue"))
            for mime, payload in output.get("data", {}).items():
                if mime.startswith("image/"):
                    size = len(payload) if isinstance(payload, str) else sum(map(len, payload))
                    print(f"{mime}: <{size} base64 chars>")
                else:
                    text = "".join(payload) if isinstance(payload, list) else str(payload)
                    print(mime, text)


def show_python_outline(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    print("\n" + "=" * 88)
    print(path.name)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            print(f"FUNC line {node.lineno}: {node.name}({', '.join(args)})")
        elif isinstance(node, ast.ClassDef):
            print(f"CLASS line {node.lineno}: {node.name}")
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    args = [a.arg for a in child.args.args]
                    print(f"  METHOD line {child.lineno}: {child.name}({', '.join(args)})")
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            names = []
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    names.append(target.id)
            if names:
                print(f"CONST line {node.lineno}: {', '.join(names)}")


for notebook in (ROOT / "NT51950-burn.ipynb", ROOT / "NT51950-TEST.ipynb"):
    show_notebook(notebook)

for source in (ROOT / "flash.py", ROOT / "jtoollib.py"):
    show_python_outline(source)

print("\n" + "=" * 88)
print("BIN inventory")
for binary in sorted(ROOT.glob("*.bin")):
    import hashlib
    import zlib
    payload = binary.read_bytes()
    ff_count = payload.count(0xFF)
    zero_count = payload.count(0x00)
    print(binary.name)
    print(" size:", len(payload))
    print(" crc32:", f"0x{zlib.crc32(payload) & 0xFFFFFFFF:08X}")
    print(" sum32:", f"0x{sum(payload) & 0xFFFFFFFF:08X}")
    print(" sha256:", hashlib.sha256(payload).hexdigest())
    print(" ff_bytes:", ff_count, f"({ff_count / len(payload):.2%})")
    print(" zero_bytes:", zero_count, f"({zero_count / len(payload):.2%})")
    pages = [payload[i:i + 256] for i in range(0, len(payload), 256)]
    print(" all_ff_pages:", sum(page == b"\xFF" * len(page) for page in pages), "/", len(pages))
    print(" all_zero_pages:", sum(page == b"\x00" * len(page) for page in pages), "/", len(pages))
    print(" first32:", payload[:32].hex(" ").upper())
    print(" last32:", payload[-32:].hex(" ").upper())

bins = sorted(ROOT.glob("*.bin"))
if len(bins) == 2:
    a, b = (p.read_bytes() for p in bins)
    diffs = [idx for idx, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
    print("diff_bytes:", len(diffs))
    if diffs:
        print("diff_range:", f"0x{diffs[0]:06X}~0x{diffs[-1]:06X}")
