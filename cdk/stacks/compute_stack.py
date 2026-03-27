from aws_cdk import (
    Stack,
    Duration,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_s3 as s3,
    aws_logs as logs,
    CfnOutput,
)
from constructs import Construct


class ComputeStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: dict,
        vpc: ec2.Vpc,
        bucket: s3.Bucket,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # --- ECS Fargate Service ---
        cluster = ecs.Cluster(self, "Cluster", vpc=vpc)

        self.fargate_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "FargateService",
            cluster=cluster,
            cpu=config.get("ecs_cpu", 256),
            memory_limit_mib=config.get("ecs_memory", 512),
            desired_count=config.get("ecs_desired_count", 1),
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_asset("src/app"),
                container_port=8080,
                log_driver=ecs.LogDrivers.aws_logs(
                    stream_prefix="ecs",
                    log_retention=logs.RetentionDays.TWO_WEEKS,
                ),
                environment={
                    "ENV": config.get("env_name", "dev"),
                    "BUCKET_NAME": bucket.bucket_name,
                },
            ),
            public_load_balancer=True,
        )

        # Autoscaling policy
        scaling = self.fargate_service.service.auto_scale_task_count(
            min_capacity=config.get("ecs_min_capacity", 1),
            max_capacity=config.get("ecs_max_capacity", 4),
        )

        scaling.scale_on_cpu_utilization(
            "CpuScaling",
            target_utilization_percent=70,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(30),
        )

        scaling.scale_on_request_count(
            "RequestScaling",
            requests_per_target=500,
            target_group=self.fargate_service.target_group,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(30),
        )

        # --- Lambda Function ---
        lambda_role = iam.Role(
            self, "LambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ],
        )

        bucket.grant_read_write(lambda_role)

        self.lambda_fn = _lambda.Function(
            self, "BackgroundWorker",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="handler.lambda_handler",
            code=_lambda.Code.from_asset("src/lambda"),
            role=lambda_role,
            memory_size=config.get("lambda_memory", 128),
            timeout=Duration.seconds(config.get("lambda_timeout", 30)),
            environment={
                "ENV": config.get("env_name", "dev"),
                "BUCKET_NAME": bucket.bucket_name,
            },
            log_retention=logs.RetentionDays.TWO_WEEKS,
        )

        CfnOutput(
            self, "LoadBalancerDNS",
            value=self.fargate_service.load_balancer.load_balancer_dns_name,
            description="ALB DNS name",
        )
        CfnOutput(self, "LambdaFunctionName", value=self.lambda_fn.function_name)
