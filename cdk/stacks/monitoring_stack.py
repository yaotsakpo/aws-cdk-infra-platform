from aws_cdk import (
    Stack,
    Duration,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_sns as sns,
    aws_ecs_patterns as ecs_patterns,
    aws_lambda as _lambda,
    aws_apigateway as apigw,
    CfnOutput,
)
from constructs import Construct


class MonitoringStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: dict,
        ecs_service: ecs_patterns.ApplicationLoadBalancedFargateService,
        lambda_fn: _lambda.Function,
        api: apigw.RestApi,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        error_threshold = config.get("alarm_error_threshold", 10)
        eval_periods = config.get("alarm_eval_periods", 3)

        # SNS topic for alerts
        alarm_topic = sns.Topic(self, "AlarmTopic", display_name="InfraPlatformAlarms")

        # --- ECS Alarms ---
        ecs_cpu_alarm = cloudwatch.Alarm(
            self, "EcsCpuAlarm",
            metric=ecs_service.service.metric_cpu_utilization(),
            threshold=80,
            evaluation_periods=eval_periods,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            alarm_description="ECS CPU utilization exceeds 80%",
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        ecs_cpu_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

        ecs_memory_alarm = cloudwatch.Alarm(
            self, "EcsMemoryAlarm",
            metric=ecs_service.service.metric_memory_utilization(),
            threshold=80,
            evaluation_periods=eval_periods,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            alarm_description="ECS memory utilization exceeds 80%",
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        ecs_memory_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

        # --- Lambda Alarms ---
        lambda_error_alarm = cloudwatch.Alarm(
            self, "LambdaErrorAlarm",
            metric=lambda_fn.metric_errors(
                period=Duration.minutes(5),
                statistic="Sum",
            ),
            threshold=error_threshold,
            evaluation_periods=eval_periods,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            alarm_description=f"Lambda errors exceed {error_threshold} in 5 minutes",
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        lambda_error_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

        lambda_duration_alarm = cloudwatch.Alarm(
            self, "LambdaDurationAlarm",
            metric=lambda_fn.metric_duration(
                period=Duration.minutes(5),
                statistic="p95",
            ),
            threshold=config.get("lambda_timeout", 30) * 1000 * 0.8,
            evaluation_periods=eval_periods,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            alarm_description="Lambda p95 duration approaching timeout",
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        lambda_duration_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

        # --- API Gateway Alarms ---
        api_5xx_alarm = cloudwatch.Alarm(
            self, "Api5xxAlarm",
            metric=api.metric_server_error(
                period=Duration.minutes(5),
                statistic="Sum",
            ),
            threshold=error_threshold,
            evaluation_periods=eval_periods,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            alarm_description=f"API Gateway 5xx errors exceed {error_threshold}",
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        api_5xx_alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))

        # --- Dashboard ---
        dashboard = cloudwatch.Dashboard(self, "Dashboard", dashboard_name="infra-platform-dashboard")

        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="ECS CPU & Memory",
                left=[
                    ecs_service.service.metric_cpu_utilization(),
                    ecs_service.service.metric_memory_utilization(),
                ],
                width=12,
            ),
            cloudwatch.GraphWidget(
                title="Lambda Invocations & Errors",
                left=[lambda_fn.metric_invocations(), lambda_fn.metric_errors()],
                width=12,
            ),
        )

        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="API Gateway Requests",
                left=[
                    api.metric_count(),
                    api.metric_server_error(),
                    api.metric_client_error(),
                ],
                width=12,
            ),
            cloudwatch.GraphWidget(
                title="API Gateway Latency",
                left=[api.metric_latency()],
                width=12,
            ),
        )

        CfnOutput(self, "AlarmTopicArn", value=alarm_topic.topic_arn, description="SNS alarm topic ARN")
        CfnOutput(self, "DashboardName", value=dashboard.dashboard_name, description="CloudWatch dashboard")
