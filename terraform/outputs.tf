output "vpc_id" { value = aws_vpc.main.id }
output "public_subnet_id" { value = aws_subnet.public.id }
output "private_subnet_id" { value = aws_subnet.private.id }
output "backup_bucket" { value = aws_s3_bucket.backups.bucket }
output "ecr_repository_url" { value = aws_ecr_repository.app.repository_url }
output "server_public_ip" { value = aws_instance.server.public_ip }
output "server_private_ip" { value = aws_instance.server.private_ip }
output "agent_private_ip" { value = aws_instance.agent.private_ip }
