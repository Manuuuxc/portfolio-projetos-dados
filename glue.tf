data "aws_partition" "current" {}

resource "aws_iam_role" "glue" {
  name = "${var.project_name}-glue"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "glue.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "glue" {
  role       = aws_iam_role.glue.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_iam_role_policy" "glue_raw" {
  name = "read-raw"
  role = aws_iam_role.glue.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetBucketLocation"]
        Resource = [aws_s3_bucket.raw.arn]
      },
      {
        Effect    = "Allow"
        Action    = ["s3:ListBucket"]
        Resource  = [aws_s3_bucket.raw.arn]
        Condition = { StringLike = { "s3:prefix" = ["${local.raw_prefix}", "${local.raw_prefix}/*"] } }
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = ["${aws_s3_bucket.raw.arn}/${local.raw_prefix}/*"]
      }
    ]
  })
}

resource "aws_glue_catalog_database" "sales" {
  name = "${replace(var.project_name, "-", "_")}_vendas"
}

resource "aws_glue_crawler" "sales" {
  name          = "${var.project_name}-crawler"
  database_name = aws_glue_catalog_database.sales.name
  role          = aws_iam_role.glue.arn

  s3_target {
    path = "s3://${aws_s3_bucket.raw.bucket}/${local.raw_prefix}/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }

  depends_on = [aws_iam_role_policy_attachment.glue, aws_iam_role_policy.glue_raw]
}
