# Registro de validação do pacote 1.0.0

Validações executadas antes da geração do ZIP:

- 29 testes automatizados do backend aprovados;
- autenticação, preview, importação em lote, histórico, snapshots e downloads exercitados pela API real de testes;
- conversores de largura fixa e múltiplos espaços exercitados com arquivos de exemplo;
- migração Alembic aplicada do zero em banco SQLite temporário;
- presença da coluna de auditoria `layout_snapshot` verificada após a migração;
- compilação de todos os módulos Python com `compileall`;
- cobertura automatizada de 82,66% do backend;
- testes específicos para UTF-8, Windows-1252, largura fixa, múltiplos espaços e delimitador;
- análise sintática dos 26 arquivos TypeScript/TSX;
- resolução dos imports internos `@/` do frontend;
- validação do JSON do `package.json`;
- verificação de variáveis CSS e balanceamento de blocos;
- limpeza de banco, arquivos processados, caches e segredos antes do empacotamento.

## Verificação obrigatória no computador de desenvolvimento

O ambiente usado para gerar o pacote não conseguiu baixar as dependências npm do registro. Por isso, a compilação completa do Next.js deve ser executada depois de `npm install`:

```bash
cd frontend
npm run lint
npm run type-check
npm run build
```

Não faça deploy enquanto esses três comandos não concluírem sem erros no seu ambiente.
