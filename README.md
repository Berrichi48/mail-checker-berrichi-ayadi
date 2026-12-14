# Projet Mail Checker - Fatima BERRICHI & Salma AYADI - 2026/2027

Application web moderne de vérification, d'audit DNS/MX et de scoring d'adresses email, développée dans le cadre du **Module Python Avancé (2026/2027)**.

---

## Membres du groupe
- **Fatima BERRICHI**
- **Salma AYADI**

---

## Fonctionnalités principales

- **Vérification unitaire instantanée** : saisie d'une adresse email avec bouton **Vérifier** et exemples rapides.
- **Validation syntaxique (Regex)** : contrôle strict conforme aux standards (longueur, structure `local@domaine`, caractères autorisés).
- **Vérification du domaine (DNS)** : détection de l'existence réelle du domaine via enregistrements `A`, `AAAA`, `NS` et `MX`.
- **Vérification des serveurs MX** : interrogation DNS des enregistrements `MX` triés par priorité pour confirmer la capacité de réception.
- **Détection d'emails jetables / temporaires** : identification de plus de 100 fournisseurs temporaires (`yopmail.com`, `mailinator.com`, `10minutemail.com`, `tempmail.com`, etc.) et de leurs sous-domaines.
- **Détection d'adresses de rôle** : repérage des boîtes génériques (`info@`, `contact@`, `admin@`, `support@`, `noreply@`, etc.).
- **Score de qualité en % et code couleur** :
  - **Vert (`Valide`, 80–100%)** : adresse fiable et prête à recevoir des emails.
  - **Orange (`Risqué`, 40–79%)** : adresse générique de rôle, domaine sans MX ou domaine temporaire.
  - **Rouge (`Invalide`, 0–39%)** : syntaxe incorrecte ou domaine inexistant.
- **Suggestion anti-faute de frappe** : proposition automatique en cas de coquille fréquente (ex. `gmial.com` -> `gmail.com`).
- **Vérification en masse** : collage d'une liste d'emails ou import de fichier `.txt` / `.csv`, traitement concurrent et filtrage par statut.
- **Historique des vérifications** : sauvegarde locale persistante avec consultation rapide.
- **Export CSV** : téléchargement des résultats (unitaire, en masse ou historique) au format CSV UTF-8 compatible Excel et Google Sheets.
- **Interface moderne Responsive & Dark Mode** : thème sombre par défaut avec bascule vers le thème clair, adapté mobile/tablette/desktop.

---

## Technologies utilisées

- **Backend** : Python 3, Flask, `dnspython`, `gunicorn`, `python-dotenv`
- **Frontend** : HTML5, CSS3 (variables CSS, Flexbox/Grid, Dark Mode), JavaScript (Fetch API, `localStorage`)
- **Déploiement** : Render (`render.yaml`, `Procfile`)

---

## Structure du projet

```text
mail-checker/
├── app.py                              # Serveur Flask et routes API
├── services/
│   ├── __init__.py
│   └── email_validator.py              # Moteur de validation syntaxe, DNS/MX, jetable, rôle et scoring
├── templates/
│   └── index.html                      # Interface web responsive Dark Mode
├── static/
│   ├── css/
│   │   └── style.css                   # Feuille de style moderne (Dark/Light mode)
│   └── js/
│       └── app.js                      # Logique interactive, historique et export CSV
├── docs/
│   ├── documentation_fonctionnelle.md  # Documentation fonctionnelle et architecture
│   └── planning.md                     # Planning du projet prêt pour Google Sheets
├── tests/
│   └── test_app.py                     # Tests unitaires et fonctionnels (pytest)
├── requirements.txt                    # Dépendances Python
├── Procfile                            # Commande de démarrage Gunicorn
├── render.yaml                         # Configuration Render Blueprint
├── .env.example                        # Exemple de variables d'environnement
├── .gitignore                          # Fichiers exclus de Git
├── LIENS_PROJET.txt                    # Liens GitHub et déploiement public
└── STRUCTURE_ZIP.md                    # Guide de constitution du livrable ZIP final
```

---

## Installation et exécution en local

1. **Cloner le dépôt** :
   ```bash
   git clone <URL_DU_DEPOT>
   cd mail-checker
   ```

2. **Créer et activer un environnement virtuel** :
   ```bash
   python -m venv .venv
   # Windows PowerShell :
   .venv\Scripts\Activate.ps1
   # Linux / macOS :
   source .venv/bin/activate
   ```

3. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurer les variables d'environnement (optionnel en local)** :
   Copiez `.env.example` vers `.env` et adaptez les variables (`SECRET_KEY`, `PORT`, `DNS_TIMEOUT`). Aucun secret n'est codé en dur.

5. **Lancer l'application** :
   ```bash
   python app.py
   ```
   Ouvrez ensuite `http://127.0.0.1:5000` dans votre navigateur.

---

## Exécution des tests

```bash
pytest -v
```
