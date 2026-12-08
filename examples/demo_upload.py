"""Demo for your own deployed stack; never prints a password or token."""

import argparse
import getpass
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def output(name):
    return subprocess.run(
        ["terraform", "output", "-raw", name], check=True, capture_output=True, text=True
    ).stdout.strip()


def send(url, csv_data, token=None):
    headers = {"Content-Type": "text/csv"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(url, data=csv_data, headers=headers, method="POST"), timeout=30) as response:
            return response.status, response.read().decode()
    except HTTPError as exc:
        return exc.code, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--csv", type=Path, default=Path(__file__).with_name("vendas.csv"))
    args = parser.parse_args()
    url = output("upload_url")
    parts = urlsplit(url)
    if parts.scheme != "https" or not (parts.hostname or "").endswith(
        f".execute-api.{args.region}.amazonaws.com"
    ) or parts.path != "/upload":
        raise SystemExit("A saída upload_url não corresponde ao endpoint AWS esperado.")
    csv_data = args.csv.read_bytes()
    status, _ = send(url, csv_data)
    print(f"Sem autenticação: HTTP {status}")
    if status != 401:
        raise SystemExit("A API não respondeu como esperado. Verifique a implantação.")

    import boto3
    from botocore.exceptions import BotoCoreError, ClientError

    client = boto3.client("cognito-idp", region_name=args.region)
    email = input("Usuário Cognito: ").strip()
    password = getpass.getpass("Senha: ")
    try:
        result = client.initiate_auth(
            ClientId=output("cognito_client_id"),
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": email, "PASSWORD": password},
        )
    except (BotoCoreError, ClientError):
        raise SystemExit("Falha na autenticação. Confira a região, o usuário e a senha.") from None
    token = result.get("AuthenticationResult", {}).get("IdToken")
    if not token:
        raise SystemExit("O Cognito pediu uma etapa adicional. Resolva-a antes de repetir o teste.")
    status, body = send(url, csv_data, token)
    print(f"Com autenticação: HTTP {status}")
    if status != 201:
        raise SystemExit("O CSV não foi aceito.")
    print(body)


if __name__ == "__main__":
    main()
