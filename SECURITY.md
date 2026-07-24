# Política de segurança

Não abra issue pública contendo senha, token, URL de banco, arquivo real ou dado pessoal.

Para uma instalação interna, reporte o problema ao responsável técnico e troque imediatamente credenciais potencialmente expostas.

Itens que exigem resposta imediata:

- acesso sem autenticação;
- download de artefato de outro ambiente;
- exposição de segredo em log ou bundle do frontend;
- path traversal;
- execução de fórmula não neutralizada;
- bypass de limite de upload;
- vazamento da conexão Neon ou credenciais S3.
