# Structure du Livrable ZIP Final — Groupe Berrichi & Ayadi

Le livrable final à déposer doit impérativement être une archive nommée :

**`Groupe_Berrichi_Ayadi.zip`**

---

## Contenu obligatoire de `Groupe_Berrichi_Ayadi.zip`

```text
Groupe_Berrichi_Ayadi.zip
├── 01_Noms_Groupe_Berrichi_Ayadi.pdf         # PDF contenant les noms : Fatima BERRICHI & Salma AYADI (2026/2027)
├── 02_Documentation_Fonctionnelle.pdf        # Export PDF de docs/documentation_fonctionnelle.md
├── 03_Planning_Projet.pdf                    # Export PDF du planning (docs/planning.md / Google Sheets)
├── 04_Captures_GitHub/                       # Captures d'écran du dépôt GitHub en mode Public
│   ├── capture_repo_github.png
│   └── capture_visibilite_public.png
├── 05_Captures_Deploiement/                  # Captures d'écran de l'application déployée en ligne (Render)
│   ├── capture_render_dashboard.png
│   └── capture_app_en_ligne.png
├── LIENS_PROJET.txt                          # Fichier texte rempli avec les liens GitHub, app déployée et plateforme cloud
└── code_source/                              # Dossier complet du projet (sans .venv ni __pycache__)
    ├── app.py
    ├── README.md
    ├── requirements.txt
    ├── Procfile
    ├── render.yaml
    ├── .gitignore
    ├── .env.example
    ├── LIENS_PROJET.txt
    ├── STRUCTURE_ZIP.md
    ├── services/
    ├── templates/
    ├── static/
    ├── docs/
    └── tests/
```

---

## Checklist avant création du ZIP

1. Vérifier que `LIENS_PROJET.txt` est complété avec l'URL du dépôt GitHub Public, l'URL publique de l'application déployée et le nom de la plateforme cloud (`Render`).
2. Vérifier que le dépôt GitHub est bien en **Public** et ne contient aucun fichier `.env` ni `.venv/`.
3. Exporter les documents PDF demandés :
   - PDF des noms du groupe (`Fatima BERRICHI & Salma AYADI - Module Python Avancé 2026/2027`)
   - Documentation fonctionnelle en PDF (`docs/documentation_fonctionnelle.md`)
   - Planning en PDF (depuis Google Sheets ou `docs/planning.md`)
4. Ajouter les captures d'écran GitHub et du déploiement en ligne.
5. Compresser le tout dans **`Groupe_Berrichi_Ayadi.zip`**.
