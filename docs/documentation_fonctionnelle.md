# Documentation Fonctionnelle — Projet Mail Checker

**Module :** Python Avancé (2026/2027)  
**Membres du groupe :** Fatima BERRICHI & Salma AYADI  
**Nom de l'application :** Mail Checker  

---

## 1. Problématique

Dans les applications web modernes (inscription utilisateur, formulaires de contact, campagnes emailing, CRM), la saisie d'adresses email erronées, inexistantes ou temporaires engendre plusieurs problèmes majeurs :
- **Taux de rebond élevé (*hard bounces*)** nuisant à la délivrabilité et à la réputation des serveurs d'envoi.
- **Pollution des bases de données** par des adresses jetables créées uniquement pour contourner une inscription.
- **Perte de qualité commerciale** liée à l'utilisation d'adresses génériques de rôle (`info@`, `contact@`, `admin@`) peu adaptées aux communications personnalisées.
- **Erreurs de saisie utilisateur** (ex. `gmial.com` au lieu de `gmail.com`) difficiles à détecter par une simple expression régulière côté navigateur.

L'objectif du projet **Mail Checker**, conçu et développé par **Fatima BERRICHI** et **Salma AYADI**, est de fournir une application web fiable, rapide et ergonomique capable d'évaluer automatiquement la validité technique et la qualité d'une adresse email ou d'une liste complète avant son exploitation.

---

## 2. Fonctionnalités détaillées

### 2.1 Vérification unitaire depuis la page d'accueil
- Saisie d'une adresse email dans un champ dédié avec bouton **Vérifier**.
- Exemples rapides cliquables permettant de tester immédiatement des cas valides, de rôle, jetables ou invalides.
- Suggestion intelligente de correction en cas de faute de frappe détectée sur les grands fournisseurs.

### 2.2 Pipeline de contrôle technique
1. **Contrôle syntaxique (Regex)** : vérification de la longueur totale (`<= 254`), de la partie locale (`<= 64`, sans points consécutifs ni en début/fin) et de la structure du nom de domaine.
2. **Existence du domaine (DNS)** : interrogation des enregistrements DNS (`MX`, `A`, `AAAA`, `NS`) via la bibliothèque `dnspython` pour confirmer que le domaine est actif.
3. **Vérification des serveurs MX** : extraction et tri par priorité des enregistrements `MX` afin de déterminer si le domaine est configuré pour recevoir des emails.
4. **Détection des emails jetables / temporaires** : comparaison du domaine (et de ses domaines parents) avec une base intégrée de fournisseurs temporaires (`yopmail.com`, `mailinator.com`, `10minutemail.com`, `guerrillamail.com`, `tempmail.com`, etc.).
5. **Détection des adresses de rôle** : analyse du préfixe local (incluant les alias `+`) pour identifier les adresses génériques (`info@`, `contact@`, `admin@`, `support@`, `noreply@`, `rh@`, `commercial@`, etc.).

### 2.3 Score de qualité et indicateur visuel
Chaque analyse attribue un score de **0 % à 100 %** accompagné d'un code couleur clair :
- **Vert — `Valide` (80 % à 100 %)** : syntaxe correcte, domaine actif, serveur MX présent, adresse non jetable et non générique.
- **Orange — `Risqué` (40 % à 79 %)** : adresse syntaxiquement valide mais présentant un risque (adresse de rôle, domaine temporaire ou absence d'enregistrement MX).
- **Rouge — `Invalide` (0 % à 39 %)** : syntaxe invalide ou domaine inexistant (`NXDOMAIN`).

### 2.4 Vérification en masse
- Zone de texte permettant de coller une liste d'emails (séparés par retour à la ligne, virgule ou point-virgule).
- Support de l'import direct d'un fichier `.txt` ou `.csv`.
- Traitement concurrent côté serveur (`ThreadPoolExecutor`) et mise en cache DNS par domaine pour optimiser les temps de réponse.
- Affichage de compteurs synthétiques (Total, Valides, Risqués, Invalides) et filtres dynamiques par statut.

### 2.5 Historique des vérifications & Export CSV
- Conservation automatique des vérifications récentes dans le navigateur (`localStorage`), avec possibilité de cliquer sur une entrée pour réafficher son rapport complet ou de vider l'historique.
- Export au format **CSV UTF-8 (avec BOM)** via l'endpoint serveur `/api/export-csv` pour un ouverture propre sous Microsoft Excel et Google Sheets.

### 2.6 Ergonomie, Responsive & Dark Mode
- Interface conçue en **Dark Mode** par défaut, avec bouton de bascule vers le **Light Mode**.
- Mise en page responsive s'adaptant aux écrans desktop, tablettes et smartphones.

---

## 3. Architecture technique

L'application suit une architecture web modulaire **Client / Serveur (MVC simplifié)** :

- **Couche Présentation (`templates/index.html`, `static/css/style.css`, `static/js/app.js`)** :
  - Rendu HTML5 servi par Flask.
  - Communication asynchrone JSON avec le serveur via `fetch()`.
  - Persistance locale de l'historique et de la préférence de thème dans `localStorage`.
- **Couche Contrôleur / API (`app.py`)** :
  - `GET /` : page principale de l'application.
  - `GET /health` : sonde de disponibilité pour le déploiement cloud.
  - `POST /api/verify` : vérification d'une adresse unique.
  - `POST /api/verify-bulk` : vérification parallèle d'un lot d'adresses (jusqu'à 200 par défaut).
  - `POST /api/export-csv` : génération et téléchargement du fichier CSV.
- **Couche Métier (`services/email_validator.py`)** :
  - Fonctions pures et testables (`validate_syntax`, `is_disposable_domain`, `is_role_address`, `check_domain_and_mx`, `compute_quality_score`, `verify_email`, `verify_bulk_emails`).
  - Cache LRU sur la résolution DNS (`check_domain_and_mx`) et timeout configurable via la variable d'environnement `DNS_TIMEOUT`.
- **Couche Déploiement & Sécurité** :
  - Aucune clé secrète ni mot de passe dans le code source ; configuration pilotée par variables d'environnement (`SECRET_KEY`, `PORT`, `DNS_TIMEOUT`, `MAX_BULK_EMAILS`, `FLASK_DEBUG`).
  - Prêt pour déploiement public sur **Render** avec `Procfile`, `render.yaml` et serveur WSGI `gunicorn`.

---

## 4. Conclusion

Le projet **Mail Checker**, réalisé par **Fatima BERRICHI** et **Salma AYADI**, répond à l'ensemble des exigences fonctionnelles et techniques du module Python Avancé 2026/2027. Il combine un moteur de validation Python rigoureux (syntaxe, DNS/MX, réputation jetable et rôle) avec une interface web moderne, responsive et prête pour la mise en production publique sur le cloud.
