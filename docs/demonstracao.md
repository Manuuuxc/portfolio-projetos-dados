# Como reproduzir a demonstração

## 1. Verificar localmente

Requisitos: Terraform 1.6 ou superior e Python 3.10 ou superior. Execute os comandos na raiz do repositório:

```sh
python -m unittest discover -s tests -v
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

Os testes do Python simulam a chamada ao S3. Não há necessidade de conta AWS para rodar a validação local, mas o Terraform precisa baixar os provedores na primeira inicialização.

## 2. Provisionar em uma conta de teste

Esta etapa é opcional e **pode gerar cobrança**. Use uma conta ou ambiente de teste autorizado e configure credenciais AWS temporárias pelo fluxo normal da sua conta, sem gravá-las nos arquivos do projeto. Se o ambiente ainda não tiver sido inicializado para uso normal, rode `terraform init`.

```sh
terraform plan -out=terraform.tfplan
terraform apply terraform.tfplan
terraform output
```

Revise o plano antes de aplicar. A região padrão é `us-east-2`. Se mudar a região, use a mesma região nos comandos AWS e no script. Não publique o plano, o estado do Terraform nem as saídas da sua conta.

## 3. Testar a API e conferir os dados

1. No console do Cognito, crie um usuário de teste no pool indicado por `terraform output -raw cognito_user_pool_id`. Configure uma senha permanente usando um fluxo seguro da sua conta. O cadastro público está desativado.
2. Instale o SDK Python no seu ambiente virtual com `python -m pip install boto3`.
3. Na raiz do repositório, rode `python examples/demo_upload.py`. O script lê a URL e o ID do cliente do Terraform, verifica se o acesso sem autenticação retorna `401` e envia o CSV de exemplo após solicitar as credenciais do Cognito. A senha e o token não aparecem na saída. O upload autenticado deve retornar `201`.
4. No S3, abra o bucket apontado por `terraform output -raw raw_bucket`. Confira o objeto indicado no retorno do upload, em `raw/vendas/AAAA/MM/DD/`.
5. No AWS Glue, execute manualmente o crawler apontado por `terraform output -raw glue_crawler_name`. Após sucesso, confira as colunas `produto`, `quantidade` e `valor` no banco indicado por `terraform output -raw glue_database_name`. O Glue pode incluir colunas adicionais de partição.

## 4. Encerrar o ambiente de teste

Preserve qualquer dado necessário antes de remover recursos. Revise `terraform plan -destroy` usando o estado exclusivo desta implantação. O S3 tem versionamento e o Terraform não força a exclusão do bucket. Se ele estiver ocupado, remova apenas as versões e os marcadores de exclusão dos objetos de teste desse bucket antes de concluir a limpeza. Confira no console se não sobraram recursos da demonstração.

## Referências

- [Autorizador JWT do API Gateway no Terraform Registry](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/apigatewayv2_authorizer)
- [AWS Glue Crawler no Terraform Registry](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/glue_crawler)
