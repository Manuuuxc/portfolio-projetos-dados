"""Validate a sales CSV and store the original bytes in the raw zone."""

import base64
import binascii
import csv
import io
import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import uuid4

MAX_BYTES = 256 * 1024
FIELDS = ["produto", "quantidade", "valor"]
LOGGER = logging.getLogger(__name__)


def _decode(event):
    body = event.get("body")
    if not isinstance(body, str) or not body:
        raise ValueError("Envie um arquivo CSV no corpo da requisição.")
    if len(body) > 4 * ((MAX_BYTES + 2) // 3):
        raise OverflowError
    try:
        raw = base64.b64decode(body, validate=True) if event.get("isBase64Encoded") else body.encode("utf-8")
    except (binascii.Error, UnicodeError) as exc:
        raise ValueError("O corpo da requisição não pôde ser decodificado.") from exc
    if len(raw) > MAX_BYTES:
        raise OverflowError
    return raw


def _validate(raw):
    try:
        lines = io.StringIO(raw.decode("utf-8-sig"), newline="")
        reader = csv.reader(lines, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError("Cabeçalho esperado: produto,quantidade,valor.")
        count = 0
        for row in reader:
            if len(row) != 3 or not row[0].strip():
                raise ValueError("Cada linha deve ter produto, quantidade e valor.")
            amount = Decimal(row[2])
            if int(row[1]) <= 0 or not amount.is_finite() or amount < 0:
                raise ValueError("Use quantidade inteira positiva e valor não negativo.")
            count += 1
        if not count:
            raise ValueError("O CSV precisa ter pelo menos uma linha de dados.")
        return count
    except (UnicodeError, csv.Error, InvalidOperation) as exc:
        raise ValueError("CSV inválido. Use UTF-8, vírgulas e ponto decimal.") from exc


def _send_to_s3(bucket, key, raw):
    import boto3

    boto3.client("s3").put_object(
        Bucket=bucket,
        Key=key,
        Body=raw,
        ContentType="text/csv; charset=utf-8",
    )


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event, context):
    try:
        raw = _decode(event)
        count = _validate(raw)
    except OverflowError:
        return _response(413, {"message": "O limite desta demonstração é de 256 KiB."})
    except ValueError:
        return _response(400, {"message": "CSV inválido. Confira o cabeçalho e os tipos das colunas."})

    date = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    prefix = os.environ.get("RAW_PREFIX", "raw/vendas").strip("/")
    key = f"{prefix}/{date}/{uuid4().hex}.csv"
    try:
        _send_to_s3(os.environ["RAW_BUCKET"], key, raw)
    except Exception:
        LOGGER.exception("Não foi possível gravar o CSV na área RAW.")
        return _response(500, {"message": "Não foi possível armazenar o arquivo."})
    return _response(201, {"message": "CSV armazenado.", "key": key, "linhas": count})
