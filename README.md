# aws-cdk-infra-platform

A production-ready AWS infrastructure platform built with Python CDK v2. Provisions a complete backend system with VPC networking, ECS Fargate compute, Lambda functions, API Gateway, S3 storage, and CloudWatch observability — all as reusable, environment-aware stacks.

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  API Gateway                     │
│          /health   /data   /data/{id}           │
└──────────────────┬──────────────────────────────┘
                   │
          ┌────────▼────────┐
          │  Lambda Function │  (background jobs, API proxy)
          └────────┬────────┘
                   │
┌──────────────────┼──────────────────────────────┐
│                  VPC                             │
│  ┌─────────────────────────────────────────┐    │
│  │        Private Subnets                   │    │
│  │  ┌──────────────┐  ┌──────────────────┐ │    │
│  │  │ ECS Fargate  │  │  NAT Gateway     │ │    │
│  │  │  (App)       │  │                  │ │    │
│  │  └──────┬───────┘  └──────────────────┘ │    │
│  └─────────┼───────────────────────────────┘    │
│  ┌─────────┼───────────────────────────────┐    │
│  │  Public Subnets                          │    │
│  │  ┌──────▼───────┐                       │    │
│  │  │     ALB      │                       │    │
│  │  └──────────────┘                       │    │
│  └─────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
                   │
          ┌────────▼────────┐
          │   S3 Bucket     │  (versioned, lifecycle rules)
          └─────────────────┘
                   │
          ┌────────▼────────┐
          │  CloudWatch      │  (logs, alarms, dashboard)
          └─────────────────┘
```

## Folder Structure

```
aws-cdk-infra-platform/
├── cdk/
│   ├── app.py                      # CDK app entry point
│   └── stacks/
│       ├── network_stack.py        # VPC, subnets, NAT gateway
│       ├── storage_stack.py        # S3 bucket with lifecycle rules
│       ├── compute_stack.py        # ECS Fargate + Lambda + autoscaling
│       ├── api_stack.py            # API Gateway with Lambda integration
│       └── monitoring_stack.py     # CloudWatch alarms + dashboard
├── src/
│   ├── app/                        # Flask backend (deployed on ECS)
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   └── lambda/
│       └── handler.py              # Lambda function handler
├── infra-config/
│   ├── dev.json                    # Dev environment config
│   └── prod.json                   # Prod environment config
├── cdk.json                        # CDK configuration
├── requirements.txt                # Python CDK dependencies
└── README.md
```

## AWS Services Used

| Service          | Purpose                                          |
|------------------|--------------------------------------------------|
| **VPC**          | Network isolation with public + private subnets  |
| **ECS Fargate**  | Serverless container hosting for the Flask app    |
| **ALB**          | Load balancing for ECS with health checks        |
| **Lambda**       | Serverless functions for API + background jobs    |
| **API Gateway**  | RESTful API with throttling, CORS, logging        |
| **S3**           | Object storage with versioning + lifecycle rules  |
| **CloudWatch**   | Logs, metrics, alarms, and dashboards            |
| **SNS**          | Alarm notifications                               |
| **IAM**          | Least-privilege roles for Lambda + ECS            |

## Key Design Decisions

- **Multi-environment** — Config-driven (`dev.json`, `prod.json`) with different resource sizing
- **Reusable stacks** — Each concern (network, compute, storage, monitoring) is an isolated stack
- **Tagging strategy** — All resources tagged with Project, Environment, Team, ManagedBy
- **Least privilege IAM** — Lambda role only gets the permissions it needs
- **S3 lifecycle** — Automatic transition to IA (30d) → Glacier (90d/365d) → expire old versions
- **ECS autoscaling** — CPU-based + request-count-based scaling policies with cooldowns
- **Observability** — Alarms on ECS CPU/memory, Lambda errors/duration, API 5xx errors + dashboard

## How to Deploy

### Prerequisites
- AWS CLI configured (`aws configure`)
- Python 3.9+
- Node.js (for CDK CLI)

### Setup
```bash
# Install CDK CLI globally
npm install -g aws-cdk

# Install Python dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap

# Synthesize CloudFormation templates
cdk synth

# Deploy all stacks (dev)
cdk deploy --all

# Deploy to production
cdk deploy --all -c env=prod
```

### Useful CDK Commands
```bash
cdk ls                    # List all stacks
cdk synth                 # Synthesize CloudFormation templates
cdk diff                  # Compare deployed stack with local
cdk deploy --all          # Deploy all stacks
cdk destroy --all         # Tear down all stacks
```

## CloudFormation Output (cdk synth)

Running `cdk synth` generates CloudFormation templates for all 5 stacks:

```
infra-platform-dev-network      # VPC, subnets, route tables, NAT
infra-platform-dev-storage      # S3 bucket with lifecycle
infra-platform-dev-compute      # ECS cluster, Fargate service, Lambda
infra-platform-dev-api          # API Gateway, routes, integrations
infra-platform-dev-monitoring   # CloudWatch alarms, dashboard, SNS
```

## Sample API Endpoints

Once deployed, the API Gateway exposes:

```bash
# Health check
curl https://<api-id>.execute-api.us-east-1.amazonaws.com/dev/health

# Get data
curl https://<api-id>.execute-api.us-east-1.amazonaws.com/dev/data

# Create data
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/dev/data \
  -H "Content-Type: application/json" \
  -d '{"name": "New Item"}'
```

## Real-World Use Case

This project mirrors how platform engineering teams build cloud infrastructure at scale:

- **VPC design** — Public/private subnet topology used in every production AWS deployment
- **ECS Fargate** — Serverless containers with autoscaling, as used by companies running microservices
- **CDK constructs** — Reusable infrastructure components, versioned in Git like application code
- **Environment parity** — Same stacks deployed with different configs across dev/staging/prod
- **Observability-first** — Alarms and dashboards deployed alongside infrastructure, not as an afterthought

Demonstrates deep understanding of AWS, infrastructure as code, and production-ready cloud architecture.
