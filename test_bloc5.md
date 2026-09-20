# Bloc 5 — Tool System

## 1. Filesystem

```text
/auto Read the file workspace/hello.py and show its content
/auto Write a new file workspace/test.txt with the content "Hello ForgeCode!"
/auto Append "This is a new line" to workspace/test.txt
/auto List all files in the workspace directory
/auto Search for "greet" in workspace/hello.py
/auto Create a directory workspace/src and a file workspace/src/main.py
/auto Delete workspace/test.txt
/auto Check if workspace/hello.py exists
```

## 2. AST

```text
/auto Extract all functions from workspace/hello.py
/auto Find symbol 'greet' in the workspace
/auto Rename function 'greet' to 'say_hello' in workspace/hello.py
/auto Map the codebase structure of the workspace
/auto Edit the say_hello function in workspace/hello.py to use f-string and add an exclamation point
```

## 3. Patch

```text
/auto Generate a patch to change the greet function in workspace/hello.py to use f-string
/auto Apply the patch to workspace/hello.py
```

## 4. Project

```text
/auto Summarize the project structure in the workspace
/auto Analyze dependencies in the workspace
/auto Generate architecture diagram of the workspace
/auto Find all Python files in the workspace
```

## 5. Shell

```text
/auto Run the command 'ls -la' in the workspace
/auto List all running processes
/auto Check if command 'rm -rf /' is safe to run
/auto Run the command 'python -c "print(\"Hello\")"'
```

## 6. Web

```text
/auto Search the web for "Python best practices 2024"
/auto Scrape the content from https://docs.python.org/3/
```

## 7. Git

```text
/auto Show git status of the workspace
/auto Show git diff of the workspace
```

## 8. Mode autonome

```text
/auto Create a Python function that calculates factorial with tests, then fix errors if tests fail
/auto Improve the greet function in workspace/hello.py to use f-string and add an exclamation point
```

## 9. System

```text
/auto Run tests in the workspace
/auto Check if pytest is installed
```

---

# Tests de qualité du projet

Ces commandes sont des commandes shell et **ne doivent pas être envoyées à `/auto`** :

```bash
make quality
make lint
make complexity
make maintainability
make size
```

---

# Suite automatisée

```bash
make test-automated
```

## Sortie détaillée

```bash
make test-automated-verbose
```

## Catégories

```bash
make test-filesystem
make test-ast
make test-patch
make test-project
make test-shell
make test-web
make test-git
make test-autonomous
make test-system
make test-slash
```

## Rapport

```bash
make test-report
```

## Nettoyage + suite complète

```bash
make test-full
```

---

# Nombre de tests

| Catégorie  |  Tests |
| ---------- | -----: |
| Filesystem |      8 |
| AST        |      5 |
| Patch      |      2 |
| Project    |      4 |
| Shell      |      4 |
| Web        |      2 |
| Git        |      2 |
| Autonomous |      2 |
| System     |      2 |
| **Total**  | **31** |

Les commandes `/help`, `/files`, `/context`, `/models`, `/memory`, `/plan` et `/clear` constituent une catégorie supplémentaire dans `test_forgecode_automated.py` et portent le total de la suite automatisée à **38 tests** si la catégorie `slash` est incluse.
