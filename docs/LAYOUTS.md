# Guia de layouts

## Tipos de leitura

### Largura fixa (`fixed_width`)

Use quando o documento define posições exatas.

```text
000000123456FILTRO DE OLEO                         000000145,9098765432S
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
1          12 13                                  52          64 ...
```

- `start_position` começa em `1`.
- `end_position` é inclusivo.
- Espaços fazem parte da largura e são removidos apenas pelas transformações configuradas.

### Múltiplos espaços (`multi_space`)

Use quando as colunas são separadas por pelo menos dois espaços.

```text
ABC-001  FILTRO DE OLEO  15  49,90  MOTOR
```

Uma descrição pode conter espaços simples. O `source_index` começa em `0`.

A opção `parser_options.min_spaces` controla a quantidade mínima usada na separação.

### Delimitador (`delimiter`)

Use para `;`, `|`, tabulação ou outro caractere.

O `source_index` começa em `0`. Opções avançadas aceitas:

```json
{
  "quotechar": "\"",
  "escapechar": "\\"
}
```

## Origens de campo

- `position`: recorte da linha por posição.
- `index`: item produzido pelo parser.
- `fixed`: valor constante inserido em todas as linhas.

## Tipos de dados

- `text`: preserva texto após transformações.
- `integer`: remove separador de milhares e exige número inteiro.
- `decimal`: converte o separador de entrada e renderiza a escala configurada.
- `date`: usa formatos Python, por exemplo `%d/%m/%Y` para entrada e `%Y-%m-%d` para saída.
- `boolean`: compara listas de valores verdadeiros e falsos.

## Transformações disponíveis

As transformações são executadas na ordem cadastrada:

- `strip`
- `upper`
- `lower`
- `title`
- `collapse_spaces`
- `remove_accents`
- `digits_only`
- `alphanumeric_only`
- `remove_leading_zeros`
- `replace:antigo:novo`
- `prefix:texto`
- `suffix:texto`
- `truncate:20`
- `default:VALOR`

## Regras de validação

As regras são um objeto JSON.

### Expressão regular

```json
{
  "regex": "^[A-Z0-9._/-]+$"
}
```

### Tamanho mínimo

```json
{
  "min_length": 3
}
```

### Valores permitidos

```json
{
  "allowed_values": ["ATIVO", "INATIVO"]
}
```

### Mapeamento de valores

```json
{
  "value_map": {
    "A": "ATIVO",
    "I": "INATIVO"
  }
}
```

### Booleano personalizado

```json
{
  "true_values": ["S", "SIM", "1"],
  "false_values": ["N", "NAO", "NÃO", "0"],
  "true_output": "1",
  "false_output": "0"
}
```

As regras podem ser combinadas no mesmo objeto.

## Deduplicação

`deduplicate_by` recebe nomes exatos das colunas de saída:

```json
{
  "deduplicate_by": ["CODIGO", "FILIAL"]
}
```

A primeira ocorrência válida é mantida. As seguintes entram no relatório como aviso e não são gravadas no CSV.

Evite deduplicar por campos opcionais que podem ficar vazios, pois várias linhas vazias formariam a mesma chave.

## Processo seguro para ajustar um layout real

1. Faça uma cópia do layout atual pela interface.
2. Use um código de teste, como `100_TESTE`.
3. Separe arquivos representativos, incluindo casos problemáticos.
4. Ajuste posições ou índices.
5. Gere a prévia.
6. Compare cada coluna com o arquivo original.
7. Teste acentos, zeros à esquerda, números, datas e linhas incompletas.
8. Execute uma importação e confira CSV, erros e resumo.
9. Somente depois aplique a alteração ao layout oficial.

## Adicionar um seed

Crie um JSON em `backend/app/seeds/layouts/`. O comando de seed só cria códigos inexistentes; ele não sobrescreve layouts já cadastrados.

```bash
python -m app.scripts.seed_layouts
```
