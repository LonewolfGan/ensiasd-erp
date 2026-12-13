"""Nettoie les 7 fichiers Excel, applique les mappings, contrôle la qualité.

  python3 2_nettoyer.py                  premier passage : lignes rejetées
  python3 2_nettoyer.py --corrections    applique corrections.csv (valeurs validées par la scolarité)
"""
import csv
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook

BASE = Path(__file__).parent
CLEAN = BASE / "propre"
CLEAN.mkdir(exist_ok=True)
rejects, warnings, stats = [], [], []
corrections = {}
if "--corrections" in sys.argv:
    with open(BASE / "corrections.csv", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            corrections.setdefault((c["fichier"], int(c["ligne"])), {})[c["colonne"]] = c["valeur"]


def text(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def key(v):
    return unicodedata.normalize("NFKD", text(v)).encode("ascii", "ignore").decode().lower()


FILIERES = {"IDIA": "Ingénierie des Données et Intelligence Artificielle", "CYB": "Cybersécurité"}
FIL_MAP = {key(x): code for code, name in FILIERES.items() for x in (code, name)}
DAYS = {d: str(i) for i, d in enumerate(["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"], 1)}


def need(value, label):
    if not text(value):
        raise ValueError(f"valeur manquante : {label}")
    return text(value)


def filiere(v):
    if key(v) not in FIL_MAP:
        raise ValueError(f"filière inconnue : {v}")
    return FIL_MAP[key(v)]


def day_date(v):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(need(v, "date"), fmt).strftime("%Y-%m-%d")
        except ValueError:
            if not text(v):
                raise
    raise ValueError(f"date illisible : {v}")


def hour(v):
    m = re.fullmatch(r"(\d{1,2})[h:](\d{2})", need(v, "heure"))
    if not m:
        raise ValueError(f"heure illisible : {v}")
    return int(m[1]) + int(m[2]) / 60


def score(v, label):
    try:
        n = float(need(v, label).replace(",", "."))
    except ValueError:
        raise ValueError(f"{label} manquante ou non numérique : « {text(v)} »")
    if not 0 <= n <= 20:
        raise ValueError(f"{label} hors barème : {n}")
    return n


def phone(v):
    digits = re.sub(r"\D", "", text(v))
    return "0" + digits[3:] if digits.startswith("212") else digits


def process(filename, mapper, unique):
    ws = load_workbook(BASE / "source" / filename).active
    header = [text(c.value) for c in ws[1]]
    seen, out, read, dup, rej = set(), [], 0, 0, 0
    for n, cells in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        read += 1
        row = dict(zip(header, cells))
        row.update(corrections.get((filename, n), {}))
        try:
            item = mapper(row, filename, n)
            k = tuple(key(item[c]) for c in unique)
            if k in seen:
                dup += 1
                warnings.append((filename, n, "doublon supprimé"))
                continue
            seen.add(k)
            out.append(item)
        except ValueError as error:
            rej += 1
            rejects.append((filename, n, str(error), " | ".join(text(c) for c in cells)))
    stats.append((filename, read, len(out), dup, rej))
    with open(CLEAN / filename.replace(".xlsx", ".csv"), "w", newline="", encoding="utf-8") as f:
        if out:
            w = csv.DictWriter(f, fieldnames=out[0].keys())
            w.writeheader()
            w.writerows(out)
    return out


def student(r, f, n):
    if not text(r["Email"]):
        warnings.append((f, n, "email manquant (accepté)"))
    return {"cne": need(r["CNE"], "CNE").upper(),
            "name": f"{text(r['Prénom']).title()} {text(r['Nom']).title()}",
            "birthdate": day_date(r["Date de naissance"]), "email": text(r["Email"]).lower(),
            "phone": phone(r["Téléphone"]), "filiere": filiere(r["Filière"])}


def teacher(r, f, n):
    if not text(r["Email"]):
        warnings.append((f, n, "email manquant (accepté)"))
    return {"matricule": need(r["Matricule"], "matricule").upper(),
            "name": f"{text(r['Prénom']).title()} {text(r['Nom']).title()}",
            "email": text(r["Email"]).lower(), "phone": phone(r["Téléphone"]),
            "modules": " ".join(re.findall(r"[A-Z]{2}\d{3}", text(r["Modules enseignés"]).upper()))}


def module(r, f, n):
    return {"code": need(r["Code"], "code").upper(), "name": text(r["Module"]), "filiere": filiere(r["Filière"]),
            "semester": text(r["Semestre"]).upper(), "hours": int(re.sub(r"\D", "", text(r["Volume horaire"])) or 0)}


students = process("1_etudiants.xlsx", student, ["cne"])
teachers = process("2_professeurs.xlsx", teacher, ["matricule"])
modules = process("3_modules_filieres.xlsx", module, ["code"])
CNES = {s["cne"] for s in students}
CODES = {m["code"] for m in modules}
MATS = {t["matricule"] for t in teachers}


def code_of(v):
    code = need(v, "code module").upper()
    if code not in CODES:
        raise ValueError(f"module inconnu : {code}")
    return code


busy = []


def slot(r, f, n):
    item = {"teacher": need(r["Matricule"], "matricule").upper(), "module": code_of(r["Code module"]),
            "day": DAYS.get(key(r["Jour"])), "start": hour(r["Début"]), "end": hour(r["Fin"]),
            "room": need(r["Salle"], "salle")}
    if not item["day"] or item["teacher"] not in MATS:
        raise ValueError("jour ou professeur inconnu")
    fil = item["module"][:2]
    for o in busy:
        if o["day"] == item["day"] and o["start"] < item["end"] and o["end"] > item["start"]:
            if o["room"] == item["room"] or o["teacher"] == item["teacher"] or o["module"][:2] == fil:
                raise ValueError(f"conflit d'horaire avec {o['module']}")
    busy.append(item)
    return item


def exam(r, f, n):
    room = text(r["Salle"])
    if not room:
        warnings.append((f, n, "salle manquante : « À préciser »"))
    sups = [s for s in re.findall(r"P\d{2}", text(r["Surveillants"]).upper()) if s in MATS]
    return {"module": code_of(r["Code module"]), "date": day_date(r["Date"]), "hour": hour(r["Heure"]),
            "room": room or "À préciser", "supervisors": " ".join(sups)}


def grade(r, f, n):
    cne = need(r["CNE"], "CNE").upper()
    if cne not in CNES:
        raise ValueError(f"étudiant inconnu : {cne}")
    cc, ex = score(r["Note contrôle"], "note de contrôle"), score(r["Note examen"], "note d'examen")
    final = round(0.4 * cc + 0.6 * ex, 2)
    try:
        if abs(score(r["Note finale"], "note finale") - final) > 0.02:
            warnings.append((f, n, f"note finale incohérente ({r['Note finale']}) recalculée : {final}"))
    except ValueError as error:
        warnings.append((f, n, f"{error} : recalculée"))
    return {"cne": cne, "module": code_of(r["Code module"]), "cc": cc, "exam": ex, "final": final}


process("4_horaires.xlsx", slot, ["module", "day", "start"])
process("5_controles.xlsx", exam, ["module"])
process("6_examens.xlsx", exam, ["module"])
process("7_notes.xlsx", grade, ["cne", "module"])

report = Workbook()
for title, head, data in [("Synthèse", ["Fichier", "Lues", "Acceptées", "Doublons", "Rejetées"], stats),
                          ("Rejets", ["Fichier", "Ligne", "Motif", "Contenu"], rejects),
                          ("Avertissements", ["Fichier", "Ligne", "Message"], warnings)]:
    ws = report.create_sheet(title)
    ws.append(head)
    for line in data:
        ws.append(list(line))
    for col, width in zip("ABCDE", [28, 10, 55, 60, 12]):
        ws.column_dimensions[col].width = width
del report["Sheet"]
name = "rapport_qualite_apres.xlsx" if corrections else "rapport_qualite_avant.xlsx"
report.save(BASE / name)
print(f"{'Fichier':28}{'Lues':>6}{'OK':>6}{'Doubl.':>8}{'Rejets':>8}")
for s in stats:
    print(f"{s[0]:28}{s[1]:>6}{s[2]:>6}{s[3]:>8}{s[4]:>8}")
for r in rejects:
    print("REJET", r[0], "ligne", r[1], ":", r[2])
print("Rapport :", name)
