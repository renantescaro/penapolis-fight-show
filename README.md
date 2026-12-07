# Penapolis Fight Show

Landing page + API de ingressos/palpites.

- **App:** FastAPI + SQLModel (serve a página e a API) — porta interna `8000`
- **Banco:** PostgreSQL 16 (volume `pfs_pgdata`)

## Endpoints

| Método | Rota | Uso |
|---|---|---|
| GET  | `/` | Landing page |
| GET  | `/api/placar` | `{tk, vitinho, total, capacidade}` |
| POST | `/api/ingressos` | `{"nome": "...", "palpite": "tk" \| "vitinho"}` → código do ingresso + placar |
| GET  | `/api/admin/ingressos.csv?token=ADMIN_TOKEN` | Lista para conferência na entrada (abre no Excel) |
| GET  | `/healthz` | Healthcheck |

Regras no servidor: nome e sobrenome obrigatórios, 1 ingresso por nome (ignora acento/caixa),
limite de `CAPACIDADE` ingressos com lock no Postgres (sem estouro em acessos simultâneos).

## Variáveis

| Variável | Padrão | Descrição |
|---|---|---|
| `POSTGRES_PASSWORD` | — (obrigatória) | Senha do banco |
| `POSTGRES_USER` / `POSTGRES_DB` | `pfs` | Usuário / nome do banco |
| `APP_PORT` | `8080` | Porta publicada no servidor (só se descomentar `ports` no compose) |
| `CAPACIDADE` | `2000` | Máximo de ingressos |
| `ADMIN_TOKEN` | vazio (CSV desativado) | Token do download da lista |

## Subir pelo Portainer

O editor web de stacks do Portainer **não faz build** a partir de arquivos locais. Escolha uma opção:

### Opção A — construir a imagem no servidor (mais simples)
1. Copie a pasta para o servidor: `scp -r penapolis-fight-show usuario@servidor:~/`
2. No servidor: `cd ~/penapolis-fight-show && docker build -t penapolis-fight-show:latest .`
3. Portainer → **Stacks → Add stack → Web editor** → cole o `docker-compose.yml`
   **sem a linha `build: .`**.
4. Em **Environment variables**, adicione `POSTGRES_PASSWORD` e `ADMIN_TOKEN` (e as outras se quiser).
5. **Deploy the stack**.

### Opção B — repositório Git
Suba esta pasta num repositório (pode ser privado) e use **Stacks → Add stack → Repository**.
O Portainer faz o build usando o `build: .` do compose. Cadastre as variáveis na mesma tela.

### Opção C — upload do build pelo Portainer
**Images → Build a new image → Upload**: envie um `.tar` desta pasta
(`tar -cf pfs.tar Dockerfile requirements.txt app index.html assets`), nome `penapolis-fight-show:latest`.
Depois siga os passos 3–5 da Opção A.

### Atualizar a página depois
Refaça o build da imagem e, na stack, clique em **Update the stack** (marque *Re-pull image* só se
a imagem vier de um registry). Os votos ficam no volume `pfs_pgdata` e não são perdidos.

## Cloudflare Tunnel
A app entra na rede externa `apps-network` (a mesma do `cloudflared`). No túnel, o Public Hostname fica:
**Type** `HTTP` · **URL** `penapolis-fight-show:8000`.
O Postgres fica só na rede interna da stack.

## Recomendações para produção
- Coloque atrás de um proxy com HTTPS (Nginx Proxy Manager, Traefik ou Caddy) apontando para `APP_PORT`.
- Não publique a porta do Postgres: no compose ele só é acessível pela rede interna da stack.
- Backup do banco: `docker exec penapolis-fight-show-db pg_dump -U pfs pfs > backup.sql`
- Zerar os votos (ex.: depois dos testes): `docker exec -it penapolis-fight-show-db psql -U pfs -d pfs -c "TRUNCATE ingresso RESTART IDENTITY;"`

## Rodar localmente
```bash
cp .env.example .env   # ajuste a senha
docker compose up -d --build
# http://localhost:8080
```
Abrir o `index.html` direto do disco também funciona, em modo demonstração (votos só no navegador).
