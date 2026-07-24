# Deploy com Vercel, FastAPI e Neon

## Visão geral

- Frontend Next.js: Vercel.
- Backend FastAPI: serviço de container, como Render, Railway, Fly.io ou infraestrutura própria.
- Banco PostgreSQL: Neon.
- Arquivos: S3, Cloudflare R2 ou serviço compatível.

## 1. Preparar o Neon

Crie o projeto e guarde:

- URL pooled para `DATABASE_URL`;
- URL direta para `MIGRATION_DATABASE_URL`.

No ambiente do backend:

```env
ENVIRONMENT=production
DATABASE_URL=postgresql+psycopg://...-pooler.../neondb?sslmode=require
MIGRATION_DATABASE_URL=postgresql+psycopg://.../neondb?sslmode=require
AUTO_CREATE_TABLES=false
AUTO_SEED_LAYOUTS=false
```

Execute uma vez no processo de release:

```bash
alembic upgrade head
python -m app.scripts.seed_layouts
```

O `docker-entrypoint.sh` aceita:

```env
RUN_MIGRATIONS=true
RUN_SEED=true
```

Em ambientes com múltiplas réplicas, execute migração/seed em apenas uma tarefa de release, não em todas as réplicas.

## 2. Preparar o armazenamento

Configure um bucket privado S3 compatível:

```env
STORAGE_BACKEND=s3
S3_BUCKET=planilhaflow
S3_ENDPOINT_URL=https://endpoint-do-provedor
S3_REGION=auto
S3_ACCESS_KEY_ID=...
S3_SECRET_ACCESS_KEY=...
RETAIN_ORIGINAL_FILES=true
```

O backend entrega os arquivos somente por rotas autenticadas; o bucket não precisa ser público.

## 3. Configurar segurança do backend

```env
APP_USERNAME=usuario_interno
APP_PASSWORD_HASH=$argon2id$...
JWT_SECRET=segredo-longo-e-aleatorio
ACCESS_TOKEN_MINUTES=480
DIRECT_TOKEN_MINUTES=5
MAX_UPLOAD_SIZE_MB=50
MAX_FILES_PER_BATCH=20
MAX_ISSUES_PER_FILE=500
```

Gere o hash e o segredo localmente:

```bash
python -m app.scripts.create_password_hash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## 4. Publicar o backend

Use `backend/Dockerfile`. O comando padrão já executa:

```text
uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
```

Configure o health check para:

```text
/api/v1/health/ready
```

Depois do primeiro deploy, anote a URL HTTPS pública, por exemplo:

```text
https://api-planilhaflow.exemplo.com
```

Configure o CORS com o domínio do Vercel:

```env
CORS_ORIGINS=https://planilhaflow.vercel.app
```

Para domínio próprio e preview autorizado, informe os valores separados por vírgula.

## 5. Publicar o frontend na Vercel

Crie um projeto apontando o diretório raiz para `frontend`.

Variáveis:

```env
BACKEND_URL=https://api-planilhaflow.exemplo.com
NEXT_PUBLIC_BACKEND_URL=https://api-planilhaflow.exemplo.com
SESSION_COOKIE_NAME=planilhaflow_session
```

- `BACKEND_URL` é usada somente no servidor Next.js.
- `NEXT_PUBLIC_BACKEND_URL` é incorporada ao frontend e usada no upload/download direto.

Faça o deploy e depois atualize `CORS_ORIGINS` no backend com o domínio definitivo.

## 6. Checklist pós-deploy

- `/api/v1/health/live` retorna `ok`.
- `/api/v1/health/ready` acessa o Neon.
- Login funciona apenas com a nova senha.
- Cookie aparece como HttpOnly e Secure.
- Preview funciona com um arquivo de teste.
- Importação grava o histórico no Neon.
- ZIP é salvo e baixado do bucket.
- Layout pode ser editado e a versão aumenta.
- Logs não exibem senha, JWT ou URL completa do banco.
- Bucket permanece privado.
- `.env` não está no repositório.

## Rollback

- Frontend: promova um deployment anterior na Vercel.
- Backend: publique a imagem anterior.
- Banco: migrações destrutivas devem ter plano próprio de rollback e backup. A migração inicial deste projeto é aditiva.
- Layout: duplique a configuração antes de alterações grandes; o snapshot histórico preserva importações antigas, mas não reverte automaticamente o layout atual.
