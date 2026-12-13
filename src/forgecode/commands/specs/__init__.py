# commands/specs/__init__.py

"""Manifestes déclaratifs des commandes ForgeCode.

Chaque module expose une constante ``COMMAND: Command`` décrivant
une capacité (nom, résumé, transports, handler). Ces modules sont
**purement déclaratifs** : aucune logique métier, uniquement des
références vers les handlers de ``forgecode.commands.handlers``.

L'import de ce package déclenche l'enregistrement dans le registre
global (``forgecode.commands.registry.registry``) via ``__init__.py``
ou via l'appel explicite de ``build_default_registry()``.
"""
