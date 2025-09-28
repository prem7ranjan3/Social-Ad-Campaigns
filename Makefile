# Development and production commands for Creative Automation Pipeline

.PHONY: help dev build test lint format clean deploy-local deploy-staging deploy-prod

# Default target
help:
	@echo "Creative Automation Pipeline - Available Commands:"
	@echo ""
	@echo "Development:"
	@echo "  make dev          - Start development environment"
	@echo "  make build        - Build Docker images"
	@echo "  make test         - Run all tests"
	@echo "  make lint         - Run code linting"
	@echo "  make format       - Format code with black"
	@echo "  make clean        - Clean up containers and images"
	@echo ""
	@echo "Deployment:"
	@echo "  make deploy-local - Deploy locally with Docker Compose"
	@echo "  make deploy-staging - Deploy to staging environment"
	@echo "  make deploy-prod  - Deploy to production environment"
	@echo ""
	@echo "Utilities:"
	@echo "  make logs         - View application logs"
	@echo "  make shell        - Access application shell"
	@echo "  make db-migrate   - Run database migrations"

# Development environment
dev: 
	@echo "Starting development environment..."
	docker-compose up --build

# Build Docker images
build:
	@echo "Building Docker images..."
	docker-compose build

# Run tests
test:
	@echo "Running tests..."
	docker-compose run --rm web python -m pytest tests/ -v --cov=app --cov-report=html

# Run integration tests
test-integration:
	@echo "Running integration tests..."
	docker-compose run --rm web python -m pytest tests/integration/ -v

# Run end-to-end tests
test-e2e:
	@echo "Running end-to-end tests..."
	docker-compose run --rm web python -m pytest tests/e2e/ -v

# Code linting
lint:
	@echo "Running code linting..."
	docker-compose run --rm web flake8 app/ tests/
	docker-compose run --rm web black --check app/ tests/

# Format code
format:
	@echo "Formatting code..."
	docker-compose run --rm web black app/ tests/

# Clean up
clean:
	@echo "Cleaning up containers and images..."
	docker-compose down -v
	docker system prune -f

# Deploy locally
deploy-local:
	@echo "Deploying locally..."
	docker-compose --profile production up --build -d

# Deploy to staging
deploy-staging:
	@echo "Deploying to staging environment..."
	@echo "Note: Configure your staging environment first"
	# Add staging deployment commands here
	
# Deploy to production
deploy-prod:
	@echo "Deploying to production environment..."
	@echo "Note: Configure your production environment first"
	# Add production deployment commands here

# View logs
logs:
	docker-compose logs -f web

# Access application shell
shell:
	docker-compose exec web python -c "from app import create_app; app, _ = create_app(); app.app_context().push(); print('Application shell ready')"

# Database migrations (for production)
db-migrate:
	docker-compose exec web python -c "print('Database migrations would run here')"

# Generate sample campaign
sample-campaign:
	@echo "Generating sample campaign..."
	docker-compose exec web python -c "
from app.utils.sample_data import generate_sample_campaign; 
import json; 
campaign = generate_sample_campaign(); 
print(json.dumps(campaign, indent=2))" > examples/sample_campaign.json

# Performance testing
perf-test:
	@echo "Running performance tests..."
	# Add performance testing commands here

# Security scan
security-scan:
	@echo "Running security scan..."
	docker-compose run --rm web python -m pip audit

# Update dependencies
update-deps:
	@echo "Updating dependencies..."
	docker-compose run --rm web pip list --outdated

# Backup storage
backup:
	@echo "Creating backup..."
	tar -czf backup-$(shell date +%Y%m%d-%H%M%S).tar.gz storage/

# Restore from backup
restore:
	@echo "Usage: make restore BACKUP=backup-filename.tar.gz"
	@if [ -z "$(BACKUP)" ]; then echo "Please specify BACKUP=filename"; exit 1; fi
	tar -xzf $(BACKUP)

# Health check
health:
	@echo "Checking application health..."
	curl -f http://localhost:5000/health || echo "Application not responding"

# Generate documentation
docs:
	@echo "Generating documentation..."
	docker-compose run --rm web python -c "print('Documentation generation would happen here')"

# Monitor resources
monitor:
	@echo "System resource usage:"
	docker stats --no-stream

# Export configuration
export-config:
	@echo "Exporting current configuration..."
	docker-compose config > deployment-config.yml