# Exemple — API FastAPI minimale

Une API FastAPI avec un endpoint `/hello`. Sert à découvrir ForgeCode
sur un projet avec dépendance externe.

## Prérequis

```bash
pip install fastapi uvicorn httpx
```

## Structure

```
fastapi-mini/
├── README.md
├── app/main.py
└── tests/test_main.py
```

## Lancer

```bash
# 1. Initialiser ForgeCode
forgecode init --yes

# 2. Vérifier l'environnement
forgecode doctor

# 3. Lancer les tests
pytest -v

# 4. Lancer le serveur (optionnel)
uvicorn app.main:app --reload
# → http://127.0.0.1:8000/hello
```

## Attendu

```
$ curl http://127.0.0.1:8000/hello
{"message":"Hello, ForgeCode!"}
```

## Avec ForgeCode

```bash
# Chat interactif dans ce projet
forgecode chat

# Demander à ForgeCode d'ajouter un endpoint /goodbye
```

## Nettoyage

```bash
rm -rf .forgecode/
```
