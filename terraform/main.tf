terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" { region = var.aws_region }

data "aws_availability_zones" "available" { state = "available" }

resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = "${var.resource_prefix}-vpc" }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = cidrsubnet(var.vpc_cidr, 4, 0)
  availability_zone       = var.availability_zone
  map_public_ip_on_launch = true
  tags                    = { Name = "${var.resource_prefix}-public" }
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(var.vpc_cidr, 4, 1)
  availability_zone = var.availability_zone
  tags              = { Name = "${var.resource_prefix}-private" }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id
  tags   = { Name = "${var.resource_prefix}-igw" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }
  tags = { Name = "${var.resource_prefix}-public-rt" }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

resource "aws_eip" "nat" {
  domain = "vpc"
  tags   = { Name = "${var.resource_prefix}-nat-ip" }
}

resource "aws_nat_gateway" "private" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public.id
  depends_on    = [aws_internet_gateway.main]
  tags          = { Name = "${var.resource_prefix}-nat" }
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.private.id
  }
  tags = { Name = "${var.resource_prefix}-private-rt" }
}

resource "aws_route_table_association" "private" {
  subnet_id      = aws_subnet.private.id
  route_table_id = aws_route_table.private.id
}

resource "aws_security_group" "k3s" {
  name   = "${var.resource_prefix}-k3s-sg"
  vpc_id = aws_vpc.main.id
  tags   = { Name = "${var.resource_prefix}-k3s-sg" }
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.k3s.id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "https" {
  security_group_id = aws_security_group.k3s.id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "internal_tcp" {
  security_group_id = aws_security_group.k3s.id
  cidr_ipv4         = var.vpc_cidr
  from_port         = 1
  to_port           = 65535
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "internal_udp" {
  security_group_id = aws_security_group.k3s.id
  cidr_ipv4         = var.vpc_cidr
  from_port         = 1
  to_port           = 65535
  ip_protocol       = "udp"
}

resource "aws_vpc_security_group_egress_rule" "outbound" {
  security_group_id = aws_security_group.k3s.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.k3s.id]
  iam_instance_profile   = var.instance_profile
  metadata_options { http_tokens = "required" }
  user_data = templatefile("${path.module}/cloud-init/server.sh.tftpl", {
    region          = var.aws_region
    token_parameter = "/${var.resource_prefix}/k3s-token"
  })
  root_block_device {
    volume_size = 30
    volume_type = "gp3"
  }
  tags       = { Name = "${var.resource_prefix}-k3s-server" }
  depends_on = [aws_route_table_association.public]
}

resource "aws_instance" "agent" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.private.id
  vpc_security_group_ids = [aws_security_group.k3s.id]
  iam_instance_profile   = var.instance_profile
  metadata_options { http_tokens = "required" }
  user_data = templatefile("${path.module}/cloud-init/agent.sh.tftpl", {
    region            = var.aws_region
    token_parameter   = "/${var.resource_prefix}/k3s-token"
    server_private_ip = aws_instance.server.private_ip
  })
  root_block_device {
    volume_size = 30
    volume_type = "gp3"
  }
  tags       = { Name = "${var.resource_prefix}-k3s-agent" }
  depends_on = [aws_route_table_association.private]
}

resource "aws_s3_bucket" "backups" {
  bucket = "${var.resource_prefix}-backups"
  tags   = { Name = "${var.resource_prefix}-backups" }
}

resource "aws_s3_bucket_lifecycle_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id
  rule {
    id     = "expire-backups"
    status = "Enabled"
    filter { prefix = "mysql/" }
    expiration { days = var.backup_retention_days }
  }
}

resource "aws_s3_bucket_public_access_block" "backups" {
  bucket                  = aws_s3_bucket.backups.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_ssm_parameter" "app_secret_placeholder" {
  name  = "/${var.resource_prefix}/app-secret-key"
  type  = "SecureString"
  value = "REPLACE_OUTSIDE_TERRAFORM"
  lifecycle { ignore_changes = [value] }
  tags = { Name = "${var.resource_prefix}-app-secret-key" }
}

resource "aws_ecr_repository" "app" {
  name                 = "${var.resource_prefix}-app"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
}
