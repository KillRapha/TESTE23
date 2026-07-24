# PlanilhaFlow

**Versão:** 1.0.0

Sistema interno para converter arquivos TXT, CSV ou DAT em CSV validado conforme layouts configuráveis, como `100`, `110` e futuros padrões da empresa.

O projeto foi estruturado como um monorepo com:

- **Frontend:** Next.js + React + TypeScript, preparado para Vercel.
- **Backend:** FastAPI + Python, responsável pela autenticação, conversão e histórico.
- **Banco:** PostgreSQL no Neon em produção; SQLite pronto para testes locais.
- **Arquivos:** disco local no desenvolvimento e armazenamento S3 compatível em produção.
- **Autenticação:** um único acesso interno, sem hierarquia de usuários.

> Os layouts `100` e `110` incluídos são exemplos funcionais. Antes de usar dados reais, ajuste posições, campos e regras conforme os documentos oficiais da empresa.

## Funcionalidades entregues

- Login único com senha protegida por Argon2.
- Sessão em cookie HttpOnly e token temporário para uploads/downloads.
- Upload de até 20 arquivos por lote.
- Leitura por largura fixa, múltiplos espaços ou delimitador.
- Prévia antes de gravar a importação.
- Conversão, normalização e validação linha a linha.
- Tipos texto, inteiro, decimal, data e booleano.
- Valores fixos, padrões, transformações e regras configuráveis.
- Proteção contra fórmulas maliciosas em CSV.
- Remoção de duplicidades pelas colunas escolhidas.
- CSV somente com registros válidos.
- Relatório de erros por arquivo.
- Pacote ZIP com resultados, erros e resumo JSON.
- Dashboard com indicadores.
- Histórico pesquisável e detalhado.
- Snapshot completo do layout usado em cada lote para auditoria.
- Editor visual de layouts com incremento automático de versão.
- Layout responsivo para computador, tablet e celular.
- 29 testes automatizados do backend, com 83% de cobertura.
- Dockerfiles, Docker Compose e CI de referência.

## Estrutura

```text
planilhaflow/
├── backend/                  # FastAPI, domínio, conversão, banco e testes
│   ├── app/
│   │   ├── api/              # Rotas HTTP e dependências
│   │   ├── core/             # Configuração, segurança e exceções
│   │   ├── db/               # Modelos SQLAlchemy e repositórios
│   │   ├── domain/           # Entidades e contratos independentes
│   │   ├── infrastructure/   # Parsers, exportação e armazenamento
│   │   ├── schemas/          # Contratos Pydantic da API
│   │   ├── services/         # Casos de uso
│   │   └── seeds/            # Layouts iniciais 100 e 110
│   ├── alembic/              # Migrações do banco
│   ├── sample_data/          # Arquivos para teste
│   └── tests/                # Testes unitários e de integração
├── frontend/                 # Next.js, React e interface do usuário
│   └── src/
│       ├── app/              # Páginas, BFF e proteção de rotas
│       ├── components/       # Componentes reutilizáveis
│       ├── lib/              # Cliente HTTP e utilitários
│       └── types/            # Tipos da API
├── docs/                     # Arquitetura, layouts, testes e deploy
├── scripts/                  # Instalação e execução em Windows/macOS/Linux
├── docker-compose.yml
└── Makefile
```

## Pré-requisitos

Instale:

- Python 3.12 ou 3.13.
- Node.js 20.9 ou superior.
- npm 10 ou superior.

O Neon não é necessário no primeiro teste. O modo local utiliza SQLite automaticamente.

## Inicialização rápida no Windows

Abra o PowerShell dentro da pasta do projeto:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

Depois abra **dois terminais**.

Terminal 1:

```powershell
.\scripts\dev-backend.ps1
```

Terminal 2:

```powershell
.\scripts\dev-frontend.ps1
```

Acesse:

```text
http://localhost:3000
```

Credencial de teste:

```text
Usuário: admin
Senha: Teste@123
```

## Inicialização rápida no macOS ou Linux

```bash
./scripts/setup.sh
```

Depois, em dois terminais:

```bash
./scripts/dev-backend.sh
```

```bash
./scripts/dev-frontend.sh
```

Acesse `http://localhost:3000` com `admin / Teste@123`.

## Inicialização manual

### Backend

```bash
cd backend
python -m venv .venv
```

Ativação no Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Ativação no macOS/Linux:

```bash
source .venv/bin/activate
```

Instale e execute:

```bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cp .env.example .env            # Windows: copy .env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

Em desenvolvimento, as tabelas e os layouts iniciais são criados automaticamente. A documentação da API fica em `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # Windows: copy .env.local.example .env.local
npm run dev
```

## Primeiro teste funcional

1. Entre com a credencial de teste.
2. Abra **Nova importação**.
3. Selecione o layout `100`.
4. Envie `backend/sample_data/layout-100-com-erros.txt`.
5. Clique em **Gerar prévia**.
6. Confira as linhas válidas, os erros e a duplicidade.
7. Clique em **Processar arquivo**.
8. Baixe o ZIP ou abra o detalhe pelo histórico.
9. Repita com o layout `110` e `layout-110-valido.txt`.

## Configuração do Neon

No painel do Neon, copie duas strings de conexão:

- **Pooled connection:** usada pela aplicação durante o funcionamento.
- **Direct connection:** usada pelo Alembic para migrações.

Edite `backend/.env` (ou copie `backend/.env.production.example` como referência):

```env
ENVIRONMENT=development
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST-POOLER/neondb?sslmode=require
MIGRATION_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST-DIRETO/neondb?sslmode=require
AUTO_CREATE_TABLES=false
AUTO_SEED_LAYOUTS=false
```

Crie o schema e os layouts iniciais:

```bash
cd backend
alembic upgrade head
python -m app.scripts.seed_layouts
```

A aplicação também aceita URLs iniciadas por `postgres://` ou `postgresql://`; o driver Psycopg é acrescentado automaticamente.

## Trocar o usuário e a senha

Gere um hash Argon2:

```bash
cd backend
python -m app.scripts.create_password_hash
```

Informe a nova senha quando solicitado e copie o hash para:

```env
APP_USERNAME=seu_usuario
APP_PASSWORD_HASH=$argon2id$...
```

Gere também um segredo JWT forte:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

E configure:

```env
JWT_SECRET=resultado_gerado
```

Nunca envie `.env`, senha ou URL do Neon para o Git.

## Alterar os layouts

A forma recomendada é abrir **Layouts** na interface:

- largura fixa: posições começam em `1` e o fim é inclusivo;
- múltiplos espaços: índices começam em `0`;
- delimitador: índices também começam em `0`;
- valor constante: não depende de uma coluna do arquivo;
- deduplicação: use os nomes exatos das colunas de saída.

Também é possível alterar os seeds em:

```text
backend/app/seeds/layouts/layout-100.json
backend/app/seeds/layouts/layout-110.json
```

Veja todas as regras em [docs/LAYOUTS.md](docs/LAYOUTS.md).

## Testes e verificações

Backend:

```bash
cd backend
pytest
python -m compileall -q app tests
ruff check .
```

Frontend:

```bash
cd frontend
npm run lint
npm run type-check
npm run build
```

Leia [docs/TESTES.md](docs/TESTES.md) antes de alterar o motor de conversão.

## Docker Compose

Com Docker Desktop instalado:

```bash
docker compose up --build
```

Acesse `http://localhost:3000`. Os dados locais ficam no volume `planilhaflow_data`.

Para encerrar:

```bash
docker compose down
```

## Deploy

A arquitetura de produção recomendada é:

```text
Vercel (Next.js)
        │
        ├── BFF e cookie HttpOnly
        │
        └── token temporário de upload/download
                    │
Container FastAPI (Render, Railway, Fly.io ou infraestrutura própria)
        ├── Neon PostgreSQL
        └── S3 / Cloudflare R2 / armazenamento compatível
```

O frontend é adequado para Vercel. O backend deve ser publicado como serviço Python/container separado para processar arquivos com previsibilidade. Em produção, o projeto exige armazenamento S3 compatível porque o disco local de várias plataformas é efêmero.

Passo a passo completo: [docs/DEPLOY.md](docs/DEPLOY.md).

## Documentação complementar

- [Arquitetura e decisões](docs/ARQUITETURA.md)
- [Criação e ajuste de layouts](docs/LAYOUTS.md)
- [Estratégia de testes](docs/TESTES.md)
- [Deploy com Neon e Vercel](docs/DEPLOY.md)
- [Segurança e operação](docs/SEGURANCA.md)
- [Registro de validação do pacote](docs/VALIDACAO.md)

## Limites atuais do MVP

- A autenticação é um único acesso interno, conforme solicitado.
- O processamento ocorre durante a requisição; lotes extremamente grandes podem exigir fila assíncrona em uma fase futura.
- A detecção automática do layout não está habilitada: o operador escolhe o layout antes do envio.
- Os layouts de exemplo precisam ser substituídos ou ajustados com amostras e especificações reais da empresa.
- Não existe edição manual de células na prévia; a correção deve ocorrer no TXT ou no layout.
