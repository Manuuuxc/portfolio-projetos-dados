# Pipeline de ingestão e catalogação de dados na AWS

Projeto acadêmico em equipe desenvolvido na **Universidade Federal do Piauí (UFPI)**. O pipeline recebe arquivos CSV de vendas por uma API autenticada, preserva os originais no Amazon S3 e registra a estrutura dos dados no AWS Glue Data Catalog. A infraestrutura foi definida com **Terraform** e a função de ingestão foi escrita em **Python**.

> **Versão de portfólio:** esta implementação foi reconstruída a partir da arquitetura e das evidências do Trabalho 3. Usa dados fictícios e não inclui os arquivos da conta AWS utilizada na UFPI.

## Arquitetura

```mermaid
graph TD
    cliente["Cliente"]
    cognito["Amazon Cognito"]
    api["Amazon API Gateway"]
    lambda["AWS Lambda · Python"]
    s3["Amazon S3 · Área RAW"]
    crawler["AWS Glue Crawler"]
    catalogo["AWS Glue Data Catalog"]

    cliente -->|"1. Solicita um token"| cognito
    cognito -->|"2. Emite o token JWT"| cliente
    cliente -->|"3. Envia o CSV com o token"| api
    api -->|"4. Valida o token e encaminha a requisição"| lambda
    lambda -->|"5. Grava o CSV original"| s3
    s3 -->|"6. O crawler lê os arquivos"| crawler
    crawler -->|"7. Registra tabela e colunas"| catalogo
```

O **Cognito** autentica o usuário e emite o token. O **API Gateway** valida esse token antes de encaminhar o upload à **Lambda**, que grava o CSV no **S3**. Quando executado, o **Glue Crawler** lê os arquivos para identificar as colunas e registra os metadados no **Data Catalog**, sem modificar os originais.

## Decisões de implementação

- **Infraestrutura como código:** Terraform para declarar, validar e provisionar os recursos da AWS.
- **Upload autenticado:** a rota de envio exige um token válido. A autenticação acontece antes da execução da Lambda.
- **Preservação dos arquivos:** área RAW no S3 com bloqueio de acesso público, versionamento e criptografia em repouso.
- **Separação entre dados e metadados:** o S3 armazena os arquivos; o Glue Data Catalog registra a estrutura encontrada pelo crawler.

## Como testar esta versão

```sh
python -m unittest discover -s tests -v
terraform init -backend=false
terraform validate
```

Os testes locais simulam o S3; eles não criam recursos. Para subir o pipeline em uma conta de teste, siga o [guia de demonstração](docs/demonstracao.md). O exemplo de entrada está em [`examples/vendas.csv`](examples/vendas.csv), o código de ingestão em [`lambda/upload.py`](lambda/upload.py) e os testes em [`tests/`](tests/).

## Resultados da demonstração original da UFPI

| Verificação | Resultado observado |
| --- | --- |
| `terraform validate` e `terraform plan` | Configuração válida e nenhuma alteração pendente no ambiente da demonstração. |
| Upload sem token | A API recusou a requisição com `HTTP 401 Unauthorized`. |
| Upload autenticado | Um CSV de teste foi armazenado na área RAW do S3. |
| Execução do Glue Crawler | A execução foi concluída com sucesso, e o catálogo registrou a tabela `vendas` com as colunas `produto`, `quantidade` e `valor`. |

**Exemplo de entrada (dados fictícios):**

```csv
produto,quantidade,valor
Caderno,3,12.50
Caneta,8,2.90
```

## Minha participação

**Emanuelly Conrado de Araújo.** Conduzi a demonstração prática do trabalho em equipe: apresentei a infraestrutura definida com Terraform e mostrei o fluxo da autenticação até a conferência do arquivo no S3 e da tabela no Glue Data Catalog.

## Escopo

Esta etapa cobre **ingestão, preservação dos originais e catalogação**. Limpeza de dados, transformação e dashboards não fazem parte desta implementação.
