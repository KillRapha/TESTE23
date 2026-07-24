# Contribuição

1. Crie uma branch curta e descritiva.
2. Não altere um layout oficial sem arquivo de regressão anonimizado.
3. Execute os testes do backend e as verificações do frontend.
4. Não inclua `.env`, URLs do Neon, tokens ou arquivos reais.
5. Mantenha regras de negócio fora das rotas HTTP.
6. Adicione migração Alembic para qualquer mudança persistente.
7. Atualize a documentação quando alterar comportamento visível.

Commits sugeridos:

```text
feat: adiciona parser do layout 120
fix: preserva zeros à esquerda no campo codigo
refactor: separa validação decimal do conversor
chore: atualiza dependencias do frontend
```
