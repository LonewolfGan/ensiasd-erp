"""Génère les 7 fichiers Excel du système existant (données fictives AVEC bruit)."""
import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

random.seed(42)
OUT = Path(__file__).parent / "source"
OUT.mkdir(exist_ok=True)


def save(name, header, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(header)
    for row in rows:
        ws.append(row)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 22
    wb.save(OUT / name)


FILIERES = {"IDIA": "Ingénierie des Données et Intelligence Artificielle", "CYB": "Cybersécurité"}
MODULES = [  # code, intitulé, filière, semestre, heures
    ("IA101", "Bases de données", "IDIA", "S1", 48), ("IA102", "Programmation Python", "IDIA", "S1", 42),
    ("IA103", "Statistiques", "IDIA", "S1", 36), ("IA104", "Apprentissage automatique", "IDIA", "S3", 48),
    ("IA105", "Systèmes ERP", "IDIA", "S3", 36), ("CY101", "Réseaux informatiques", "CYB", "S1", 48),
    ("CY102", "Systèmes Linux", "CYB", "S1", 42), ("CY103", "Cryptographie", "CYB", "S3", 36),
    ("CY104", "Sécurité des réseaux", "CYB", "S3", 48), ("CY105", "Droit du numérique", "CYB", "S3", 24),
]
PROFS = [("P01", "Alaoui", "Karim"), ("P02", "Benali", "Salma"), ("P03", "Chraibi", "Youssef"),
         ("P04", "Daoudi", "Nadia"), ("P05", "El Fassi", "Hamza"), ("P06", "Idrissi", "Meryem"),
         ("P07", "Kettani", "Omar"), ("P08", "Lahlou", "Imane")]
TEACHES = {"P01": ["IA101", "IA105"], "P02": ["IA102", "IA104"], "P03": ["IA103"], "P04": ["CY101"],
           "P05": ["CY102", "CY104"], "P06": ["CY103"], "P07": ["CY105"], "P08": []}
TEACHES["P08"], TEACHES["P01"] = ["IA105"], ["IA101"]
teacher_of = {m: p for p, ms in TEACHES.items() for m in ms}

FIRST = ["Amine", "Sara", "Mehdi", "Fatima", "Yassine", "Khadija", "Anas", "Hajar", "Reda", "Salma",
         "Ayoub", "Zineb", "Hicham", "Aya", "Ilyas", "Nour"]
LAST = ["Amrani", "Bakkali", "Cherkaoui", "Doukkali", "Ennaji", "Filali", "Guessous", "Hassani",
        "Jabri", "Lamrani", "Mansouri", "Naciri", "Ouazzani", "Rachidi", "Sabri", "Tazi"]
students = []
for i in range(32):
    first, last = FIRST[i % 16], LAST[(i * 3 + i // 16) % 16]
    birth = date(2002, 1, 1) + timedelta(days=random.randrange(1200))
    students.append({"cne": f"R13{100100 + i * 37}", "last": last, "first": first, "birth": birth,
                     "email": f"{first}.{last}{i}@etu.ensiasd.ma".lower(),
                     "phone": f"06{random.randrange(10**7, 10**8)}", "fil": "IDIA" if i < 16 else "CYB"})

rows = []
for i, s in enumerate(students):
    birth = s["birth"].strftime(["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"][i % 3])
    last = s["last"].upper() if i % 4 == 0 else s["last"]
    first = f"  {s['first'].lower()} " if i % 7 == 0 else s["first"]
    fil = [s["fil"], s["fil"].lower() + " ", FILIERES[s["fil"]]][i % 3]
    phone = s["phone"] if i % 5 else "+212 " + s["phone"][1:]
    email = "" if i in (9, 23) else s["email"]
    cne = "" if i == 13 else s["cne"]
    rows.append([last, first, cne, birth, email, phone, fil])
rows += [list(rows[3]), list(rows[20])]  # doublons
save("1_etudiants.xlsx", ["Nom", "Prénom", "CNE", "Date de naissance", "Email", "Téléphone", "Filière"], rows)

rows = [[p, l.upper() if i % 3 == 0 else l, f + (" " if i % 2 else ""),
         "" if p == "P07" else f"{f}.{l}@ensiasd.ma".replace(" ", "").lower(),
         f"05{28000000 + i * 1111}", (", " if i % 2 else " ; ").join(TEACHES[p])]
        for i, (p, l, f) in enumerate(PROFS)]
rows.append(list(rows[1]))
save("2_professeurs.xlsx", ["Matricule", "Nom", "Prénom", "Email", "Téléphone", "Modules enseignés"], rows)

rows = [[c.lower() if c == "IA103" else c, n, f if i % 2 else FILIERES[f], s, f"{h}h" if i % 3 == 0 else h]
        for i, (c, n, f, s, h) in enumerate(MODULES)]
save("3_modules_filieres.xlsx", ["Code", "Module", "Filière", "Semestre", "Volume horaire"], rows)

SLOTS = [("Lundi", "08:30", "10:30"), ("Lundi", "10:45", "12:45"), ("Mardi", "08:30", "10:30"),
         ("Mercredi", "14:00", "16:00"), ("Jeudi", "08:30", "10:30")]
rows = []
for i, (code, *_rest) in enumerate(MODULES):
    day, start, end = SLOTS[i % 5]
    rows.append([teacher_of[code], code, day.upper() if i % 3 == 0 else day,
                 start.replace(":", "h") if i % 2 else start, end,
                 "Salle A1" if code.startswith("IA") else "Salle B2"])
rows.append(["P03", "IA103", "Lundi", "09:00", "11:00", "Salle A1"])  # conflit volontaire
save("4_horaires.xlsx", ["Matricule", "Code module", "Jour", "Début", "Fin", "Salle"], rows)


def calendar_rows(start_day):
    rows = []
    for i, (code, _n, fil, *_r) in enumerate(MODULES):
        d = start_day + timedelta(days=i % 5)
        sup = [PROFS[i % 8][0], PROFS[(i + 3) % 8][0]]
        rows.append([code, fil, d.strftime("%d/%m/%Y") if i % 2 else d.isoformat(),
                     "09h00" if i < 5 else "14:00", "" if i == 6 else f"Amphi {1 + i // 5}",
                     ("; " if i % 2 else ", ").join(sup)])
    return rows


HEAD = ["Code module", "Filière", "Date", "Heure", "Salle", "Surveillants"]
controls = calendar_rows(date(2026, 11, 9))
controls[7][2] = ""  # date manquante
save("5_controles.xlsx", HEAD, controls)
save("6_examens.xlsx", HEAD, calendar_rows(date(2027, 1, 11)))

rows = []
for i, s in enumerate(students):
    for code, _n, fil, *_r in MODULES:
        if fil != s["fil"]:
            continue
        cc = round(random.uniform(7, 18) * 4) / 4
        ex = round(random.uniform(6, 19) * 4) / 4
        final = round(0.4 * cc + 0.6 * ex, 2)
        rows.append([s["cne"], code, str(cc).replace(".", ",") if i % 3 == 0 else cc, ex, final])
rows[5][2] = "ABS"
rows[17][3] = 25
rows[30][4] = 19.5  # note finale fausse
rows[44][3] = ""
rows[60][0] = "R99999999"  # CNE inconnu
rows.append(list(rows[2]))  # doublon
save("7_notes.xlsx", ["CNE", "Code module", "Note contrôle", "Note examen", "Note finale"], rows)
print("7 fichiers créés dans", OUT)
