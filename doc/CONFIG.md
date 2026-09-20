# Configuration ForgeCode

## Cascade de résolution

1. Variables d'environnement `os.environ`
2. Fichier `.env.{ENVIRONMENT}` (ex: `.env.test`)
3. Fichier `.env.example` (fallback)
4. Défauts Pydantic dans `core/config.py`

## Environnements

| ENVIRONMENT | Fichier chargé | LOG_LEVEL | Usage |
|---|---|---|---|
| `dev` | `.env.dev` | INFO | dev quotidien |
| `debug` | `.env.debug` | DEBUG | diagnostic |
| `test` | `.env.test` | WARNING | tests automatisés |
| `prod` | `.env.prod` | INFO | production |

## Commandes

- `make config` — affiche la config effective
- `ENVIRONMENT=debug make test-automated` — mode verbeux
- `make test-automated` — mode normal (test)
