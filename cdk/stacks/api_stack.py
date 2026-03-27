from aws_cdk import (
    Stack,
    aws_apigateway as apigw,
    aws_lambda as _lambda,
    CfnOutput,
)
from constructs import Construct


class ApiStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: dict,
        handler: _lambda.Function,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.api = apigw.RestApi(
            self, "Api",
            rest_api_name=f"infra-platform-{config.get('env_name', 'dev')}",
            description="API Gateway for the infrastructure platform",
            deploy_options=apigw.StageOptions(
                stage_name=config.get("env_name", "dev"),
                throttle=apigw.ThrottleSettings(
                    rate_limit=100,
                    burst_limit=200,
                ),
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
            ),
        )

        lambda_integration = apigw.LambdaIntegration(handler, proxy=True)

        # /health
        health = self.api.root.add_resource("health")
        health.add_method("GET", lambda_integration)

        # /data
        data = self.api.root.add_resource("data")
        data.add_method("GET", lambda_integration)
        data.add_method("POST", lambda_integration)

        # /data/{id}
        data_item = data.add_resource("{id}")
        data_item.add_method("GET", lambda_integration)

        CfnOutput(self, "ApiUrl", value=self.api.url, description="API Gateway URL")
        CfnOutput(self, "ApiId", value=self.api.rest_api_id, description="API Gateway ID")
