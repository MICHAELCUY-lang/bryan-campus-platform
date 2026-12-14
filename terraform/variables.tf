variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "resource_prefix" {
  type    = string
  default = "dv-mandey-michaelbrya-1364"
}

variable "vpc_cidr" {
  type    = string
  default = "10.137.0.0/16"
}

variable "availability_zone" {
  type    = string
  default = "us-east-1a"
}

variable "instance_type" {
  type    = string
  default = "t3.medium"
}

variable "backup_retention_days" {
  type    = number
  default = 30
}

variable "instance_profile" {
  type    = string
  default = "LabInstanceProfile"
}
