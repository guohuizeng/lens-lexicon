# -*- coding: utf-8 -*-
"""
镜头词条 · 本地代理
------------------------------------------------------------
作用：
  1) 把当前目录下的 index.html 用 http:// 提供出来（页面才能调用接口）
  2) 提供一个 /api/name 接口，把照片转发给视觉模型，避开浏览器的跨域限制
  3) 密钥只放在本机的 key.txt 里，不会出现在网页代码中

用法：双击同目录的「启动.bat」，或者命令行执行  python server.py
"""

import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor, wait as _futures_wait
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(ROOT, "key.txt")
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODELS = [m.strip() for m in (os.environ.get("LL_MODEL") or "glm-4.5v,glm-4v-flash").split(",") if m.strip()]
MODEL = MODELS[0]
DICT_API = "https://api.dictionaryapi.dev/api/v2/entries/en/"
DICT_CACHE_FILE = os.path.join(ROOT, "dict_cache.json")
_dict_cache = {}
_dict_lock = threading.Lock()
_last_cache_save = 0.0
DEFAULT_PROMPT = (
    "这是一张日常照片，列出画面中具体的物体的英文名和中文名，最多 14 个，"
    "每个给出 0-1000 的图片内坐标。只输出 JSON。"
)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def read_key():
    key = os.environ.get("BIGMODEL_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    return line
    return ""


def call_model(image_data_url, prompt):
    key = read_key()
    if not key:
        raise RuntimeError("没有找到密钥：请在 key.txt 里放一行 API Key，或设置环境变量 BIGMODEL_API_KEY")

    last = None
    for model in MODELS:
        try:
            return _call_one(model, key, image_data_url, prompt)
        except RuntimeError as e:
            last = str(e)
            # 这个模型不可用（限流 / 没权限 / 不存在）→ 换下一个
            sys.stdout.write("  · %s 不可用：%s\n" % (model, last[:120]))
            continue
    raise RuntimeError(last or "请求失败")


def _call_one(model, key, image_data_url, prompt):
    body = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_data_url}},
                {"type": "text", "text": prompt or DEFAULT_PROMPT},
            ],
        }],
        "temperature": 0.1,
        "max_tokens": 2000,
    }
    if model != "glm-4v-flash":
        body["thinking"] = {"type": "disabled"}
    data = json.dumps(body).encode("utf-8")
    last = None
    for attempt in range(2):
        req = urllib.request.Request(API_URL, data=data, headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                d = json.loads(resp.read().decode("utf-8"))
            msg = d["choices"][0]["message"]["content"]
            usage = d.get("usage", {})
            usage["model"] = model
            return msg, usage
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")[:300]
            except Exception:
                pass
            last = "HTTP %s %s" % (e.code, detail)
            if e.code in (429, 500, 502, 503):
                time.sleep(1.2 * (attempt + 1))
                continue
            raise RuntimeError(last)
        except Exception as e:
            last = str(e)
            time.sleep(1.0)
    raise RuntimeError(last or "请求失败")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if "/api/" in (self.path or ""):
            sys.stdout.write("  · %s\n" % (fmt % args))

    def _json(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/ping":
            return self._json(200, {"ok": True, "model": MODELS[0], "models": MODELS, "lan": lan_ip(), "port": self.server.server_address[1], "hasKey": bool(read_key())})
        if parsed.path == "/api/dict":
            word = (urllib.parse.parse_qs(parsed.query).get("word") or [""])[0]
            if not word.strip():
                return self._json(400, {"error": "缺少 word 参数"})
            try:
                return self._json(200, dict_lookup(word))
            except Exception as e:
                return self._json(502, {"error": "查词失败：%s" % e})
        if parsed.path == "/api/dict-batch":
            raw = (urllib.parse.parse_qs(parsed.query).get("words") or [""])[0]
            words = []
            for w in raw.split(","):
                w = w.strip()[:40]
                if w and w.lower() not in [x.lower() for x in words]:
                    words.append(w)
            words = words[:30]
            if not words:
                return self._json(200, {"items": {}})
            items = {}

            def one(w):
                try:
                    return w, dict_lookup(w)
                except Exception as e:
                    return w, {"word": w, "found": False, "meanings": [], "error": str(e)}

            pool = ThreadPoolExecutor(max_workers=4)
            try:
                futs = {pool.submit(one, w): w for w in words}
                done, not_done = _futures_wait(list(futs.keys()), timeout=16)
                for f in done:
                    try:
                        w, res = f.result(timeout=0)
                        items[w] = res
                    except Exception:
                        pass
                for f in not_done:
                    items[futs[f]] = {"word": futs[f], "found": False,
                                      "meanings": [], "error": "timeout"}
            finally:
                # 不能等未完成的线程，否则批量请求会被最慢的词拖住
                pool.shutdown(wait=False)
            _save_dict_cache(force=True)
            return self._json(200, {"items": items})
        if self.path in ("/", ""):
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/name":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8"))
        except Exception as e:
            return self._json(400, {"error": "请求内容读不出来：%s" % e})

        image = payload.get("image") or ""
        if not image.startswith("data:image/"):
            return self._json(400, {"error": "缺少图片数据"})

        started = time.time()
        try:
            text, usage = call_model(image, payload.get("prompt"))
        except Exception as e:
            return self._json(502, {"error": str(e)})

        print("  · 命名完成 %.1fs  tokens=%s" % (time.time() - started, usage.get("total_tokens", "?")))
        return self._json(200, {"text": text, "usage": usage, "model": MODEL})


def _load_dict_cache():
    global _dict_cache
    try:
        with open(DICT_CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            _dict_cache = data
    except Exception:
        _dict_cache = {}


def _save_dict_cache(force=False):
    global _last_cache_save
    now = time.time()
    if not force and now - _last_cache_save < 1.2:   # 批量查词时别每个词都写盘
        return
    _last_cache_save = now
    try:
        tmp = DICT_CACHE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_dict_cache, f, ensure_ascii=False)
        os.replace(tmp, DICT_CACHE_FILE)
    except Exception:
        pass


def _shape_dict(entries, word):
    """把词典原始数据压成页面要的形状：音标 + 最多 2 个词性 × 2 条英文释义
    只取前两条，是因为 Wiktionary 往后的义项经常是方言/冷门意思（steamer 会蹦出婴儿奶泡、潜水服），
    对学习者是噪声。"""
    ipa = ""
    audio = ""
    meanings = []
    for entry in entries:
        if not ipa or not audio:
            for p in (entry.get("phonetics") or []):
                if not ipa and (p.get("text") or "").strip():
                    ipa = p["text"].strip()
                if not audio and (p.get("audio") or "").strip():
                    audio = p["audio"].strip()
        for m in (entry.get("meanings") or []):
            if len(meanings) >= 3:
                break
            defs = []
            for d in (m.get("definitions") or [])[:2]:
                text = (d.get("definition") or "").strip()
                if not text:
                    continue
                defs.append({"def": text, "eg": (d.get("example") or "").strip()})
            if defs:
                meanings.append({"pos": (m.get("partOfSpeech") or "").strip(), "defs": defs})
    return {"word": word, "found": bool(meanings), "ipa": ipa, "audio": audio,
            "meanings": meanings, "source": "dictionaryapi.dev"}


def _clean_youdao_text(s):
    """去掉 <b> 标签和夹在里面的中文翻译（柯林斯条目常写成 "…… event, etc 招牌"、
    "… with a ladle. (尤指用长柄勺)舀; 盛"）——学生要的是纯英文语境"""
    s = re.sub(r"<[^>]+>", "", s or "")
    s = re.sub(r"[\s（(]*[\u4e00-\u9fa5][\u4e00-\u9fa5（）()【】、，。；：·;,.\s]*", " ", s)
    s = re.sub(r"\s+([.,;:])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip(" ;,.")


def _cap_first(s):
    s = (s or "").strip()
    if not s:
        return s
    if s[0].islower():
        s = s[0].upper() + s[1:]
    if s[-1] not in ".!?":
        s += "."
    return s


def _pos_rank(pos):
    """画面里都是实物，名词义项优先；动词其次；其他最后"""
    p = (pos or "").strip().lower()
    if p.startswith("n") or p == "noun":
        return 0
    if p.startswith("v"):
        return 1
    return 2


def _shape_youdao(data, word):
    """有道：优先柯林斯（整句、学习者向），没有就用 WordNet 的简短英文释义。
    名词义项排前面——拍的是东西，不是动作。"""
    out = {"word": word, "found": False, "ipa": "", "meanings": [], "source": ""}

    try:
        ec_words = (data.get("ec") or {}).get("word") or []
        if isinstance(ec_words, list) and ec_words:
            ph = (ec_words[0].get("usphone") or ec_words[0].get("ukphone") or "").strip()
            ph = ph.split(";")[0].strip()
            if ph:
                out["ipa"] = "/" + ph + "/"
    except Exception:
        pass

    pool = []
    source = ""
    for block in ((data.get("collins") or {}).get("collins_entries") or [])[:3]:
        for ent in (((block.get("entries") or {}).get("entry")) or []):
            for te in (ent.get("tran_entry") or []):
                pos = ((te.get("pos_entry") or {}).get("pos") or "").strip().lower()
                text = _clean_youdao_text(te.get("tran"))
                if not text:
                    continue
                eg = ""
                sents = ((te.get("exam_sents") or {}).get("sent") or [])
                if isinstance(sents, dict):
                    sents = [sents]
                for one in sents:
                    eg = (one.get("eng_sent") or "").strip()
                    if eg:
                        break
                pool.append({"pos": pos, "defs": [{"def": text, "eg": eg}]})
    if pool:
        source = "Collins COBUILD"

    if not pool:
        ee = ((data.get("ee") or {}).get("word") or {})
        for trs in (ee.get("trs") or []):
            pos = (trs.get("pos") or "").strip()
            defs = []
            for tr in (trs.get("tr") or [])[:2]:
                txt = ((tr.get("l") or {}).get("i") or "").strip()
                if txt:
                    defs.append({"def": _cap_first(txt), "eg": ""})
            if defs:
                pool.append({"pos": pos, "defs": defs})
        if pool:
            source = "WordNet"

    pool.sort(key=lambda m: _pos_rank(m.get("pos")))
    out["meanings"] = pool[:3]
    out["found"] = bool(pool)
    out["source"] = source
    return out


def _lookup_youdao(key):
    url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(key)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return _shape_youdao(data, key)


def _lookup_freedict(key):
    """备用源（境外，慢，有时连不上），只用一次、短超时"""
    url = DICT_API + urllib.parse.quote(key)
    req = urllib.request.Request(url, headers={"User-Agent": "LensLexicon/1.0"})
    with urllib.request.urlopen(req, timeout=6) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if isinstance(data, list) and data:
        return _shape_dict(data, key)
    return None


def dict_lookup(word):
    key = " ".join((word or "").lower().split())[:40]
    if not key:
        return {"word": "", "found": False, "meanings": []}
    with _dict_lock:
        if key in _dict_cache:
            return _dict_cache[key]

    result = None
    errors = []
    # 主源：有道（国内直连，0.2-0.5s，带柯林斯 / WordNet 英文释义）
    try:
        result = _lookup_youdao(key)
    except Exception as e:
        errors.append("youdao: %s" % e)
    # 备用：dictionaryapi.dev
    if result is None or not result.get("found"):
        try:
            alt = _lookup_freedict(key)
            if alt and alt.get("found"):
                result = alt
        except Exception as e:
            errors.append("freedict: %s" % e)

    # 整词查不到（paper bag 这类短语）→ 退一步查最后一个词
    if (result is None or not result.get("found")) and " " in key:
        sub = dict_lookup(key.split()[-1])
        if sub.get("found"):
            result = dict(sub)
            result["word"] = key
            result["via"] = sub.get("word")

    if result is None:
        return {"word": key, "found": False, "meanings": [], "error": "network",
                "detail": " | ".join(errors)[:200]}
    if not result.get("found") and errors:
        result["detail"] = " | ".join(errors)[:200]

    with _dict_lock:
        _dict_cache[key] = result
        if len(_dict_cache) > 1500:
            for k in list(_dict_cache)[:300]:
                _dict_cache.pop(k, None)
    _save_dict_cache()
    return result


def pick_port(start=8787, tries=8):
    for p in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return start


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return ""


def main():
    _load_dict_cache()
    if not read_key():
        print("！ 还没有密钥：请把 API Key 写进 key.txt（一行），或设置环境变量 BIGMODEL_API_KEY")
    port = pick_port()
    url = "http://127.0.0.1:%d/" % port
    ip = lan_ip()
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)

    print("=" * 58)
    print("  镜头词条 · 本地服务已启动")
    print("  电脑打开：%s" % url)
    if ip:
        print("  手机打开：http://%s:%d/  （手机和电脑连同一个 WiFi）" % (ip, port))
    print("  模型：%s（前面的不可用时自动换下一个）" % " / ".join(MODELS))
    print("  关掉这个黑窗口就停止服务")
    print("=" * 58)

    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()