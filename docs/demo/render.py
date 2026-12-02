#!/usr/bin/env python3
"""Render README screenshots of the report page with fictional sample data.

Usage: python3 docs/demo/render.py
Needs Google Chrome. Writes docs/images/*.png.
The real page reads from the artifact database; this swaps in a tiny in-memory stand-in.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "docs", "images")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

MOCK = """<script>
const SAMPLE = %s;
function snap(docs){return {docs, size: docs.length, empty: !docs.length, metadata:{fromCache:false,hasPendingWrites:false}, docChanges(){return []}};}
function d(id, data){return {id, exists:true, data:()=>data, metadata:{fromCache:false,hasPendingWrites:false}};}
function coll(name){
  const q = {
    limit(){return q}, orderBy(){return q}, where(){return q},
    doc(id){return {set: async()=>{}, update: async()=>{}}},
    onSnapshot(next){
      setTimeout(()=>{
        if(name==="listings") next(snap(SAMPLE.listings.map(l=>d(l.uid.replace(":","_"), l))));
        if(name==="ratings") next(snap(Object.entries(SAMPLE.ratings).map(([k,v])=>d(k,v))));
        if(name==="runs") next(snap([d(SAMPLE.run.date, SAMPLE.run)]));
      }, 10);
      return ()=>{};
    }
  };
  return q;
}
window.claude = { use: async (n) => n === "db" ? { collection: coll, doc(){} } : null };
</script>"""

SKELETON = ('<!doctype html><html%s><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>body{margin:0;font:14px system-ui}img{max-width:100%%}[hidden]{display:none!important}</style>'
            '</head><body>%s%s</body></html>')


def main():
    with open(os.path.join(HERE, "sample-data.json")) as f:
        sample = json.load(f)
    with open(os.path.join(ROOT, "report", "index.html")) as f:
        page = f.read()
    mock = MOCK % json.dumps(sample).replace("<", "\\u003c")
    os.makedirs(OUT, exist_ok=True)
    shots = [("report-desktop.png", ' data-theme="light"', "1280,1180"),
             ("report-dark.png", ' data-theme="dark"', "1280,1180"),
             ("report-mobile.png", ' data-theme="light" style="width:390px;margin-left:55px"', "500,1400")]
    with tempfile.TemporaryDirectory() as tmp:
        for name, attr, size in shots:
            html = os.path.join(tmp, name + ".html")
            with open(html, "w") as f:
                f.write(SKELETON % (attr, mock, page))
            out = os.path.join(OUT, name)
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            f"--window-size={size}", "--virtual-time-budget=6000",
                            f"--screenshot={out}", "file://" + html],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if "mobile" in name:  # headless Chrome's viewport can't go below 500px: lay out at 390px, centred (55px offset), then centre-crop
                subprocess.run(["sips", "-c", "1400", "390", out],
                               check=True, stdout=subprocess.DEVNULL)
            print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    sys.exit(main())
