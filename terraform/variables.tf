variable "aws_region" { type = string, default = "us-east-1" }
variable "resource_prefix" { type = string }
variable "vpc_cidr" { type = string }
variable "availability_zone" { type = string, default = "us-east-1a" }
variable "instance_type" { type = string, default = "t3.micro" }
variable "ssh_cidr" { type = string }
variable "backup_retention_days" { type = number, default = 7 }
