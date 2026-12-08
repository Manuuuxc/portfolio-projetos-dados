variable "aws_region" {
  description = "Região em que os recursos serão criados."
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Prefixo dos recursos desta implantação."
  type        = string
  default     = "portfolio-ingestao-aws"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,23}$", var.project_name))
    error_message = "Use de 3 a 24 caracteres: letras minúsculas, números e hífens, começando com letra."
  }
}

locals {
  raw_prefix = "raw/vendas"
}
