"""Crée 3 supports de cours PDF d'essai."""
from pathlib import Path

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

COURS = {
 "cours_bases_de_donnees.pdf": ("La normalisation des bases de données", [
  ("Introduction", "La normalisation est une méthode de conception des bases de données relationnelles. Son but est de réduire la redondance des données et d'éviter les anomalies d'insertion, de mise à jour et de suppression. Une table qui mélange les informations des étudiants et celles des modules répète le nom de l'étudiant à chaque inscription. Si ce nom change, il faut modifier toutes les lignes, avec un risque d'incohérence."),
  ("Dépendances fonctionnelles", "On dit qu'un attribut B dépend fonctionnellement d'un attribut A, noté A vers B, si à chaque valeur de A correspond une seule valeur de B. Par exemple le CNE détermine le nom de l'étudiant. Une clé candidate est un ensemble minimal d'attributs qui détermine tous les autres attributs de la table."),
  ("Première forme normale", "Une table est en première forme normale (1FN) si tous ses attributs contiennent des valeurs atomiques. Une colonne contenant plusieurs numéros de téléphone séparés par des virgules viole la 1FN. La solution consiste à créer une table séparée pour les téléphones."),
  ("Deuxième forme normale", "Une table est en 2FN si elle est en 1FN et si aucun attribut non clé ne dépend d'une partie seulement de la clé. Dans la table Note(CNE, CodeModule, NomModule, note), le nom du module dépend uniquement du code du module. Il faut donc le déplacer dans une table Module."),
  ("Troisième forme normale", "Une table est en 3FN si elle est en 2FN et si aucun attribut non clé ne dépend transitivement de la clé. Dans Etudiant(CNE, CodeFiliere, NomFiliere), le nom de la filière dépend du code de la filière, qui dépend du CNE. On crée une table Filiere."),
  ("Limites", "Une base fortement normalisée nécessite davantage de jointures. Dans les entrepôts de données, on dénormalise parfois volontairement pour accélérer les requêtes de lecture.")]),
 "cours_apprentissage.pdf": ("Introduction à l'apprentissage supervisé", [
  ("Principe", "L'apprentissage supervisé consiste à apprendre une fonction qui associe des entrées à des sorties à partir d'exemples étiquetés. Le modèle observe des couples composés de caractéristiques et d'une cible, puis généralise à des données jamais vues."),
  ("Classification et régression", "On parle de classification quand la cible est une catégorie, par exemple spam ou non spam. On parle de régression quand la cible est une valeur numérique, par exemple le prix d'un appartement."),
  ("Séparation des données", "Les données sont divisées en un ensemble d'entraînement, un ensemble de validation et un ensemble de test. L'ensemble de test n'est utilisé qu'à la fin pour estimer la performance réelle. Une répartition courante est 70 pour cent, 15 pour cent et 15 pour cent."),
  ("Surapprentissage", "Le surapprentissage se produit quand le modèle mémorise le bruit des données d'entraînement. L'erreur d'entraînement est faible mais l'erreur de test est élevée. On le limite par la régularisation, la validation croisée, l'ajout de données ou la simplification du modèle."),
  ("Mesures d'évaluation", "En classification, la précision est la proportion de vrais positifs parmi les prédictions positives, et le rappel est la proportion de vrais positifs parmi les positifs réels. Le score F1 est la moyenne harmonique des deux. En régression, on utilise souvent l'erreur quadratique moyenne."),
  ("Algorithmes", "Parmi les algorithmes courants figurent la régression linéaire, la régression logistique, les arbres de décision, les forêts aléatoires et les réseaux de neurones.")]),
 "cours_securite_reseaux.pdf": ("Les fondamentaux de la sécurité des réseaux", [
  ("Objectifs", "La sécurité repose sur trois propriétés : la confidentialité, l'intégrité et la disponibilité. La confidentialité réserve l'information aux personnes autorisées. L'intégrité garantit qu'elle n'a pas été modifiée. La disponibilité assure qu'elle reste accessible."),
  ("Pare-feu", "Un pare-feu filtre le trafic selon des règles portant sur les adresses, les ports et les protocoles. Un pare-feu à états suit les connexions ouvertes. La bonne pratique est de tout interdire par défaut puis d'autoriser le nécessaire."),
  ("Chiffrement", "Le chiffrement symétrique utilise la même clé pour chiffrer et déchiffrer ; AES en est un exemple. Le chiffrement asymétrique utilise une clé publique et une clé privée ; RSA en est un exemple. Le protocole TLS combine les deux pour sécuriser les communications web."),
  ("Menaces courantes", "L'hameçonnage trompe l'utilisateur pour obtenir ses identifiants. L'attaque de l'homme du milieu intercepte les échanges. Le déni de service sature un serveur pour le rendre indisponible."),
  ("Défense en profondeur", "La défense en profondeur superpose plusieurs protections : segmentation du réseau, authentification multifacteur, mises à jour régulières, journalisation et sauvegardes testées.")]),
}
styles = getSampleStyleSheet()
for filename, (title, sections) in COURS.items():
    story = [Paragraph(title, styles["Title"])]
    for head, body in sections:
        story += [Paragraph(head, styles["Heading2"]), Paragraph(body, styles["BodyText"])]
    SimpleDocTemplate(str(Path(__file__).parent / filename)).build(story)
