# core/context/file_scorer.py

import os


class FileScorer:
    """
    Scoring aligné ForgeCode (refactoré pour réduire la complexité) :
    - nom du fichier
    - chemin relatif
    - extension (bonus code + config)
    - mots-clés individuels
    - profondeur du chemin (bonus fichiers centraux)
    """

    CODE_EXT = {".py", ".ts", ".js", ".tsx", ".jsx"}
    CONFIG_EXT = {".json", ".yaml", ".yml", ".toml", ".ini"}
    DOC_EXT = {".md", ".txt"}

    # ---------------------------------------------------------
    # Sous-fonctions de scoring
    # ---------------------------------------------------------

    def _score_filename(self, q, name):
        return 3.0 if q in name else 0.0

    def _score_path(self, q, rel_lower):
        return 1.5 if q in rel_lower else 0.0

    def _score_keywords(self, keywords, name, rel_lower):
        score = 0.0
        for kw in keywords:
            if kw in name:
                score += 1.0
            if kw in rel_lower:
                score += 0.5
        return score

    def _score_extension(self, ext):
        if ext in self.CODE_EXT:
            return 1.0
        if ext in self.CONFIG_EXT:
            return 0.8
        if ext in self.DOC_EXT:
            return 0.5
        return 0.0

    def _score_depth(self, rel_path):
        depth = rel_path.count(os.sep)
        return max(0, 2 - depth) * 0.3  # depth 0 → +0.6, depth 1 → +0.3

    # ---------------------------------------------------------
    # Fonction principale (refactorée)
    # ---------------------------------------------------------

    def score(self, files, root, query):
        q = query.lower()
        keywords = [w for w in q.split() if len(w) > 2]

        scored = []

        for rel_path in files:
            name = os.path.basename(rel_path).lower()
            rel_lower = rel_path.lower()
            ext = os.path.splitext(rel_path)[1].lower()

            s = 0.0
            s += self._score_filename(q, name)
            s += self._score_path(q, rel_lower)
            s += self._score_keywords(keywords, name, rel_lower)
            s += self._score_extension(ext)
            s += self._score_depth(rel_path)

            if s > 0:
                scored.append((rel_path, s))

        return scored
