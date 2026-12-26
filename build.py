"""在本仓库根目录执行 python build.py，需要 Pillow 与 fonttools。"""
from pathlib import Path
import json, gzip, hashlib, base64, io, re, collections
from fontTools.ttLib import TTFont
from PIL import ImageFont, ImageDraw, Image

def sha(data):
    return hashlib.sha256(data).hexdigest()

def sample(path, style):
    with TTFont(path, lazy=True) as face:
        assert "glyf" in face
        cm = face.getBestCmap()
        examples = {
            "西文": "Sing Together", "日文": "星空の歌", "韩文": "별빛 속의 노래",
            "繁体": "山海之間的歌", "注音": "山海之間的歌"
        }
        choices = [examples.get(style, "山海之间的歌"), "星光照山海", "山海月光", "天人山水", "各唱各挑戰", "Sing Together"]
        text = next((x for x in choices if all(ord(c) in cm or c==' ' for c in x)), None)
        if not text:
            raise ValueError(str(path) + ' 无法生成字样')
    font = ImageFont.truetype(str(path), 60)
    left, top, right, bottom = font.getbbox(text)
    scale = min(1, 446 / max(right-left,1), 84 / max(bottom-top,1))
    font = ImageFont.truetype(str(path), int(60*scale))
    left, top, right, bottom = font.getbbox(text)
    pic = Image.new("RGBA", (480,94), (255,255,255,0))
    ImageDraw.Draw(pic).text((12-left, (94-top-bottom)//2),text,font=font,fill='white')
    buf = io.BytesIO()
    pic.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def record(file):
    d = file.parent
    meta = json.loads(file.read_text(encoding="utf-8-sig"))
    assert meta["source"].startswith("https://")
    ttf = d/'font.ttf'
    license_text=(d/'OFL.txt').read_text(encoding='utf-8-sig').strip()
    assert re.search('open font license',license_text,re.I) and len(license_text)>3000, d
    digest=sha(ttf.read_bytes())
    assert d.name==digest[:20] and ttf.stat().st_size < 64*1024*1024
    return dict(name=meta["name"],style=meta["style"],source=meta["source"],
                designer=meta["designer"],license="OFL-1.1",licenseText=license_text,
                sha256=digest, family='ESCCloud'+d.name, size=ttf.stat().st_size,
                preview=sample(ttf,meta["style"]))

def rank(f):
    style=f['style']
    return ({"繁体":1,"注音":2,"日文":3,"韩文":4,"西文":5}.get(style,0),style,f['name'])

def main():
    files=sorted((Path("fonts")).glob("*/info.json"))
    data=sorted([record(f) for f in files],key=rank)
    assert data and len(data)==len(set(f["family"] for f in data))
    out=json.dumps({"version":1,"fonts":data},ensure_ascii=False,separators=(',',':')).encode()
    Path("index.json.gz").write_bytes(gzip.compress(out,compresslevel=9,mtime=0))
    docs=["# 各唱各挑战 · 开源 TTF 字体库","",
          f"这里有 {len(data)} 个不同的 TTF 文件。打开[各唱各挑战](https://github.com/MeowAndy/Each-sings-challenges/releases/latest)中的姓名或歌词字体库即可按需下载。只下载选中的字体，首次下载后可离线使用。","",
          "以下字体来自上游公开发行版本，保留 SIL Open Font License 1.1。每个文件夹都附有原始版权和许可。单独下载或再分发时，请一同保留相应的 OFL.txt。不同语种的字符覆盖不同，制作视频时请预览所需文字。","",
          "## 更新目录","","在 fonts 下按原版 TTF 的 SHA-256 前 20 位小写十六进制字符建目录，加入 font.ttf、OFL.txt 和 info.json。检查授权、版权和上游地址，安装 Pillow、fonttools 后运行 \x60python build.py\x60。确认字样、名称和许可正确，再提交生成的目录与各字体文件。保留旧目录以兼容已保存的工程。","",
          "## 字体清单","","| 字体 | 分类 | 大小 | 来源及授权 |","|---|---|---:|---|"]
    for f in data:
        folder='fonts/'+f['sha256'][:20]+'/'
        docs.append(f"| [{f['name']}]({folder}font.ttf) | {f['style']} | {f['size']/1048576:.2f} MB | [上游]({f['source']}) · [OFL]({folder}OFL.txt) |")
    Path('README.md').write_text('\n'.join(docs)+'\n',encoding='utf8',newline='\n')
    print(len(data),'fonts', sum(f['size'] for f in data), 'bytes', Path('index.json.gz').stat().st_size,'index bytes')
    print(collections.Counter(f['style'] for f in data))
if __name__=="__main__":
    main()
