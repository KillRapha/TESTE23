# Estratégia de testes

## Backend

Os testes ficam em `backend/tests`.

### Unitários

Validam componentes isolados:

- transformações de texto;
- conversão decimal brasileira;
- campos obrigatórios;
- tipos inválidos;
- proteção de fórmulas em CSV;
- hash Argon2;
- emissão e leitura de JWT.

### Integração

Usam uma aplicação FastAPI real com SQLite temporário:

- saúde da API;
- login correto e incorreto;
- seed dos layouts;
- prévia com erros e duplicidades;
- importação de múltiplos arquivos;
- snapshot do layout;
- persistência do histórico;
- download e conteúdo do ZIP;
- incremento de versão ao editar layout.

Execute:

```bash
cd backend
pytest
```

Com cobertura:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=html
```

## Frontend

Verificações obrigatórias:

```bash
cd frontend
npm run lint
npm run type-check
npm run build
```

Antes de publicar, valide manualmente:

- login e expiração da sessão;
- navegação por teclado;
- layout em 360 px, 768 px e desktop;
- upload por clique e arrastar/soltar;
- arquivo com extensão inválida;
- lote com mais de um arquivo;
- prévia sem registros válidos;
- download do ZIP, CSV e relatório;
- filtros do histórico;
- criação, edição, duplicação e desativação de layout;
- indisponibilidade do backend;
- mensagens de erro do Neon ou do armazenamento.

## Testes com layout real

Para cada layout oficial, mantenha um conjunto mínimo anonimizado:

- arquivo totalmente válido;
- campo obrigatório vazio;
- número inválido;
- data inválida;
- linha curta;
- linha longa;
- acentos e caracteres Windows-1252;
- registro duplicado;
- cabeçalho e rodapé;
- zeros à esquerda;
- texto começando com `=`, `+`, `-` ou `@`.

Nunca coloque dados pessoais, senhas ou arquivos sigilosos no repositório de testes.
