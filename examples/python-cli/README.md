# Exemple — CLI Python minimal

Un petit programme Python qui affiche un message. Sert à découvrir
ForgeCode sur un projet trivial.

## Structure

```
python-cli/
├── README.md
├── src/hello.py
└── tests/test_hello.py
```

## Lancer

```bash
# 1. Initialiser ForgeCode dans ce dossier
forgecode init --yes
# → crée .forgecode/config.json

# 2. Vérifier l'environnement
forgecode doctor

# 3. Lancer les tests
pytest -v

# 4. Lancer le programme
python src/hello.py
```

## Attendu

```
$ python src/hello.py
Hello, ForgeCode!
```

## Avec ForgeCode

```bash
# Chat interactif dans ce projet
forgecode chat

# Demander à ForgeCode d'ajouter une option --name
# (le workspace est ce dossier)
```

## Nettoyage

```bash
rm -rf .forgecode/
```
