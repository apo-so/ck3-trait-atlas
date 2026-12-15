"""Rebuild the lightweight WebP resources from the full edition.

The release build can use the pinned cache without a browser. Forced conversion
uses Chrome's encoder to preserve transparent edges and consistent thumbnail sizes.
"""

import base64
import io


def slim(uri):
    from PIL import ImageCms

    b = base64.b64decode(uri.split(",", 1)[1])
    # 移除 Chromium 编码器反复附加的相同标准 sRGB 配置，未改任何像素块。
    if b[12:16] == b"VP8X" and b[30:34] == b"ICCP":
        tag = int.from_bytes(b[34:38], "little")
        cf = b[38 : 38 + tag]
        assert ImageCms.getProfileName(ImageCms.ImageCmsProfile(io.BytesIO(cf))).strip() == "sRGB"
        keep = bytearray(b[:30] + b[38 + tag + (tag % 2) :])
        keep[20] &= 0xDF
        keep[4:8] = (len(keep) - 8).to_bytes(4, "little")
        uri = "data:image/webp;base64," + base64.b64encode(keep).decode("ascii")
    return uri


def ranges(wh):
    w, h = wh
    if wh == (400, 209):
        return 270, 0.61
    if wh == (1200, 260):
        return 810, 0.64
    if max(w, h) >= 800:
        if w == h:
            return 488, 0.65
        return 760, 0.61
    if w == 260 and h == 400:
        return 158, 0.67
    if w == 110 and h == 73:
        return 110, 0.68
    if max(w, h) <= 120:
        if w == 73 and h == 112:
            return 68, 0.74
        if max(w, h) >= 96:
            return 82, 0.74
        return 70, 0.74
    if w == h and w >= 290:
        return w, 0.8
    return min(w, 300), 0.73


encode = """async rows=>{
 const out=[];
 for(const {id,uri,wh,w,q} of rows){
  const decoded=await createImageBitmap(await(await fetch(uri)).blob());
  if(decoded.width!==wh[0]||decoded.height!==wh[1])throw Error('size mismatch');
  const canvas=new OffscreenCanvas(w,Math.round(wh[1]*w/wh[0]));
  const ctx=canvas.getContext('2d',{alpha:true});
  ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(decoded,0,0,canvas.width,canvas.height);decoded.close();
  if(wh[0]===400||wh[0]===1200||wh[1]<=130||wh[0]===260){
    const data=ctx.getImageData(0,0,canvas.width,canvas.height);
    const z=data.data,qAlpha=wh[0]===400?17:wh[0]===1200?15:8.22580645161;
    for(let i=3;i<z.length;i+=4)z[i]=Math.round(Math.round(z[i]/qAlpha)*qAlpha);
    ctx.putImageData(data,0,0)
  }
  const b=await canvas.convertToBlob({type:'image/webp',quality:q});
  if(b.type!=='image/webp')throw Error(b.type);
  const s=await new Promise((ok,err)=>{let r=new FileReader();r.onerror=err;r.onload=()=>ok(r.result);r.readAsDataURL(b)});
  let result=s.length<uri.length?s:uri;
  const probe=await createImageBitmap(await (await fetch(result)).blob());
  out.push({id,result,wh:[probe.width,probe.height]});probe.close();
 }
 return out
}"""


def reencode(blobs, channel="chrome"):
    if not blobs:
        return []
    try:
        from PIL import Image
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("For new or re-encoded art install requirements-tools.txt") from exc
    output = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel, headless=True)
        page = browser.new_page(offline=True)
        for i in range(0, len(blobs), 18):
            jobs = []
            for n, raw in enumerate(blobs[i : i + 18]):
                data = base64.b64decode(raw, validate=True)
                with Image.open(io.BytesIO(data)) as img:
                    wh = img.size
                    if img.format != "WEBP":
                        raise ValueError("Expected WebP asset")
                width, quality = ranges(wh)
                jobs.append(dict(id=n, uri="data:image/webp;base64," + raw, wh=wh, w=width, q=quality))
            answers = page.evaluate(encode, jobs)
            if len(answers) != len(jobs):
                raise RuntimeError("Missing WebP conversion result")
            for n, result in enumerate(answers):
                if result["id"] != n:
                    raise RuntimeError("Unexpected image order")
                payload = slim(result["result"]).split(",", 1)[1]
                if len(payload) > len(blobs[i + n]):
                    raise ValueError("Re-encoded image is larger than its source")
                output.append(payload)
        browser.close()
    return output
