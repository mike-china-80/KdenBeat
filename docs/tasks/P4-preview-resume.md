# Tâche P4-preview-resume : état de reprise dans la fenêtre d'aperçu

## Ce qui a changé

- [preview_ui.py](../../../preview_ui.py) : `shots`/`durations`/`kept` initiaux optionnels chaînés à travers `show_preview` → `PreviewWindow.__init__`, pour qu'un projet repris s'affiche pré-rempli.
- Contrat de confirmation inchangé (D4 : 3-uplets ou `None`) ; Annuler renvoie toujours `None` ; libellés, disposition et comportements de la fenêtre inchangés par ailleurs.

## Comment essayer

```bash
python -m pytest tests/test_preview_ui.py -q
```

## Evidence

- `tests/test_preview_ui.py` : **47 passed in 0.60s** (mesuré dans le worktree de la tâche, Python 3.14).
- L'état initial repris est rendu ; Confirmer renvoie toujours des 3-uplets D4 ; la suite existante (recensement des contrôles, ordre de tabulation, redimensionnement, lecture) reste verte.

## Limitations connues

- Seuls les plans, durées et statuts gardé/exclu sont pré-remplis ; les coupes/transitions restent recalculées par le pipeline (MD-4).
