# ClubManager — Django Full-Stack Application

Application complète de gestion de clubs avec 4 rôles utilisateurs.

## Démarrage rapide

```bash
# 1. Créer l'environnement virtuel
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/Mac

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Appliquer les migrations
py manage.py migrate

# 4. Charger les données de démo
py manage.py shell -c "exec(open('seed_data.py').read())"

# 5. Lancer le serveur
py manage.py runserver
```

Ouvrir http://127.0.0.1:8000

## Comptes de démonstration

| Email | Mot de passe | Rôle |
|-------|-------------|------|
| admin@demo.com | demo1234 | System Admin |
| clubadmin@demo.com | demo1234 | Club Admin |
| manager@demo.com | demo1234 | Responsable |
| member@demo.com | demo1234 | Adhérent |
| member2@demo.com | demo1234 | Adhérent (demande en attente) |

## Structure

```
config/          → settings, urls principal
accounts/        → User custom, login, register, profil
clubs/           → Club, Membership, Event, toutes les vues
templates/       → HTML basé sur votre clubmanager-ui.html
static/css/      → CSS extrait directement de votre fichier HTML
```
