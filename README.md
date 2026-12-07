# Penapolis Fight Show

Landing page + API de ingressos/palpites.

- **App:** FastAPI + SQLModel (serve a página e a API) — porta interna `8000`
- **Banco:** SQLite em `/app/data/penapolis.db` (volume `pfs_data`) — sem servidor de banco, sem senha

## Endpoints

| Método | Rota | Uso |
|---|---|---|
| GET  | `/` | Landing page |
| GET  | `/api/placar` | `{tk, vitinho, total, capacidade}` |
| POST | `/api/ingressos` | `{"nome": "...", "palpite": "tk" \| "vitinho"}` → código do ingresso + placar |
| GET  | `/api/admin/ingressos.csv?token=ADMIN_TOKEN` | Lista para conferência na entrada (abre no Excel) |
| GET  | `/healthz` | Healthcheck |

Regras no servidor: nome e sobrenome obrigatórios, 1 ingresso por nome (ignora acento/caixa),
limite de `CAPACIDADE` ingressos (reservas processadas uma por vez).

## Variáveis (todas opcionais)

| Variável | Padrão | Descrição |
|---|---|---|
| `CAPACIDADE` | `2000` | Máximo de ingressos |
| `ADMIN_TOKEN` | vazio (CSV desativado) | Token do download da lista |

## Subir pelo Portainer

**Stacks → Add stack → Repository** apontando para este repositório (o Portainer faz o build).
Repositório privado: informe um token do GitHub com leitura do repo. Cadastre `ADMIN_TOKEN` se quiser o CSV.

Alternativa: copie a pasta para o servidor, rode `docker build -t penapolis-fight-show:latest .`
e cole o `docker-compose.yml` no **Web editor** sem a linha `build: .`.

Para atualizar: **Pull and redeploy**. Os votos ficam no volume `pfs_data` e não são perdidos.

## Cloudflare Tunnel
A app fica na rede externa `apps-network` (a mesma do `cloudflared`). No túnel, o Public Hostname fica:
**Type** `HTTP` · **URL** `penapolis-fight-show:8000`.

## Manutenção
- Backup: `docker cp penapolis-fight-show:/app/data/penapolis.db ./backup.db`
- Zerar os votos (ex.: depois dos testes): pare a stack, remova o volume `pfs_data` e suba de novo.

## Rodar localmente
```bash
docker network create apps-network   # só na primeira vez
docker compose up -d --build
```
Ou sem Docker: `pip install -r requirements.txt && uvicorn app.main:app` (o banco fica em `data/`).
Abrir o `index.html` direto do disco também funciona, em modo demonstração (votos só no navegador).
