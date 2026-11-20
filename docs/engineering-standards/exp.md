# ENG-EXP — Experimentação e reprodutibilidade

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-EXP-001 — Run nunca sobrescreve outro
P0 · BLOCKER · pendente T-010
- **Regra:** cada run grava em `experiments/<run_id>/` novo; a criação falha se o diretório existir
  (GR-11).
- **Verificação:** teste unitário de `runs.py` (T-010) que cria o mesmo `run_id` duas vezes e espera erro.

### ENG-EXP-002 — Run registra o necessário para reproduzir
P0 · HIGH · pendente T-010
- **Regra:** todo run registra seed, configuração resolvida, commit do código, hashes dos dados,
  versões (Python, torch, pacote) e dispositivo.
- **Verificação:** teste do conteúdo do registro do run (T-010).

### ENG-EXP-003 — Seeds controladas e limites de determinismo declarados
P0 · HIGH · pendente T-009
- **Regra:** uma função define as seeds de `random` e `torch` a partir da configuração. Operações não
  determinísticas (comuns em GPU) são aceitas e documentadas; o teste de determinismo roda em CPU.
- **Verificação:** teste da T-009 (mesma seed → mesmo tensor em CPU).

### ENG-EXP-004 — Estado do código registrado
P1 · MEDIUM · pendente T-010
- **Regra:** o run registra se o working tree tinha alterações não commitadas, para que resultados
  de código não versionado sejam identificáveis.
- **Verificação:** teste do registro do run (T-010).
