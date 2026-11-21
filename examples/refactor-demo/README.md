# Exemple — Refactor demo

Un fichier monolithique avec des **pattern guards** (conditions imbriquées
qui pourraient être aplaties). Sert à découvrir ForgeCode pour refactorer
du code existant.

## Structure

```
refactor-demo/
├── README.md
├── monolith.py
└── tests/test_monolith.py
```

## Lancer

```bash
# 1. Initialiser ForgeCode
forgecode init --yes

# 2. Vérifier que les tests passent (avant refactor)
pytest -v

# 3. Lancer le programme
python monolith.py
```

## Le pattern guard

`monolith.py` contient une fonction `process_order()` avec des conditions
imbriquées. Le refactor consiste à :

1. **Extraire des fonctions** pour chaque branche
2. **Aplatir les conditions** (early returns)
3. **Garder les tests verts** (ils ne changent pas)

## Avec ForgeCode

```bash
# Chat interactif
forgecode chat

# Demander à ForgeCode :
# "Refactore process_order() en extrayant des fonctions et en
#  utilisant des early returns. Les tests doivent rester verts."
```

## Nettoyage

```bash
rm -rf .forgecode/
```
