# ENSIASD ERP : gestion de scolarité avec Odoo 19 et résumé de cours par IA

Projet de fin de module ERP (ENSIASD Taroudant, filière MGSI). Il remplace sept fichiers Excel par un ERP Odoo et permet aux étudiants de consulter des résumés de cours générés par IA. **Toutes les données sont fictives.**

## Fonctionnalités

- Gestion des étudiants, professeurs, filières et modules
- Emploi du temps avec détection des conflits (salle, professeur, filière)
- Contrôles et examens avec surveillants, synchronisés avec le calendrier
- Notes, note finale (40 % contrôle, 60 % examen) et décision
- Résumé d'un support PDF par l'API Gemini, validé par le professeur avant publication
- Trois rôles : Administration, Professeur, Étudiant
- Migration des données avec nettoyage, rapport de qualité et lignes rejetées

## Technologies

Odoo 19 Community, PostgreSQL 17, Docker Compose, Python, API Gemini

## Structure

```
addons/ensiasd_school/   module Odoo personnalisé
migration/               fichiers Excel, nettoyage et import
cours/                   supports PDF d'essai
docker-compose.yml       environnement Odoo + PostgreSQL
```

## Installation (Ubuntu)

1. Installer les outils et démarrer les conteneurs :

```bash
sudo apt install -y docker.io docker-compose-v2 python3-openpyxl
sudo docker compose up -d
```

2. Sur http://localhost:8069, créer la base `ensiasd` (langue : français, sans données de démonstration).

3. Installer le module :

```bash
sudo docker compose exec odoo /entrypoint.sh odoo -d ensiasd -i ensiasd_school --stop-after-init --no-http
sudo docker compose restart odoo
```

4. Migrer les données :

```bash
cd migration
python3 2_nettoyer.py                  # montre les lignes rejetées
python3 2_nettoyer.py --corrections    # applique corrections.csv
python3 3_importer.py                  # demande le compte administrateur
```

## Configuration de l'IA

Créer une clé sur [Google AI Studio](https://aistudio.google.com/apikey), puis, dans Odoo en mode développeur (`/odoo?debug=1`), ajouter un paramètre système :

| Clé | Valeur |
|---|---|
| `ensiasd.gemini_api_key` | votre clé API |
| `ensiasd.gemini_model` (facultatif) | `gemini-flash-latest` par défaut |

Ne jamais enregistrer la clé dans le dépôt. Avec l'offre gratuite, le contenu envoyé peut être utilisé par Google : ne pas transmettre de données personnelles.

## Comptes de démonstration

Créés par le script d'import, pour un usage local uniquement.

| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Professeur | `prof` | `prof2026` |
| Étudiant | `etudiant` | `etudiant2026` |

## Limites

- Les supports scannés (images) ne sont pas pris en charge.
- La génération du résumé bloque l'écran pendant quelques dizaines de secondes.
- Configuration destinée au développement : changer les mots de passe et activer HTTPS avant toute mise en production.

## Auteurs

TCHOHLO Kodjo Fofo Honoré et ZIZI Brahim
