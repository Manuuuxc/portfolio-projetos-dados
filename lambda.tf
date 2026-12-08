resource "aws_iam_role" "lambda" {
  name = "${var.project_name}-lambda"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_cloudwatch_log_group" "upload" {
  name              = "/aws/lambda/${var.project_name}-upload"
  retention_in_days = 14
}

resource "aws_iam_role_policy" "lambda" {
  name = "upload-and-log"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = ["${aws_s3_bucket.raw.arn}/${local.raw_prefix}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = ["${aws_cloudwatch_log_group.upload.arn}:*"]
      }
    ]
  })
}

data "archive_file" "upload" {
  type        = "zip"
  source_file = "${path.module}/lambda/upload.py"
  output_path = "${path.module}/lambda-upload.zip"
}

resource "aws_lambda_function" "upload" {
  function_name    = "${var.project_name}-upload"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "upload.lambda_handler"
  filename         = data.archive_file.upload.output_path
  source_code_hash = data.archive_file.upload.output_base64sha256
  timeout          = 10

  environment {
    variables = {
      RAW_BUCKET = aws_s3_bucket.raw.bucket
      RAW_PREFIX = local.raw_prefix
    }
  }

  depends_on = [
    aws_iam_role_policy.lambda,
    aws_s3_bucket_public_access_block.raw,
    aws_s3_bucket_versioning.raw,
    aws_s3_bucket_server_side_encryption_configuration.raw,
  ]
}
