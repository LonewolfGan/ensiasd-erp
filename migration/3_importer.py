"""Importe les données nettoyées dans Odoo (XML-RPC). Relançable sans créer de doublons."""
import csv
import getpass
import xmlrpc.client
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).parent / "propre"
URL, DB = "http://localhost:8069", "ensiasd"
login = input("Email admin Odoo : ").strip()
password = getpass.getpass("Mot de passe admin Odoo : ")
uid = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common").authenticate(DB, login, password, {})
if not uid:
    raise SystemExit("Connexion refusée : vérifiez l'email et le mot de passe.")
api = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")


def call(model, method, *args, **kw):
    return api.execute_kw(DB, uid, password, model, method, list(args), kw)


def upsert(model, domain, vals, create_only=None):
    ids = call(model, "search", domain, limit=1)
    if ids:
        call(model, "write", ids, vals)
        return ids[0]
    return call(model, "create", [{**vals, **(create_only or {})}])[0]


def read(name):
    with open(BASE / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


FILIERES = {"IDIA": "Ingénierie des Données et Intelligence Artificielle", "CYB": "Cybersécurité"}
fil = {c: upsert("ensiasd.filiere", [("code", "=", c)], {"code": c, "name": n}) for c, n in FILIERES.items()}

teachers, teaches = {}, {}
for t in read("2_professeurs"):
    teachers[t["matricule"]] = upsert("hr.employee", [("name", "=", t["name"])], {
        "name": t["name"], "work_email": t["email"] or False, "work_phone": t["phone"]})
    for code in t["modules"].split():
        teaches[code] = teachers[t["matricule"]]

modules = {m["code"]: upsert("ensiasd.module", [("code", "=", m["code"])], {
    "code": m["code"], "name": m["name"], "filiere_id": fil[m["filiere"]], "semester": m["semester"],
    "hours": int(m["hours"]), "teacher_id": teaches.get(m["code"], False)}) for m in read("3_modules_filieres")}

students = {s["cne"]: upsert("res.partner", [("cne", "=", s["cne"])], {
    "name": s["name"], "cne": s["cne"], "is_student": True, "birthdate": s["birthdate"],
    "email": s["email"] or False, "phone": s["phone"], "filiere_id": fil[s["filiere"]]})
    for s in read("1_etudiants")}

for s in read("4_horaires"):
    upsert("ensiasd.schedule", [("module_id", "=", modules[s["module"]]), ("day", "=", s["day"]),
                                ("start_hour", "=", float(s["start"]))], {
        "module_id": modules[s["module"]], "teacher_id": teachers[s["teacher"]], "day": s["day"],
        "start_hour": float(s["start"]), "end_hour": float(s["end"]), "room": s["room"]})

exams = {}
for kind, filename, label in [("controle", "5_controles", "Contrôle"), ("examen", "6_examens", "Examen")]:
    for e in read(filename):
        local = datetime.fromisoformat(e["date"]) + timedelta(hours=float(e["hour"]))
        utc = local.replace(tzinfo=ZoneInfo("Africa/Casablanca")).astimezone(timezone.utc)
        exams[e["module"], kind] = upsert(
            "ensiasd.exam", [("module_id", "=", modules[e["module"]]), ("type", "=", kind)], {
                "name": f"{label} {e['module']}", "type": kind, "module_id": modules[e["module"]],
                "date": utc.strftime("%Y-%m-%d %H:%M:%S"), "room": e["room"],
                "supervisor_ids": [(6, 0, [teachers[m] for m in e["supervisors"].split()])]})

for g in read("7_notes"):
    student, module = students[g["cne"]], modules[g["module"]]
    for kind, column in [("controle", "cc"), ("examen", "exam")]:
        exam = exams[g["module"], kind]
        upsert("ensiasd.grade", [("student_id", "=", student), ("exam_id", "=", exam)],
               {"student_id": student, "exam_id": exam, "score": float(g[column])})
    result = upsert("ensiasd.result", [("student_id", "=", student), ("module_id", "=", module)],
                    {"student_id": student, "module_id": module})
    call("ensiasd.result", "action_recompute", [result])


def group(name):
    return call("ir.model.data", "search_read", [("module", "=", "ensiasd_school"), ("name", "=", name)],
                fields=["res_id"])[0]["res_id"]


call("res.users", "write", [uid], {"tz": "Africa/Casablanca"})
prof_user = upsert("res.users", [("login", "=", "prof")],
                   {"group_ids": [(4, group("group_teacher"))]},
                   {"name": "Karim Alaoui", "login": "prof", "password": "prof2026",
                    "lang": "fr_FR", "tz": "Africa/Casablanca"})
call("hr.employee", "write", [teachers["P01"]], {"user_id": prof_user})
first = read("1_etudiants")[0]
upsert("res.users", [("login", "=", "etudiant")], {"group_ids": [(4, group("group_student"))]},
       {"login": "etudiant", "password": "etudiant2026", "partner_id": students[first["cne"]],
        "name": first["name"], "lang": "fr_FR", "tz": "Africa/Casablanca"})

for model, label in [("ensiasd.filiere", "filières"), ("ensiasd.module", "modules"), ("hr.employee", "employés"),
                     ("ensiasd.schedule", "séances"), ("ensiasd.exam", "épreuves"), ("ensiasd.grade", "notes"),
                     ("ensiasd.result", "notes finales")]:
    print(f"{label:15}{call(model, 'search_count', []):>5}")
print(f"{'étudiants':15}{call('res.partner', 'search_count', [('is_student', '=', True)]):>5}")
print("Comptes de démonstration : prof / prof2026  et  etudiant / etudiant2026")
