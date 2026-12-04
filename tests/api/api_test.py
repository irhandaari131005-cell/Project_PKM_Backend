"""Test API cepat (smoke, positive, negative, edge, RBAC) untuk pkm-backend. Lihat tests/api/README.md.
Jalankan: python tests/api/api_test.py [base_url]   (default http://127.0.0.1:8080)
Semua data test memakai prefix QA<7 digit>; hapus setelahnya dengan: php tests/api/cleanup.php .env --delete
"""
import json, os, sys, time, urllib.request, urllib.error, http.cookiejar

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"  # bukan localhost: di Windows IPv6 fallback ~2 detik/request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PHP = os.environ.get("PHP_BIN", "php")
OUT = os.path.join(ROOT, "writable", "api-test")
TS = str(int(time.time()))[-7:]
P = f"QA{TS}"
results = []
created = {"kelas": [], "siswa": [], "guru": [], "jadwal": [], "ekskul": [], "users": []}


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, method, path, body=None, raw=None, ctype="application/json", headers=None):
        data = None
        h = dict(headers or {})
        if raw is not None:
            data = raw.encode() if isinstance(raw, str) else raw
            h["Content-Type"] = ctype
        elif body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = ctype
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        t0 = time.time()
        try:
            resp = self.op.open(r, timeout=20)
            code, txt, hdrs = resp.status, resp.read().decode("utf-8", "replace"), resp.headers
        except urllib.error.HTTPError as e:
            code, txt, hdrs = e.code, e.read().decode("utf-8", "replace"), e.headers
        ms = int((time.time() - t0) * 1000)
        try:
            js = json.loads(txt)
        except Exception:
            js = None
        return code, js, txt, hdrs, ms


def check(cat, name, cond, code, js, txt, note=""):
    ok = bool(cond)
    msg = (js or {}).get("message") if isinstance(js, dict) else txt[:120]
    results.append({"cat": cat, "name": name, "ok": ok, "code": code, "msg": msg, "note": note})
    print(f"[{'PASS' if ok else 'FAIL'}] {cat:10} {name:70} -> {code} {('' if ok else (msg or ''))[:90]}")
    return ok


def expect(c, cat, name, method, path, status, body=None, raw=None, ctype="application/json", pred=None):
    code, js, txt, h, ms = c.req(method, path, body, raw, ctype)
    statuses = status if isinstance(status, (list, tuple)) else [status]
    cond = code in statuses and (pred is None or pred(js, h))
    check(cat, name, cond, code, js, txt, f"expect {status}")
    return code, js, h


anon, guru, siswa, guru2 = Client(), Client(), Client(), Client()
PW = "Rahasia123!"

# ---------------- SMOKE ----------------
expect(anon, "smoke", "GET / homepage up", "GET", "/", 200)
expect(anon, "smoke", "GET /api/data_kelas public", "GET", "/api/data_kelas", 200)
expect(anon, "smoke", "404 unknown route", "GET", "/api/tidak_ada", 404)

# ---------------- AUTH: unauthenticated access ----------------
for p in ["/api/me", "/api/absensi", "/api/absensi/riwayat", "/api/profile", "/api/dashboard", "/api/dashboard/ringkasan",
          "/api/data_siswa", "/api/data_guru", "/api/kelas", "/api/jadwal", "/api/ekstrakurikuler", "/api/ekstrakurikuler/foto"]:
    expect(anon, "auth-neg", f"GET {p} without login -> 401", "GET", p, 401)
for m, p in [("POST", "/api/kelas"), ("POST", "/api/data_siswa"), ("DELETE", "/api/kelas/1"), ("POST", "/api/absensi/tap")]:
    expect(anon, "auth-neg", f"{m} {p} without login -> 401", m, p, 401, body={})

# ---------------- REGISTER ----------------
reg_guru = {"nama": f"{P} Guru", "username": f"{P}_guru", "password": PW, "password_confirmation": PW, "sn": f"{P}SNG", "type": "guru"}
import subprocess, os
expect(anon, "security", "anon register guru with unknown SN -> 403 (no self-made guru)", "POST", "/api/register", 403, {**reg_guru, "username": f"{P}_rogue", "sn": f"{P}ROGUE"},
       pred=lambda j, h: "sn" in j.get("errors", {}))
here = os.path.dirname(os.path.abspath(__file__))
seed = subprocess.run([PHP, os.path.join(here, "seed_guru.php"), os.path.join(ROOT, ".env"), P], capture_output=True, text=True)
print(seed.stdout.strip() or seed.stderr.strip())
expect(anon, "register", "anon register guru claiming Data Guru SN -> 201", "POST", "/api/register", 201, reg_guru,
       pred=lambda j, h: "disambungkan" in j.get("message", ""))
created["users"].append(reg_guru["username"])
expect(anon, "register", "duplicate username -> 422", "POST", "/api/register", 422, {**reg_guru, "sn": f"{P}SNX"},
       pred=lambda j, h: "username" in j.get("errors", {}))
expect(anon, "register", "duplicate SN -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_x"},
       pred=lambda j, h: "sn" in j.get("errors", {}))
expect(anon, "register", "password 7 chars -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_a", "sn": f"{P}a", "password": "1234567", "password_confirmation": "1234567"})
expect(anon, "register", "password 73 bytes -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_b", "sn": f"{P}b", "password": "a" * 73, "password_confirmation": "a" * 73})
expect(anon, "register", "confirmation mismatch -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_c", "sn": f"{P}c", "password_confirmation": "Beda12345"})
expect(anon, "register", "type=admin -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_d", "sn": f"{P}d", "type": "admin"})
expect(anon, "register", "siswa without id_kelas -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_e", "sn": f"{P}e", "type": "siswa"})
expect(anon, "register", "siswa id_kelas=999999999 -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_f", "sn": f"{P}f", "type": "siswa", "id_kelas": 999999999})
expect(anon, "register", "nama 101 chars -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_g", "sn": f"{P}g", "nama": "x" * 101})
expect(anon, "register", "nama with newline -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_h", "sn": f"{P}h", "nama": "a\nb"})
expect(anon, "register", "SN 51 chars -> 422", "POST", "/api/register", 422, {**reg_guru, "username": f"{P}_i", "sn": "9" * 51})
expect(anon, "register", "empty body {} -> 422", "POST", "/api/register", 422, {})
expect(anon, "register", "malformed JSON -> 400", "POST", "/api/register", 400, raw="{bad json")
expect(anon, "register", "JSON array body -> 400", "POST", "/api/register", 400, raw="[1,2]")
expect(anon, "register", "username as number (type juggling) -> 422", "POST", "/api/register", 422, {**reg_guru, "username": 12345, "sn": f"{P}j"})

# ---------------- LOGIN ----------------
expect(guru, "login", "login guru valid -> 200", "POST", "/api/login", 200, {"username": reg_guru["username"], "password": PW, "type": "guru"},
       pred=lambda j, h: j["data"]["type"] == "guru")
expect(guru, "login", "GET /api/me after login -> 200", "GET", "/api/me", 200, pred=lambda j, h: j["data"]["username"] == reg_guru["username"])
expect(anon, "login", "login wrong type (guru as siswa) -> 403", "POST", "/api/login", 403, {"username": reg_guru["username"], "password": PW, "type": "siswa"})
expect(anon, "login", "login missing type -> 422", "POST", "/api/login", 422, {"username": reg_guru["username"], "password": PW})
expect(anon, "login", "login missing password -> 400", "POST", "/api/login", 400, {"username": reg_guru["username"], "type": "guru"})
expect(anon, "login", "login password as array -> 400", "POST", "/api/login", 400, {"username": reg_guru["username"], "password": [PW], "type": "guru"})
expect(anon, "login", "login malformed JSON -> 400", "POST", "/api/login", 400, raw="{")
expect(anon, "login", "login SQLi username -> 400 (not 500)", "POST", "/api/login", 400, {"username": "' OR '1'='1' -- ", "password": "x' OR '1'='1", "type": "guru"})
c1, j1, *_ = anon.req("POST", "/api/login", {"username": f"{P}_nouser", "password": "salah12345", "type": "guru"})
c2, j2, *_ = anon.req("POST", "/api/login", {"username": reg_guru["username"], "password": "salah12345", "type": "guru"})
check("security", "login does not leak whether username exists (same msg)", j1.get("message") == j2.get("message"), c1, j1, "",
      f"nouser='{j1.get('message')}' vs wrongpw='{j2.get('message')}'")
# brute force lockout on fake username (keyed IP+username, won't lock real accounts)
codes = [anon.req("POST", "/api/login", {"username": f"{P}_brute", "password": "salah12345", "type": "guru"})[0] for _ in range(6)]
check("security", "login brute-force lockout after 5 fails -> 429", codes[-1] == 429, codes[-1], None, str(codes))

# ---------------- SETUP: kelas, siswa, siswa account ----------------
code, js, _ = expect(guru, "kelas", "create kelas -> 201", "POST", "/api/kelas", 201, {"nama_kelas": f"{P} X-IPA", "status": "aktif", "tahun_ajaran": "2026-07-01"})
kelas_id = (js or {}).get("data", {}).get("id_kelas")
if kelas_id: created["kelas"].append(kelas_id)
expect(guru, "kelas", "duplicate nama_kelas -> 409", "POST", "/api/kelas", [409, 422], {"nama_kelas": f"{P} X-IPA"})
expect(guru, "kelas", "nama_kelas empty -> 422", "POST", "/api/kelas", 422, {"nama_kelas": "   "})
expect(guru, "kelas", "nama_kelas 101 chars -> 422", "POST", "/api/kelas", 422, {"nama_kelas": "k" * 101})
expect(guru, "kelas", "status invalid -> 422", "POST", "/api/kelas", 422, {"nama_kelas": f"{P} Y", "status": "hapus"})
expect(guru, "kelas", "tahun_ajaran 2026-02-30 -> 422", "POST", "/api/kelas", 422, {"nama_kelas": f"{P} Z", "tahun_ajaran": "2026-02-30"})
expect(guru, "kelas", "id_wali_kelas not a guru -> 422", "POST", "/api/kelas", 422, {"nama_kelas": f"{P} W", "id_wali_kelas": "00000000-0000-0000-0000-000000000000"})
expect(guru, "kelas", "GET /api/kelas list -> 200", "GET", "/api/kelas", 200)
expect(guru, "kelas", f"GET /api/kelas/{kelas_id} -> 200", "GET", f"/api/kelas/{kelas_id}", 200)
for bad in ["0", "-1", "abc", "99999999999", "1.5"]:
    expect(guru, "edge", f"GET /api/kelas/{bad} invalid id -> 4xx", "GET", f"/api/kelas/{bad}", [400, 404, 422])
expect(guru, "kelas", "GET /api/kelas/2147483647 not found -> 404", "GET", "/api/kelas/2147483647", 404)
expect(guru, "kelas", "PATCH kelas status nonaktif -> 200", "PATCH", f"/api/kelas/{kelas_id}", 200, {"status": "nonaktif"})
expect(guru, "kelas", "PATCH kelas back aktif -> 200", "PATCH", f"/api/kelas/{kelas_id}", 200, {"status": "aktif"})

SN_S = f"{P}SNS"
code, js, _ = expect(guru, "siswa", "create data_siswa (no account) -> 201", "POST", "/api/data_siswa", 201,
                     {"nama_siswa": f"{P} Siswa", "nis": f"{P}N1", "id_kelas": kelas_id, "sn": SN_S})
siswa_id = (js or {}).get("data", {}).get("id_siswa")
if siswa_id: created["siswa"].append(siswa_id)
expect(guru, "siswa", "duplicate NIS -> 422", "POST", "/api/data_siswa", 422, {"nama_siswa": "x", "nis": f"{P}N1", "id_kelas": kelas_id})
expect(guru, "siswa", "duplicate SN -> 422", "POST", "/api/data_siswa", 422, {"nama_siswa": "x", "nis": f"{P}N2", "id_kelas": kelas_id, "sn": SN_S})
expect(guru, "siswa", "NIS with space/special -> 422", "POST", "/api/data_siswa", 422, {"nama_siswa": "x", "nis": "12 34;--", "id_kelas": kelas_id})
expect(guru, "siswa", "id_kelas nonexistent -> 422", "POST", "/api/data_siswa", 422, {"nama_siswa": "x", "nis": f"{P}N3", "id_kelas": 2147483647})
expect(guru, "siswa", "sn as number -> 422", "POST", "/api/data_siswa", 422, {"nama_siswa": "x", "nis": f"{P}N4", "id_kelas": kelas_id, "sn": 123})
expect(guru, "siswa", "missing all fields -> 422", "POST", "/api/data_siswa", 422, {})
# register siswa claiming SN
reg_siswa = {"nama": "Nama Lain", "username": f"{P}_siswa", "password": PW, "password_confirmation": PW, "sn": SN_S, "type": "siswa", "id_kelas": kelas_id}
expect(anon, "register", "register siswa claiming data_siswa SN -> 201 (name follows data)", "POST", "/api/register", 201, reg_siswa,
       pred=lambda j, h: "disambungkan" in j.get("message", ""))
created["users"].append(reg_siswa["username"])
expect(anon, "register", "register guru with SN owned by siswa -> 422", "POST", "/api/register", 422,
       {**reg_guru, "username": f"{P}_k", "sn": SN_S})
expect(siswa, "login", "login siswa -> 200 & nama follows data_siswa", "POST", "/api/login", 200, {"username": reg_siswa["username"], "password": PW, "type": "siswa"},
       pred=lambda j, h: j["data"]["nama"] == f"{P} Siswa")

# ---------------- SMOKE (authenticated GETs) ----------------
GETS = ["/api/me", "/api/absensi", "/api/absensi/riwayat", "/api/profile", "/api/dashboard", "/api/dashboard/ringkasan",
        "/api/data_siswa", "/api/data_siswa?page=1", "/api/data_guru", "/api/data_guru?page=1", "/api/kelas", "/api/jadwal",
        "/api/ekstrakurikuler", "/api/ekstrakurikuler/foto"]
for who, c in [("guru", guru), ("siswa", siswa)]:
    for p in GETS:
        code, js, txt, h, ms = c.req("GET", p)
        check("smoke", f"[{who}] GET {p} -> 200 ({ms}ms)", code == 200 and ms < 3000, code, js, txt)

# ---------------- RBAC (siswa read-only) ----------------
for m, p, b in [("POST", "/api/kelas", {"nama_kelas": f"{P} hack"}), ("PATCH", f"/api/kelas/{kelas_id}", {"status": "nonaktif"}),
                ("DELETE", f"/api/kelas/{kelas_id}", None), ("POST", "/api/data_siswa", {"nama_siswa": "x"}),
                ("DELETE", f"/api/data_siswa/{siswa_id}", None), ("POST", "/api/jadwal", {}), ("POST", "/api/ekstrakurikuler", {}),
                ("POST", "/api/absensi/tap", {"sn": SN_S}), ("POST", "/api/register", reg_guru), ("POST", "/api/data_guru", {})]:
    expect(siswa, "rbac", f"[siswa] {m} {p} -> 403", m, p, 403, b)
code, js, *_ = siswa.req("GET", "/api/data_siswa?page=1")
rows = (js or {}).get("data", []) if isinstance(js, dict) else []
leak = [r for r in rows if isinstance(r, dict) and r.get("sn")]
check("security", "[siswa] /api/data_siswa does not expose other students' SN", not leak, code, js, "", f"{len(leak)} rows with sn")
code, js, *_ = siswa.req("GET", "/api/data_guru?page=1")
rows = (js or {}).get("data", []) if isinstance(js, dict) else []
leak = [r for r in rows if isinstance(r, dict) and r.get("sn")]
check("security", "[siswa] /api/data_guru does not expose teachers' SN", not leak, code, js, "", f"{len(leak)} rows with sn")
code, js, *_ = guru.req("GET", "/api/data_siswa?page=1")
check("security", "[guru] responses never include password hash", "password" not in json.dumps(js or {}).lower() or '"password"' not in json.dumps(js), code, js, "")
code, js, *_ = siswa.req("GET", "/api/absensi")
check("rbac", "[siswa] /api/absensi scoped to own records", all(str(r.get("id_user")) == str(siswa.req("GET", "/api/me")[1]["data"]["id_user"]) for r in (js.get("data") if isinstance(js.get("data"), list) else [])), code, js, "")

# ---------------- PAGINATION / SEARCH edge ----------------
for p in ["/api/data_siswa?page=0", "/api/data_siswa?page=-1", "/api/data_siswa?page=abc", "/api/data_siswa?page=99999",
          "/api/kelas?page=1e3", "/api/jadwal?hari=funday", "/api/ekstrakurikuler/foto?per_page=100000", "/api/data_siswa?id_siswa=abc",
          "/api/data_guru?id_guru=%27%20OR%201%3D1"]:
    code, js, txt, *_ = guru.req("GET", p)
    check("edge", f"GET {p} -> 2xx/4xx (no 500)", code < 500, code, js, txt)
for s in ["' OR 1=1 -- ", "%", "_", "\\", "<script>alert(1)</script>", "😀", "a" * 2000]:
    q = urllib.request.quote(s)
    for ep in ["/api/data_siswa?page=1&search=", "/api/kelas?search=", "/api/jadwal?search=", "/api/absensi/riwayat?search=", "/api/data_guru?page=1&search="]:
        code, js, txt, *_ = guru.req("GET", ep + q)
        check("edge", f"search {s[:20]!r} on {ep.split('?')[0]} -> no 500", code < 500, code, js, txt)
code, js, *_ = guru.req("GET", "/api/data_siswa?page=1&search=" + urllib.request.quote("' OR 1=1 -- "))
check("security", "SQLi search returns 0 rows (not all)", isinstance(js, dict) and len(js.get("data", [])) == 0, code, js, "")
code, js, *_ = guru.req("GET", "/api/data_siswa?page=1&search=%25")
check("edge", "search '%' treated literally (wildcard escaped)", isinstance(js, dict) and len(js.get("data", [])) == 0, code, js, "", f"rows={len((js or {}).get('data', []))}")

# ---------------- JADWAL ----------------
me_guru = guru.req("GET", "/api/me")[1]["data"]["id_user"]
jad = {"mata_pelajaran": f"{P} Matematika", "id_kelas": kelas_id, "id_guru": me_guru, "hari": "senin", "jam_mulai": "07:00", "jam_selesai": "08:30", "ruangan": f"{P}R1"}
code, js, _ = expect(guru, "jadwal", "create jadwal -> 201", "POST", "/api/jadwal", 201, jad)
jid = (js or {}).get("data", {}).get("id_jadwal")
if jid: created["jadwal"].append(jid)
expect(guru, "jadwal", "overlap same kelas -> 409", "POST", "/api/jadwal", 409, {**jad, "jam_mulai": "08:00", "jam_selesai": "09:00", "ruangan": f"{P}R2"})
expect(guru, "jadwal", "adjacent slot (08:30-09:00) no conflict -> 201", "POST", "/api/jadwal", 201, {**jad, "jam_mulai": "08:30", "jam_selesai": "09:00"},
       pred=lambda j, h: created["jadwal"].append(j["data"]["id_jadwal"]) or True)
expect(guru, "jadwal", "jam_selesai == jam_mulai -> 422", "POST", "/api/jadwal", 422, {**jad, "hari": "selasa", "jam_mulai": "10:00", "jam_selesai": "10:00"})
expect(guru, "jadwal", "jam 24:00 -> 422", "POST", "/api/jadwal", 422, {**jad, "hari": "selasa", "jam_mulai": "23:00", "jam_selesai": "24:00"})
expect(guru, "jadwal", "hari 'Funday' -> 422", "POST", "/api/jadwal", 422, {**jad, "hari": "funday"})
expect(guru, "jadwal", "hari uppercase 'SELASA' accepted -> 201", "POST", "/api/jadwal", 201, {**jad, "hari": "SELASA"},
       pred=lambda j, h: created["jadwal"].append(j["data"]["id_jadwal"]) or True)
expect(guru, "jadwal", "id_guru invalid -> 422", "POST", "/api/jadwal", 422, {**jad, "hari": "rabu", "id_guru": "nope"})
expect(guru, "jadwal", "mapel 101 chars -> 422", "POST", "/api/jadwal", 422, {**jad, "hari": "rabu", "mata_pelajaran": "m" * 101})
expect(guru, "jadwal", f"PUT jadwal {jid} change time -> 200", "PUT", f"/api/jadwal/{jid}", 200, {**jad, "jam_mulai": "06:30", "jam_selesai": "07:15"})
expect(guru, "jadwal", "GET jadwal ?hari=senin -> 200", "GET", "/api/jadwal?hari=senin", 200)
expect(guru, "jadwal", "DELETE jadwal 2147483647 -> 404", "DELETE", "/api/jadwal/2147483647", 404)

# ---------------- EKSKUL ----------------
ek = {"nama_ekstrakurikuler": f"{P} Pramuka", "id_pembina": me_guru, "hari": "jumat", "jam_mulai": "15:00", "jam_selesai": "17:00", "lokasi": "Lapangan", "status": "ACTIVE"}
code, js, _ = expect(guru, "ekskul", "create ekskul -> 201", "POST", "/api/ekstrakurikuler", 201, ek)
eid = (js or {}).get("data", {}).get("id_ekstrakurikuler") or (js or {}).get("data", {}).get("id")
if eid: created["ekskul"].append(eid)
expect(guru, "ekskul", "duplicate name -> 409/422", "POST", "/api/ekstrakurikuler", [409, 422], ek)
expect(guru, "ekskul", "deskripsi 1001 chars -> 422", "POST", "/api/ekstrakurikuler", 422, {**ek, "nama_ekstrakurikuler": f"{P} B", "deskripsi": "d" * 1001})
expect(guru, "ekskul", "status 'deleted' -> 422", "POST", "/api/ekstrakurikuler", 422, {**ek, "nama_ekstrakurikuler": f"{P} C", "status": "deleted"})
expect(guru, "ekskul", "jam_selesai < jam_mulai -> 422", "POST", "/api/ekstrakurikuler", 422, {**ek, "nama_ekstrakurikuler": f"{P} D", "jam_mulai": "17:00", "jam_selesai": "15:00"})
expect(guru, "ekskul", "XSS in name stored as text (201)", "POST", "/api/ekstrakurikuler", 201, {**ek, "nama_ekstrakurikuler": f"{P} <img src=x onerror=alert(1)>"},
       pred=lambda j, h: created["ekskul"].append(j["data"].get("id_ekstrakurikuler")) or True)
if eid:
    expect(guru, "ekskul", f"GET ekskul {eid} -> 200", "GET", f"/api/ekstrakurikuler/{eid}", 200)
    expect(siswa, "ekskul", f"[siswa] GET ekskul {eid} -> 200", "GET", f"/api/ekstrakurikuler/{eid}", 200)
    expect(guru, "ekskul", "PUT ekskul -> 200", "PUT", f"/api/ekstrakurikuler/{eid}", 200, {**ek, "lokasi": "Aula"})

# ---------------- ABSENSI (tap flow) ----------------
expect(guru, "absensi", "tap unknown SN -> 404", "POST", "/api/absensi/tap", 404, {"sn": f"{P}UNKNOWN"})
expect(guru, "absensi", "tap empty SN -> 422", "POST", "/api/absensi/tap", 422, {"sn": ""})
expect(guru, "absensi", "tap SN 51 chars -> 422", "POST", "/api/absensi/tap", 422, {"sn": "1" * 51})
expect(guru, "absensi", "tap SN as int -> 422", "POST", "/api/absensi/tap", 422, {"sn": 12345})
expect(guru, "absensi", "tap SN with control char -> 422", "POST", "/api/absensi/tap", 422, {"sn": "ab\tcd"})
expect(guru, "absensi", "jenis_absensi invalid -> 422", "POST", "/api/absensi/tap", 422, {"sn": SN_S, "jenis_absensi": "istirahat"})
expect(guru, "absensi", "pulang before masuk -> 409", "POST", "/api/absensi/tap", 409, {"sn": SN_S, "jenis_absensi": "pulang"})
code, js, _ = expect(guru, "absensi", "tap masuk -> 200/201", "POST", "/api/absensi/tap", [200, 201], {"sn": SN_S, "jenis_absensi": "masuk"})
expect(guru, "absensi", "tap masuk again -> 409", "POST", "/api/absensi/tap", 409, {"sn": SN_S, "jenis_absensi": "MASUK"})
expect(guru, "absensi", "tap w/o mode within 10s -> 409 debounce", "POST", "/api/absensi/tap", 409, {"sn": SN_S})
expect(guru, "absensi", "POST /api/absensi with sn (alias) -> 409 dup", "POST", "/api/absensi", 409, {"sn": SN_S, "jenis_absensi": "masuk"})
expect(guru, "absensi", "tap pulang -> 200", "POST", "/api/absensi/tap", [200, 201], {"sn": f"  {SN_S}  ", "jenis_absensi": "pulang"})
expect(guru, "absensi", "tap pulang again -> 409", "POST", "/api/absensi/tap", 409, {"sn": SN_S, "jenis_absensi": "pulang"})
expect(guru, "absensi", "tap after complete -> 409", "POST", "/api/absensi/tap", 409, {"sn": SN_S})
code, js, *_ = siswa.req("GET", "/api/absensi")
check("absensi", "[siswa] sees own attendance today", code == 200 and isinstance(js, dict) and len(js.get("data") or []) >= 1, code, js, "")
expect(guru, "absensi", "GET /api/absensi/abc -> 4xx", "GET", "/api/absensi/abc", [400, 404, 422])
expect(guru, "absensi", "GET /api/absensi?tanggal=2026-13-01 -> 4xx", "GET", "/api/absensi?tanggal=2026-13-01", [400, 422])

# ---------------- RIWAYAT ----------------
expect(guru, "riwayat", "riwayat default today -> 200", "GET", "/api/absensi/riwayat", 200)
expect(guru, "riwayat", "riwayat search QA student -> 200 & found", "GET", f"/api/absensi/riwayat?search={P}", 200,
       pred=lambda j, h: len(j.get("data") or []) >= 1)
expect(guru, "riwayat", "riwayat tanggal invalid -> 422", "GET", "/api/absensi/riwayat?tanggal=2026-02-30", 422)
expect(guru, "riwayat", "riwayat sampai < dari -> 422", "GET", "/api/absensi/riwayat?dari=2026-12-04&sampai=2026-12-01", 422)
expect(guru, "riwayat", "riwayat range 93 days -> 422", "GET", "/api/absensi/riwayat?dari=2026-01-01&sampai=2026-04-03", 422)
expect(guru, "riwayat", "riwayat range 92 days -> 200", "GET", "/api/absensi/riwayat?dari=2026-01-01&sampai=2026-04-02", 200)
expect(guru, "riwayat", "riwayat id_kelas=abc -> 422", "GET", "/api/absensi/riwayat?id_kelas=abc", 422)
expect(guru, "riwayat", "riwayat only dari -> 200", "GET", "/api/absensi/riwayat?dari=2026-12-01", 200)

# ---------------- SISWA update / nonaktif ----------------
expect(guru, "siswa", "PATCH siswa status INACTIVE -> 200", "PATCH", f"/api/data_siswa/{siswa_id}", 200, {"status": "INACTIVE"})
expect(guru, "absensi", "tap by INACTIVE student -> 4xx", "POST", "/api/absensi/tap", [403, 409, 422], {"sn": SN_S, "jenis_absensi": "masuk"})
expect(guru, "siswa", "PATCH siswa status 'banned' -> 422", "PATCH", f"/api/data_siswa/{siswa_id}", 422, {"status": "banned"})
expect(guru, "siswa", "PATCH siswa remove SN while has account -> 422", "PATCH", f"/api/data_siswa/{siswa_id}", 422, {"sn": ""})
expect(guru, "siswa", "PATCH siswa id=abc -> 422", "PATCH", "/api/data_siswa/abc", 422, {"status": "ACTIVE"})
expect(guru, "siswa", "PATCH siswa nonexistent -> 404", "PATCH", "/api/data_siswa/2147483647", 404, {"status": "ACTIVE"})
expect(guru, "siswa", "PATCH siswa nama -> 200", "PATCH", f"/api/data_siswa/{siswa_id}", 200, {"nama_siswa": f"{P} Siswa Edit", "status": "ACTIVE"})
expect(siswa, "auth", "[siswa] session still valid after rename; /me reflects new name", "GET", "/api/me", 200,
       pred=lambda j, h: j["data"]["nama"] == f"{P} Siswa Edit")
expect(guru, "siswa", "DELETE siswa with attendance -> 409", "DELETE", f"/api/data_siswa/{siswa_id}", 409)
expect(guru, "kelas", "DELETE kelas with students -> 409", "DELETE", f"/api/kelas/{kelas_id}", 409)

# ---------------- DATA GURU ----------------
code, js, _ = expect(guru, "guru", "create data_guru (no account) -> 201", "POST", "/api/data_guru", 201, {"nama": f"{P} Guru Dua", "nip": f"{P}NIP1", "mata_pelajaran": "Fisika", "sn": f"{P}SNG2"})
g2 = (js or {}).get("data", {}).get("id_guru") or (js or {}).get("data", {}).get("id_user")
if g2: created["guru"].append(g2)
expect(guru, "register", "logged-in guru registers new guru directly -> 201", "POST", "/api/register", 201,
       {**reg_guru, "username": f"{P}_guru3", "sn": f"{P}SNG3", "nama": f"{P} Guru Tiga"})
expect(guru, "auth", "guru session unchanged after registering another", "GET", "/api/me", 200, pred=lambda j, h: j["data"]["username"] == reg_guru["username"])
expect(guru, "guru", "create data_guru empty -> 422", "POST", "/api/data_guru", 422, {})
expect(guru, "guru", "DELETE own guru record -> 409", "DELETE", f"/api/data_guru/{me_guru}", 409)
expect(guru, "guru", "DELETE data_guru invalid id -> 422", "DELETE", "/api/data_guru/%20", [404, 422])

# ---------------- PROFILE ----------------
expect(siswa, "profile", "[siswa] GET profile -> 200", "GET", "/api/profile", 200)
expect(siswa, "profile", "[siswa] PUT profile valid -> 200", "PUT", "/api/profile", 200, {"no_telp": "0812-3456-7890", "tanggal_lahir": "2010-05-05", "tempat_lahir": "Bandung"})
expect(siswa, "profile", "tanggal_lahir future -> 422", "PUT", "/api/profile", 422, {"tanggal_lahir": "2099-01-01"})
expect(siswa, "profile", "tanggal_lahir 1899 -> 422", "PUT", "/api/profile", 422, {"tanggal_lahir": "1899-12-31"})
expect(siswa, "profile", "no_telp letters -> 422", "PUT", "/api/profile", 422, {"no_telp": "08abc"})
expect(siswa, "profile", "no_telp 7 digits -> 422", "PUT", "/api/profile", 422, {"no_telp": "0812345"})
expect(siswa, "profile", "nama empty -> 422", "PUT", "/api/profile", 422, {"nama": ""})
expect(siswa, "profile", "alamat 256 chars -> 422", "PUT", "/api/profile", 422, {"alamat": "a" * 256})
code, js, *_ = siswa.req("PATCH", "/api/profile", {"type": "guru", "id_user": "x", "sn": "HACKED", "id_kelas": 1, "status": "ACTIVE"})
me = siswa.req("GET", "/api/me")[1]["data"]
check("security", "[siswa] mass-assignment type/sn via profile ignored", me["type"] == "siswa", code, js, "")
prof = siswa.req("GET", "/api/profile")[1]
check("security", "[siswa] profile SN unchanged after mass-assignment attempt", SN_S in json.dumps(prof), code, prof, "")

# ---------------- PASSWORD ----------------
expect(anon, "password", "forgot wrong SN -> 401", "PATCH", "/api/forgot_password", 401, {"username": reg_siswa["username"], "sn": "WRONG", "new_password": "Baru12345!"})
expect(anon, "password", "forgot new pw too short -> 400", "PATCH", "/api/forgot_password", 400, {"username": reg_siswa["username"], "sn": SN_S, "new_password": "123"})
expect(anon, "password", "forgot missing fields -> 400", "PATCH", "/api/forgot_password", 400, {"username": reg_siswa["username"]})
expect(anon, "password", "change wrong old pw -> 401", "PATCH", "/api/change_password", 401, {"username": reg_siswa["username"], "password": "salah12345", "new_password": "Baru12345!"})
expect(anon, "password", "change nonexistent user -> 401 same msg as wrong pw", "PATCH", "/api/change_password", 401, {"username": f"{P}_ghost", "password": "salah12345", "new_password": "Baru12345!"})
expect(siswa, "password", "change pw valid -> 200", "PATCH", "/api/change_password", 200, {"username": reg_siswa["username"], "password": PW, "new_password": "Baru12345!"})
expect(siswa, "password", "own session still valid after change -> 200", "GET", "/api/me", 200)
siswa_b = Client()
expect(siswa_b, "password", "login with OLD pw -> 400", "POST", "/api/login", 400, {"username": reg_siswa["username"], "password": PW, "type": "siswa"})
expect(siswa_b, "password", "login with NEW pw -> 200", "POST", "/api/login", 200, {"username": reg_siswa["username"], "password": "Baru12345!", "type": "siswa"})
expect(anon, "password", "forgot pw with correct username+SN -> 200", "PATCH", "/api/forgot_password", 200, {"username": reg_siswa["username"], "sn": SN_S, "new_password": "Reset12345!"})
expect(siswa_b, "security", "other session invalidated after password reset -> 401", "GET", "/api/me", 401)
expect(siswa, "security", "original session invalidated after reset -> 401", "GET", "/api/me", 401)

# ---------------- CORS / headers / methods ----------------
code, js, txt, h, ms = anon.req("OPTIONS", "/api/login", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
check("security", "CORS: evil origin not reflected", h.get("Access-Control-Allow-Origin") not in ("http://evil.example", "*"), code, js, txt,
      f"ACAO={h.get('Access-Control-Allow-Origin')}")
code, js, txt, h, ms = guru.req("GET", "/api/me")
check("security", "Cache-Control: no-store on authenticated response", "no-store" in (h.get("Cache-Control") or ""), code, js, txt)
expect(guru, "edge", "PUT /api/login (wrong method) -> 404/405", "PUT", "/api/login", [404, 405], {})
expect(guru, "edge", "form-urlencoded body to /api/kelas -> 201/422 (no 500)", "POST", "/api/kelas", [201, 422], raw=f"nama_kelas={P}%20Form", ctype="application/x-www-form-urlencoded")

# ---------------- LOGOUT ----------------
expect(guru2, "login", "guru second session login", "POST", "/api/login", 200, {"username": reg_guru["username"], "password": PW, "type": "guru"})
expect(guru2, "logout", "logout -> 200", "GET", "/api/logout", 200)
expect(guru2, "logout", "after logout /api/me -> 401", "GET", "/api/me", 401)
expect(guru, "logout", "other guru session unaffected -> 200", "GET", "/api/me", 200)

# ---------------- CLEANUP (via API where possible) ----------------
for j in created["jadwal"]:
    guru.req("DELETE", f"/api/jadwal/{j}")
for e in created["ekskul"]:
    if e: guru.req("DELETE", f"/api/ekstrakurikuler/{e}")
for g in created["guru"]:
    guru.req("DELETE", f"/api/data_guru/{g}")
code, js, *_ = guru.req("GET", f"/api/kelas?search={P}")
for k in (js or {}).get("data", []):
    if str(k.get("nama_kelas", "")).startswith(P) and k["id_kelas"] not in created["kelas"]:
        created["kelas"].append(k["id_kelas"])

os.makedirs(OUT, exist_ok=True)
json.dump({"prefix": P, "created": created, "me_guru": me_guru}, open(os.path.join(OUT, "qa_ids.json"), "w"))
json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
fail = [r for r in results if not r["ok"]]
print(f"\nTOTAL {len(results)}  PASS {len(results) - len(fail)}  FAIL {len(fail)}  prefix={P}")
print("Bersihkan data test: php tests/api/cleanup.php .env --delete")
sys.exit(1 if fail else 0)
