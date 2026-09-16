# 📘 README – Système AST de ForgeCode

ForgeCode AST est un sous‑système permettant d’effectuer des modifications de code **structurelles**, fiables et sûres, grâce à l’analyse syntaxique via Tree‑sitter.  
Il remplace les patchs textuels fragiles par des opérations précises : renommage, suppression de fonction, insertion ciblée, remplacement de corps, etc.

## 🎯 Objectifs

- Fournir un moteur de refactor professionnel  
- Éviter les hallucinations de patch textuel  
- Garantir la validité syntaxique après chaque modification  
- Permettre aux agents autonomes de modifier le code sans risque  
- S’intégrer proprement dans le pipeline ForgeCode (Planner → Dispatcher → CodingAgent → Reviewer)

## 🧩 Architecture

### 1. ASTEditor
- Parse le code via Tree‑sitter  
- Fournit des primitives de manipulation :  
  - renommage de symboles  
  - suppression de fonctions  
  - remplacement de corps  
  - modification de valeurs de retour  
  - insertion de code à des positions précises  

### 2. ASTOperations
- Regroupe les opérations de haut niveau utilisées par les agents  
- Chaque opération retourne :  
  - le nouveau code  
  - un résumé humain lisible  

### 3. ASTEditTool
- Interface tool utilisée par le CodingAgent  
- Lit le fichier (sandbox ou direct)  
- Applique l’opération AST  
- Génère un diff unifié  
- Écrit le fichier modifié  
- Retourne :  
  - patch  
  - preview  
  - summary  

### 4. DiffGenerator
- Produit un diff unifié propre et lisible  
- Utilisé par le Reviewer et le pipeline de patch  

### 5. FileReader
- Lecture sandbox‑safe  
- Utilisé par ASTEditTool  

### 6. LanguageRegistry
- Charge `my-languages.so`  
- Fournit les langages Tree‑sitter disponibles  

## 🔧 Intégration dans ForgeCode

### PlannerFlow
- Détecte les intentions structurelles (rename, delete, insert…)  
- Convertit automatiquement les steps en opérations AST  

### StepDispatcher
- Route les steps `ast_edit` vers ASTEditTool  

### CodingAgent
- Exécute `ast_edit` comme un tool normal  
- Retire `cwd` des arguments  

### Reviewer / ReviewerStrict
- Comprennent les patchs AST  
- Ne rejettent pas les patchs minimalistes  

### DebuggerAgent
- Propose des correctifs en langage naturel  
- Ne génère jamais de code  
- Laisse le système convertir en AST  

## 🚀 Fonctionnement général

1. L’utilisateur demande une modification  
2. L’ArchitectAgent propose un plan  
3. Le PlannerAgent génère des steps  
4. Le PlannerFlow détecte les intentions AST  
5. Le StepDispatcher appelle `ast_edit`  
6. Le CodingAgent exécute l’opération  
7. Le Reviewer valide  
8. Le pipeline applique le patch  

## 📦 Compilation des langages Tree‑sitter

Le fichier `my-languages.so` doit contenir les langages nécessaires.  
Exemple minimal :

- Python  
- JavaScript  
- TypeScript  

## 🛠 Exemple d’opérations AST

- Renommer un symbole  
- Renommer une fonction  
- Supprimer une fonction  
- Remplacer un corps de fonction  
- Modifier une valeur de retour  
- Insérer du code après un nœud précis  

## 🧪 Tests

Le système AST inclut des tests unitaires :

- test_ast_reader  
- test_ast_operations  
- test_ast_edit_tool  
- test_ast_diff  

Tous doivent être verts pour garantir la stabilité.

## 🏁 Conclusion

Le système AST de ForgeCode fournit une base solide pour un refactor automatique **professionnel**, fiable et extensible, tout en restant **simple**, **propre** et **sans sur‑ingénierie**.