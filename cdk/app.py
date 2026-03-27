#!/usr/bin/env python3
import json
import os

import aws_cdk as cdk

from stacks.network_stack import NetworkStack
from stacks.compute_stack import ComputeStack
from stacks.api_stack import ApiStack
from stacks.storage_stack import StorageStack
from stacks.monitoring_stack import MonitoringStack

app = cdk.App()

env_name = app.node.try_get_context("env") or "dev"
project_name = app.node.try_get_context("project_name") or "infra-platform"
tags_ctx = app.node.try_get_context("tags") or {}

config_path = os.path.join(os.path.dirname(__file__), "..", "infra-config", f"{env_name}.json")
with open(config_path) as f:
    config = json.load(f)

env = cdk.Environment(
    account=os.environ.get("CDK_DEFAULT_ACCOUNT", "123456789012"),
    region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
)

prefix = f"{project_name}-{env_name}"

network = NetworkStack(app, f"{prefix}-network", config=config, env=env)
storage = StorageStack(app, f"{prefix}-storage", config=config, env=env)
compute = ComputeStack(
    app, f"{prefix}-compute",
    config=config,
    vpc=network.vpc,
    bucket=storage.bucket,
    env=env,
)
api = ApiStack(
    app, f"{prefix}-api",
    config=config,
    handler=compute.lambda_fn,
    env=env,
)
monitoring = MonitoringStack(
    app, f"{prefix}-monitoring",
    config=config,
    ecs_service=compute.fargate_service,
    lambda_fn=compute.lambda_fn,
    api=api.api,
    env=env,
)

for key, value in tags_ctx.items():
    cdk.Tags.of(app).add(key, value)
cdk.Tags.of(app).add("Environment", env_name)

app.synth()
