output "upload_url" {
  value = "${aws_apigatewayv2_api.upload.api_endpoint}/upload"
}
output "cognito_user_pool_id" {
  value = aws_cognito_user_pool.users.id
}
output "cognito_client_id" {
  value = aws_cognito_user_pool_client.demo.id
}
output "raw_bucket" {
  value = aws_s3_bucket.raw.bucket
}
output "glue_crawler_name" {
  value = aws_glue_crawler.sales.name
}
output "glue_database_name" {
  value = aws_glue_catalog_database.sales.name
}
