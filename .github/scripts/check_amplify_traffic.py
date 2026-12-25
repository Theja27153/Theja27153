import datetime as dt
import json
import os
import subprocess


APPS = ("padmavathi-constructions", "bellhaven-sync")
ENVIRONMENTS = ("production", "preview")
THRESHOLDS = {
    "WebRequests": (800_000, "800,000 requests"),
    "WebDataTransferOut": (80_000_000_000, "80 GB of outbound web traffic"),
}


def aws_json(*args):
    output = subprocess.check_output(
        ["aws", *args, "--output", "json", "--no-cli-pager"], text=True
    )
    return json.loads(output)


def traffic_totals():
    now = dt.datetime.now(dt.timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    totals = dict.fromkeys(THRESHOLDS, 0)
    for app in APPS:
        for environment in ENVIRONMENTS:
            for metric in THRESHOLDS:
                statistics = aws_json(
                    "cloudwatch", "get-metric-statistics", "--region", "us-east-2",
                    "--namespace", "AWS/AmplifyGen3", "--metric-name", metric,
                    "--dimensions", f"Name=AppName,Value={app}",
                    f"Name=EnvironmentName,Value={environment}",
                    "--start-time", start.isoformat(), "--end-time", now.isoformat(),
                    "--period", "86400", "--statistics", "Sum",
                )
                totals[metric] += sum(day["Sum"] for day in statistics["Datapoints"])
    return totals


def main():
    test_alert = os.environ.get("TEST_ALERT") == "true"
    if test_alert:
        totals = {metric: threshold for metric, (threshold, _) in THRESHOLDS.items()}
    else:
        plan = aws_json("freetier", "get-account-plan-state", "--region", "us-east-1")
        if plan["accountPlanType"] != "FREE" or plan["accountPlanStatus"] != "ACTIVE":
            print("::error::CloudWatch checks stopped because the AWS Free account plan is not active.")
            return 1
        totals = traffic_totals()

    alerts = [
        label for metric, (threshold, label) in THRESHOLDS.items()
        if totals[metric] >= threshold
    ]
    if alerts:
        title = "TEST ALERT" if test_alert else "Amplify traffic alert"
        note = " (synthetic readings only)" if test_alert else " (CloudWatch estimate)"
        for label in alerts:
            print(f"::error title={title}::{label} reached{note}.")
        return 1

    print("Both CloudWatch traffic estimates are below their 80% thresholds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
