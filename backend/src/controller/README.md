# Core endpoints

The HTTP layer of the planning features. Other features keep their controller in their own package.

| File | Endpoints |
|------|-----------|
| [`value_controller.py`](value_controller.py), [`goal_controller.py`](goal_controller.py), [`action_controller.py`](action_controller.py) | Create, edit, order, archive, pause and delete |
| [`action_log_controller.py`](action_log_controller.py) | Check-ins |
| [`report_controller.py`](report_controller.py) | Report, history, comparison, what-if |
| [`user_controller.py`](user_controller.py) | Sign-up, account changes, export, deletion |
| [`profile_controller.py`](profile_controller.py) | The profile |
| [`notification_controller.py`](notification_controller.py) | Actions due today and reminder pop-ups |
| [`survey_controller.py`](survey_controller.py) | Short satisfaction surveys |
| [`analytics_controller.py`](analytics_controller.py), [`telemetry_controller.py`](telemetry_controller.py) | Usage events and page-speed figures from the SPA |
| [`error_controller.py`](error_controller.py), [`csp_report_controller.py`](csp_report_controller.py) | Error and policy reports from browsers |
| [`health_controller.py`](health_controller.py) | Liveness, readiness, running version |
| [`jobs_admin_controller.py`](jobs_admin_controller.py) | Staff view of the job queues |
| [`unsubscribe_controller.py`](unsubscribe_controller.py) | One-click unsubscribe from emails |
| [`dev_email_controller.py`](dev_email_controller.py) | Email previews, dev mode only |

## Adding an endpoint

1. Use `@returns_json` and `@token_required` ([`backend/src/decorator/`](../decorator/README.md)); a `<user_id>` in the path is then checked against the token.
2. Validate the body with a pydantic model and return errors through [`backend/src/util/http.py`](../util/http.py).
3. Classify the route in [`backend/test/test_authz_matrix.py`](../../test/test_authz_matrix.py): a new route fails the tests until you do.
4. Run `make api-types` so that the SPA gets the new types.
