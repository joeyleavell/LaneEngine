"""The store on the internet: uploads to a private Cloudflare R2 bucket, and invite codes.

What it needs to know is in ~/.lane-store.json, which only `publish.py --setup` writes. It holds the
bucket's key and the invite codes: it never goes into the store or the repository.
"""
import concurrent.futures, datetime, getpass, hashlib, hmac, http.client, json, os, secrets, sys, threading
import urllib.parse, xml.etree.ElementTree as xml
from pathlib import Path

SETTINGS = Path(os.environ.get("LANE_STORE_SETTINGS") or Path.home() / ".lane-store.json")
AT_ONCE = 16


def load():
    if not SETTINGS.exists():
        sys.exit("The store has no place on the internet yet: run publish.py --setup")
    return json.loads(SETTINGS.read_text(encoding="utf-8"))


def save(s):
    part = SETTINGS.with_name(SETTINGS.name + ".part")
    part.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
    os.replace(part, SETTINGS)


def signature(method, host, path, query, headers, body_sha, key_id, secret, region, now):
    """AWS Signature Version 4 for S3: the Authorization header. `headers` are the signed ones."""
    day, names = now[:8], ";".join(sorted(headers))
    canonical = "\n".join([method, path, query, *(f"{k}:{headers[k]}" for k in sorted(headers)), "", names, body_sha])
    scope = f"{day}/{region}/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", now, scope, hashlib.sha256(canonical.encode()).hexdigest()])
    k = ("AWS4" + secret).encode()
    for part in (day, region, "s3", "aws4_request"):
        k = hmac.new(k, part.encode(), hashlib.sha256).digest()
    sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    return f"AWS4-HMAC-SHA256 Credential={key_id}/{scope},SignedHeaders={names},Signature={sig}"


class Bucket:
    def __init__(self, s):
        self.s, self.lines = s, threading.local()
        at = urllib.parse.urlsplit(s.get("endpoint") or f"https://{s['account']}.r2.cloudflarestorage.com")
        self.host, self.secure = at.netloc, at.scheme == "https"

    def ask(self, method, key="", query=None, body=b"", or_none=False):
        path = "/" + self.s["bucket"] + ("/" + urllib.parse.quote(key) if key else "")
        q = "&".join(f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
                     for k, v in sorted((query or {}).items()))
        sha = hashlib.sha256(body).hexdigest()
        why = ""
        for attempt in range(4):
            now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            headers = {"host": self.host, "x-amz-content-sha256": sha, "x-amz-date": now}
            headers["authorization"] = signature(method, self.host, path, q, dict(headers), sha,
                                                 self.s["key_id"], self.s["secret"], "auto", now)
            try:
                line = getattr(self.lines, "line", None)
                if line is None:
                    kind = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
                    line = self.lines.line = kind(self.host, timeout=60)
                line.request(method, path + ("?" + q if q else ""), body, headers)
                answer = line.getresponse()
                data = answer.read()
            except (OSError, http.client.HTTPException) as e:
                self.lines.line, why = None, str(e) or type(e).__name__
                continue
            if answer.status == 200:
                return data
            if answer.status == 404 and or_none:
                return None
            why = f"{answer.status} {answer.reason}"
            if answer.status < 500 and answer.status != 429:
                break
        sys.exit(f"The bucket refused {method} {key or 'its list'}: {why}")

    def names(self, prefix):
        found, more = set(), None
        while True:
            q = {"list-type": "2", "prefix": prefix}
            if more:
                q["continuation-token"] = more
            tree = xml.fromstring(self.ask("GET", query=q))
            for e in tree.iter():
                if e.tag.rpartition("}")[2] == "Key":
                    found.add(e.text)
            more = next((e.text for e in tree.iter() if e.tag.rpartition("}")[2] == "NextContinuationToken"), None)
            if not more:
                return found


def upload(store):
    """Everything the bucket lacks. store.json goes last: a version is offered once it is all there."""
    if not (store / "store.json").exists():
        sys.exit(f"No store in {store}")
    bucket = Bucket(load())
    # A store begun anew would count its versions from 1 again, and the bucket's 1 is another game.
    out = json.loads(bucket.ask("GET", "store.json", or_none=True) or '{"games": []}')
    here = {(g["id"], v["version"], v["bytes"], v["date"])
            for g in json.loads((store / "store.json").read_text(encoding="utf-8"))["games"] for v in g["versions"]}
    for g in out["games"]:
        for v in g["versions"]:
            if (g["id"], v["version"], v["bytes"], v["date"]) not in here:
                sys.exit(f"Not uploaded: the bucket has {g['name']} version {v['version']}, which {store} lacks "
                         "or has otherwise. Is this the store you uploaded before?")
    there = bucket.names("files/") | bucket.names("games/")
    new = [p for folder in ("files", "games") for p in sorted((store / folder).rglob("*"))
           if p.is_file() and p.suffix != ".part" and p.relative_to(store).as_posix() not in there]
    total, sent = sum(p.stat().st_size for p in new), 0

    def send(p):
        data, name = p.read_bytes(), p.relative_to(store).as_posix()
        if name.startswith("files/") and hashlib.sha256(data).hexdigest() != p.name:
            sys.exit(f"{p} is damaged: delete it and publish again")
        bucket.ask("PUT", name, body=data)
        return len(data)

    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        jobs = [pool.submit(send, p) for p in new]
        try:
            for k, job in enumerate(concurrent.futures.as_completed(jobs), 1):
                sent += job.result()
                print(f"\rUploading: {k} of {len(new)} files, {sent / 1e6:.1f} of {total / 1e6:.1f} MB", end="", flush=True)
        except BaseException:
            pool.shutdown(cancel_futures=True)
            print()
            raise
    bucket.ask("PUT", "store.json", body=(store / "store.json").read_bytes())
    print(f"{chr(10) if new else ''}Uploaded {len(new)} new files, {total / 1e6:.1f} MB")


def send_invites(s):
    hashes = {n: hashlib.sha256(c.encode()).hexdigest() for n, c in s["invites"].items()}
    Bucket(s).ask("PUT", "invites.json", body=json.dumps(hashes).encode())


def invite(name):
    s = load()
    code = s["invites"].get(name)
    if code is None:
        code = s["invites"][name] = "-".join(secrets.token_hex(3) for _ in range(5))
        save(s)
    send_invites(s)
    print(f"{name}'s invite code: {code}")


def uninvite(name):
    s = load()
    if s["invites"].pop(name, None) is None:
        sys.exit(f"{name} has no invite. Invited: {', '.join(s['invites']) or 'nobody'}")
    send_invites(s)   # first: a code is only forgotten here once it no longer works
    save(s)
    print(f"{name}'s code stops working within a minute")


def setup():
    old = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}

    def ask(key, words, hidden=False):
        had = old.get(key, "")
        hint = " [keep]" if had else ""
        given = (getpass.getpass if hidden else input)(f"{words}{hint}: ").strip()
        return given or had or sys.exit("Nothing given")

    s = dict(old, invites=old.get("invites", {}))
    s["account"] = ask("account", "Cloudflare account ID")
    s["bucket"] = ask("bucket", "Bucket (lane-games)") if old.get("bucket") else input("Bucket [lane-games]: ").strip() or "lane-games"
    s["key_id"] = ask("key_id", "Access Key ID")
    s["secret"] = ask("secret", "Secret Access Key (not shown)", hidden=True)
    s["url"] = ask("url", "The Worker's address (https://...)").rstrip("/")
    if not s["url"].startswith("https://"):
        sys.exit("The Worker's address starts with https://")
    Bucket(s).names("games/")   # says so when the key is wrong
    save(s)
    print(f"The bucket answers. Saved in {SETTINGS}: keep that file to yourself")
