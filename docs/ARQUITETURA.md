# Arquitetura do PlanilhaFlow

## Objetivos

O sistema separa claramente interface, regras de negócio, persistência e infraestrutura para permitir mudanças de layout sem criar um conversor novo para cada código.

Princípios aplicados:

- regras de conversão independentes do FastAPI;
- casos de uso independentes das rotas HTTP;
- persistência atrás de repositórios;
- armazenamento de arquivos atrás de uma interface;
- configurações externas por variáveis de ambiente;
- dados históricos imutáveis por snapshot do layout;
- frontend sem senha ou token permanente no JavaScript.

## Fluxo de autenticação

1. A tela de login envia usuário e senha a um Route Handler do Next.js.
2. O Route Handler chama o FastAPI.
3. O FastAPI valida o hash Argon2 e devolve um JWT de sessão.
4. O Next.js armazena o JWT em cookie `HttpOnly`, `SameSite=Lax` e `Secure` em produção.
5. Chamadas leves passam pelo BFF `/api/backend/...`.
6. Para upload ou download, o BFF troca a sessão por um token de uso direto com duração curta.
7. O navegador mantém esse token somente em memória durante a operação.

Essa divisão evita expor o token de sessão ao código do navegador e evita transferir arquivos grandes duas vezes pelo frontend.

## Camadas do backend

### `api`

Responsável apenas por HTTP: parâmetros, autenticação, status e resposta.

### `services`

Orquestra os casos de uso: prévia, importação, histórico, layouts e dashboard.

### `domain`

Contém enums, dataclasses e contratos sem dependência de FastAPI ou SQLAlchemy.

### `db`

Modelos e repositórios SQLAlchemy. As rotas não manipulam queries diretamente.

### `infrastructure`

Implementações concretas:

- parser de largura fixa;
- parser por múltiplos espaços;
- parser delimitado;
- detecção de codificação;
- transformação e validação;
- escrita de CSV;
- armazenamento local ou S3 compatível.

## Pipeline de conversão

```text
Upload
  → validação de nome, extensão e tamanho
  → cópia para arquivo temporário
  → detecção da codificação
  → remoção de cabeçalho/rodapé
  → parser selecionado pelo layout
  → extração dos campos
  → transformações
  → coerção de tipos
  → validações
  → deduplicação
  → CSV de válidos
  → CSV de ocorrências
  → armazenamento
  → persistência do resumo
  → ZIP do lote
```

Cada arquivo falha de forma isolada. Uma falha em um arquivo não impede o processamento dos outros arquivos do lote.

## Modelo de dados

### `layouts`

Definição atual de cada código, incluindo versão, parser e opções de saída.

### `layout_fields`

Colunas de saída e mapeamento de origem.

### `import_batches`

Resumo de cada lote. Armazena código, nome, versão e o `layout_snapshot` completo usado no momento do processamento.

### `import_files`

Resumo por arquivo, checksum, codificação, totais e chaves de armazenamento.

### `import_issues`

Ocorrências por linha e campo, limitadas por configuração para proteger o banco.

## Consistência histórica

Editar um layout incrementa sua versão. O registro da importação guarda:

- código;
- nome;
- versão;
- snapshot completo do layout;
- resumo por arquivo;
- ocorrências.

Assim, uma mudança posterior no layout não altera a evidência de como um arquivo antigo foi processado.

## Escalabilidade

O MVP processa cada lote durante a requisição, adequado para arquivos internos pequenos e médios. A separação em serviços permite adicionar posteriormente:

- fila com Celery, Dramatiq ou serviço gerenciado;
- workers independentes;
- processamento assíncrono com polling;
- notificações;
- retenção automática de artefatos;
- detecção automática do layout.

A API é stateless em relação à sessão. O único estado local no desenvolvimento é SQLite/arquivos; produção usa Neon e S3 compatível.
