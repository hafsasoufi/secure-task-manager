# Mes tâches : application web sécurisée

Gestionnaire de tâches Flask avec PostgreSQL, déployable avec Docker.

## Exécution locale
1. Installer Docker et Docker Compose.
2. `cp .env.example .env`
3. Remplir `SECRET_KEY` et `DB_PASSWORD` avec deux valeurs différentes (`openssl rand -hex 32`).
4. `docker compose up -d --build`
5. Ouvrir http://localhost:8000

## Déploiement (VM Ubuntu)
1. Ouvrir uniquement les ports 22, 80 et 443. Faire pointer un domaine vers la VM.
2. Cloner le dépôt, créer `.env` avec `COOKIE_SECURE=1`, lancer l'étape 4.
3. `sudo apt install nginx certbot python3-certbot-nginx`
4. Dans `/etc/nginx/sites-available/default`, mettre `server_name votre-domaine;` et remplacer le bloc `location /` par :

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }

5. `sudo nginx -t && sudo systemctl reload nginx`
6. `sudo certbot --nginx -d votre-domaine --redirect`

## Sécurité
Mots de passe hachés, protection CSRF, requêtes via ORM, limitation des tentatives,
cookies protégés, en-têtes HTTP, conteneur non root, base non exposée, HTTPS.
