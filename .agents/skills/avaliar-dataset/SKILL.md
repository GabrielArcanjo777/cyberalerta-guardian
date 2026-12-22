---
name: avaliar-dataset
description: Mede as regras nas 305 mensagens sintéticas e atualiza docs/metricas.md. Use depois de mexer nas regras.
---

# Medir as regras

```bash
python backend/scripts/medir_regras.py
git diff docs/metricas.md
```

- **Avisa o contato** (65 ou mais): alarme falso tem que continuar em zero.
- **Vira caso** (40 ou mais): aqui importa pegar mais golpe.
- As mensagens são inventadas. O número serve para comparar com o commit anterior, não para prever o mundo real (ADR-007).

Pronto quando o diff de `metricas.md` está explicado no commit, e os números do README, do site e de `test_regras.py` batem.
