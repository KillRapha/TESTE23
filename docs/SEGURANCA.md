# Segurança e operação

## Controles implementados

- senha armazenada somente como hash Argon2;
- comparação de usuário em tempo constante;
- limite básico de tentativas de login;
- JWT com emissor, audiência, expiração, `nbf` e `jti`;
- cookie HttpOnly no frontend;
- token direto de curta duração para arquivos;
- CORS restrito por configuração;
- limites de quantidade e tamanho de upload;
- lista permitida de extensões;
- sanitização de nomes de arquivos;
- armazenamento com chaves internas, sem caminho fornecido pelo usuário;
- proteção contra path traversal no armazenamento local;
- proteção contra execução de fórmulas em células textuais;
- headers `nosniff`, política de referência e restrição de permissões;
- respostas da API com `Cache-Control: no-store`;
- mensagens internas ocultadas em falhas inesperadas;
- bucket privado em produção.

## Pontos operacionais

### Credencial única

Como existe um acesso compartilhado, não há atribuição individual de autoria. O histórico comprova data, layout e resultado, mas não identifica qual pessoa realizou a operação.

Troque a senha quando alguém deixar a equipe ou quando houver suspeita de compartilhamento indevido.

### Retenção

Defina uma política antes do deploy. Exemplo:

- originais: 90 dias;
- CSV e relatórios: 90 dias;
- resumos no Neon: período maior conforme necessidade de auditoria.

O MVP não elimina arquivos automaticamente. Configure ciclo de vida no bucket ou implemente uma tarefa de retenção.

### Backup

- habilite os recursos de recuperação do Neon;
- versione o código dos layouts iniciais;
- use versionamento ou retenção no bucket quando necessário;
- teste a restauração em ambiente separado.

### Dados sensíveis

Não envie arquivos reais para ambiente local compartilhado ou bucket público. Avalie LGPD, contratos e política interna antes de reter originais e valores de linha nos relatórios de erro.

### Rate limit distribuído

O limitador de login do MVP é em memória. Em múltiplas réplicas, use Redis, gateway ou WAF para um limite global.
