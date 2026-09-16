# 🔁 ForgeCode — Templates Autonomous

Ce dossier contient **tous les prompts utilisés par le moteur autonome** de ForgeCode.  
Ils sont chargés via le moteur de templates unifié (`TemplateEngine`) et utilisés par :

- `AutonomousLoop`
- `autonomous_agent.py`
- `refactor_detector.py`
- `output_builder.py`

Ces templates définissent **le comportement complet du moteur autonome**, étape par étape.

---

# 🧭 Structure générale

```
prompts/autonomous/
│
├── AUTONOMOUS_ITERATION.md
├── AUTONOMOUS_PATCH_ACCEPTED.md
├── AUTONOMOUS_PATCH_REJECTED.md
├── AUTONOMOUS_DEBUG_FIX.md
├── AUTONOMOUS_ERROR_DETECTED.md
├── AUTONOMOUS_SUCCESS.md
├── AUTONOMOUS_MAX_ITERS.md
└── README.md   ← ce fichier
```

---

# 🟦 1. Templates Autonomous

| Template | Rôle |
|---------|------|
| `AUTONOMOUS_ITERATION.md` | Message généré à chaque itération |
| `AUTONOMOUS_PATCH_ACCEPTED.md` | Patch accepté |
| `AUTONOMOUS_PATCH_REJECTED.md` | Patch rejeté |
| `AUTONOMOUS_DEBUG_FIX.md` | Le debugger propose un correctif |
| `AUTONOMOUS_ERROR_DETECTED.md` | Une erreur a été détectée |
| `AUTONOMOUS_SUCCESS.md` | Succès final |
| `AUTONOMOUS_MAX_ITERS.md` | Trop d’itérations |

---

# 🟩 2. Variables disponibles

Les templates Autonomous utilisent des variables comme :

- `{{I}}` → numéro d’itération  
- `{{MAX_ITERS}}`  
- `{{RESULT}}`  
- `{{ERROR}}`  
- `{{FIX}}`  
- `{{LAST_RESULT}}`  

Ces variables sont injectées par :

- `AutonomousLoop`
- `output_builder.py`
- `refactor_detector.py`

---

# 🟧 3. Rôle du moteur Autonomous

Le moteur autonome :

- applique des patchs  
- détecte les erreurs  
- propose des corrections  
- valide les résultats  
- boucle jusqu’à succès ou max itérations  

Les templates définissent **tous les messages** envoyés au LLM pendant ce processus.

---

# 🧩 4. Résumé

Le dossier `prompts/autonomous/` fournit :

- les prompts du moteur autonome  
- les messages de patching  
- les messages de debug  
- les messages de succès / erreur  
- une architecture claire et extensible  

Il constitue la base du mode autonome de ForgeCode.
